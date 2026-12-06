"""Server-signed, single-use SVG typing CAPTCHA challenge & verification."""

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import uuid

from fastapi import HTTPException, status
import jwt

from app.core.config import get_settings
from app.core.rate_limit import cache_set_nx

# Exclude visually ambiguous characters (0/O, 1/I/L) for citizen accessibility
_CAPTCHA_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
_CAPTCHA_TTL_SECONDS = 300


def _hash_answer(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


def _render_svg(code: str) -> str:
    width, height = 190, 56
    bg_lines = []
    for _ in range(5):
        x1 = secrets.randbelow(width)
        y1 = secrets.randbelow(height)
        x2 = secrets.randbelow(width)
        y2 = secrets.randbelow(height)
        color = secrets.choice(["#94A3B8", "#86EFAC", "#CBD5E1"])
        bg_lines.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.4" opacity="0.75"/>'
        )
    dots = []
    for _ in range(18):
        cx = secrets.randbelow(width)
        cy = secrets.randbelow(height)
        dots.append(f'<circle cx="{cx}" cy="{cy}" r="1.3" fill="#64748B" opacity="0.55"/>')

    chars = []
    start_x = 22
    step_x = 30
    for idx, ch in enumerate(code):
        x = start_x + idx * step_x + (secrets.randbelow(5) - 2)
        y = 37 + (secrets.randbelow(7) - 3)
        rot = secrets.randbelow(25) - 12
        fill = secrets.choice(["#10243A", "#166534", "#0F172A"])
        chars.append(
            f'<text x="{x}" y="{y}" transform="rotate({rot} {x} {y})" '
            f'font-family="monospace, sans-serif" font-size="27" font-weight="800" fill="{fill}">{ch}</text>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" rx="10" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5"/>'
        f'{"".join(bg_lines)}{"".join(dots)}{"".join(chars)}'
        f"</svg>"
    )


def generate_captcha_challenge() -> dict:
    settings = get_settings()
    code = "".join(secrets.choice(_CAPTCHA_ALPHABET) for _ in range(5))
    jti = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    payload = {
        "purpose": "captcha",
        "jti": jti,
        "code_hash": _hash_answer(code),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=_CAPTCHA_TTL_SECONDS)).timestamp()),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    svg_b64 = base64.b64encode(_render_svg(code).encode("utf-8")).decode("ascii")
    return {
        "captcha_token": token,
        "image_data_url": f"data:image/svg+xml;base64,{svg_b64}",
        "expires_in": _CAPTCHA_TTL_SECONDS,
    }


def verify_captcha_challenge(captcha_token: str | None, captcha_answer: str | None) -> None:
    settings = get_settings()
    if not settings.captcha_enabled:
        return
    if not captcha_token or not captcha_answer or not captcha_answer.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please type the 5-character CAPTCHA security code shown on screen.",
        )

    try:
        decoded = jwt.decode(
            captcha_token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["purpose", "jti", "code_hash", "exp"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CAPTCHA expired or invalid. Please refresh the code and try again.",
        )

    if decoded.get("purpose") != "captcha":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid CAPTCHA challenge.",
        )

    jti = str(decoded.get("jti", ""))
    used_key = f"captcha_used:{jti}"
    # Atomically claim single-use token; fail closed if Redis is configured and unreachable
    if not cache_set_nx(
        used_key,
        "1",
        ttl_seconds=_CAPTCHA_TTL_SECONDS + 30,
        fail_closed=bool(settings.redis_url),
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CAPTCHA code was already used. Please refresh and enter the new code.",
        )

    expected_hash = str(decoded.get("code_hash", ""))
    provided_hash = _hash_answer(captcha_answer)
    if not hmac.compare_digest(expected_hash, provided_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect CAPTCHA code. Please enter the refreshed code and try again.",
        )
