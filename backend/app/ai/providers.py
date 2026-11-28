"""Provider-independent LLM and Embedding abstractions for JanAdhikar."""

from abc import ABC, abstractmethod
import hashlib
import math
import re
from typing import List, Optional

import httpx

from app.core.config import get_settings

settings = get_settings()

# Bilingual semantic concept anchors so English and Hindi queries map close in local embeddings
SEMANTIC_SYNONYMS = {
    "pension": ["पेंशन", "वृद्धावस्था", "विधवा", "दिव्यांग", "nsap", "ignoaps", "old age", "widow", "disability"],
    "kisan": ["किसान", "pm-kisan", "pmkisan", "installment", "किस्त", "ekyc", "land", "भूमि", "farmer", "कृषि"],
    "scholarship": ["छात्रवृत्ति", "scholarship", "nsp", "student", "शिक्षा", "education", "fees", "merit"],
    "dbt": ["dbt", "npci", "aadhaar", "seeding", "bank", "बैंक", "खाता", "rejected", "validation", "pfms"],
    "ration": ["राशन", "ration", "nfsa", "onorc", "pds", "खाद्य", "card", "अनाज"],
    "health": ["स्वास्थ्य", "ayushman", "pmjay", "hospital", "अस्पताल", "इलाज", "card", "medical"],
    "employment": ["रोजगार", "employment", "mgnrega", "नरेगा", "job", "मजदूरी", "wage", "eshram", "vishwakarma"],
    "grievance": ["शिकायत", "grievance", "cpgrams", "pgportal", "complaint", "delay", "देरी", "status", "स्थिति"],
    "legal": ["कानूनी", "legal", "nalsa", "advocate", "वकील", "court", "न्याय", "aid"],
    "document": ["दस्तावेज", "document", "certificate", "प्रमाण", "income", "caste", "domicile", "correction"],
}


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed(self, text: str) -> List[float]:
        raise NotImplementedError


class LocalHashEmbeddingProvider(EmbeddingProvider):
    """Lightweight, deterministic 128-dim bilingual semantic hash embedding."""

    DIM = 128

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.DIM
        lowered = text.lower()
        tokens = re.findall(r"[\w\u0900-\u097F]+", lowered)

        # Expand bilingual concept anchors
        expanded = list(tokens)
        for concept, aliases in SEMANTIC_SYNONYMS.items():
            if any(a in lowered for a in aliases):
                expanded.extend([concept, concept, concept])

        for tok in expanded:
            h = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(h[:2], "big") % self.DIM
            sign = 1.0 if (h[2] % 2 == 0) else -1.0
            vec[idx] += sign
            # Character 3-grams for partial Hindi/English matching
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    gram = tok[i : i + 3]
                    gh = hashlib.md5(gram.encode("utf-8")).digest()
                    gidx = int.from_bytes(gh[:2], "big") % self.DIM
                    vec[gidx] += 0.35

        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [round(v / norm, 6) for v in vec]


class GeminiEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self._fallback = LocalHashEmbeddingProvider()

    def embed(self, text: str) -> List[float]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={self.api_key}"
            resp = httpx.post(url, json={"content": {"parts": [{"text": text[:4000]}]}}, timeout=10.0)
            resp.raise_for_status()
            return resp.json()["embedding"]["values"]
        except Exception:
            return self._fallback.embed(text)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._fallback = LocalHashEmbeddingProvider()

    def embed(self, text: str) -> List[float]:
        try:
            resp = httpx.post(
                f"{self.base_url}/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": "text-embedding-3-small", "input": text[:4000]},
                timeout=10.0,
            )
            resp.raise_for_status()
            return resp.json()["data"][0]["embedding"]
        except Exception:
            return self._fallback.embed(text)


class LLMProvider(ABC):
    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        raise NotImplementedError


class GroundedDeterministicLLMProvider(LLMProvider):
    """Returns None so the RAG synthesizer constructs strictly verified responses without fabrication."""

    def generate(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        return None


class GeminiLLMProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    def generate(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.15, "maxOutputTokens": 900},
            }
            resp = httpx.post(url, json=payload, timeout=20.0)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return None


class OpenAILLMProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "temperature": 0.15,
                    "max_tokens": 900,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=20.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            return None


def get_embedding_provider() -> EmbeddingProvider:
    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        return GeminiEmbeddingProvider(settings.gemini_api_key)
    if settings.embedding_provider == "openai" and settings.openai_api_key:
        return OpenAIEmbeddingProvider(settings.openai_api_key, settings.openai_base_url)
    return LocalHashEmbeddingProvider()


def get_llm_provider() -> LLMProvider:
    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        return GeminiLLMProvider(settings.gemini_api_key, settings.gemini_model)
    if settings.ai_provider == "openai" and settings.openai_api_key:
        return OpenAILLMProvider(settings.openai_api_key, settings.openai_base_url, settings.openai_model)
    return GroundedDeterministicLLMProvider()
