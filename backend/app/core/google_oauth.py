"""Google OAuth 2.0 / OpenID Connect token verification, JWKS caching, and state CSRF protection."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import base64
import hashlib
import hmac
import secrets
import time
from typing import Any, Optional, Protocol

import httpx
import jwt
from jwt import PyJWK
from urllib.parse import urlparse
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.core.rate_limit import cache_get, cache_set

GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
VALID_GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")

_jwks_cache: dict[str, Any] = {"keys": [], "expires_at": 0.0}


@dataclass
class GoogleIdentity:
    sub: str
    email: str
    email_verified: bool
    full_name: str
    picture: Optional[str] = None


class GoogleVerifierBackend(Protocol):
    def create_oauth_state(self, redirect_uri: str | None = None) -> str: ...
    def verify_oauth_state(self, state_token: str) -> dict[str, Any]: ...
    def build_authorization_url(self, state_token: str, redirect_uri: str | None = None) -> str: ...
    def exchange_code_for_identity(self, code: str, redirect_uri: str | None = None) -> GoogleIdentity: ...
    def verify_id_token(self, id_token: str) -> GoogleIdentity: ...


def _fetch_google_jwks(force_refresh: bool = False) -> list[dict[str, Any]]:
    now = time.time()
    if not force_refresh and _jwks_cache["keys"] and now < _jwks_cache["expires_at"]:
        return _jwks_cache["keys"]

    try:
        resp = httpx.get(GOOGLE_JWKS_URL, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
        keys = data.get("keys", [])
        _jwks_cache["keys"] = keys
        _jwks_cache["expires_at"] = now + 3600.0
        return keys
    except Exception:
        if _jwks_cache["keys"]:
            return _jwks_cache["keys"]
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to fetch Google OpenID signing keys.",
        )


def verify_google_jwt_with_keys(
    id_token: str,
    expected_audience: str,
    jwks_keys: list[dict[str, Any]],
    expected_nonce: Optional[str] = None,
) -> GoogleIdentity:
    if not expected_audience:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In (GOOGLE_CLIENT_ID) is not configured on this server.",
        )

    try:
        header = jwt.get_unverified_header(id_token)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed Google ID token.")

    kid = header.get("kid")
    alg = header.get("alg", "RS256")
    if alg not in ("RS256", "ES256"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported Google token algorithm.")

    matched_key = None
    for jwk_dict in jwks_keys:
        if not kid or jwk_dict.get("kid") == kid:
            matched_key = PyJWK.from_dict(jwk_dict).key
            if kid:
                break

    if matched_key is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown Google signing key.")

    try:
        claims = jwt.decode(
            id_token,
            key=matched_key,
            algorithms=[alg],
            audience=expected_audience,
            options={"require": ["exp", "iat", "iss", "sub", "aud"]},
            leeway=10,
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google ID token has expired.")
    except jwt.InvalidAudienceError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token audience mismatch.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google ID token signature.")

    iss = claims.get("iss")
    if iss not in VALID_GOOGLE_ISSUERS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google token issuer.")
    if expected_nonce is not None and claims.get("nonce") != expected_nonce:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token nonce mismatch.")

    email = str(claims.get("email") or "").strip().lower()
    email_verified = claims.get("email_verified") is True
    sub = str(claims.get("sub") or "").strip()
    name = str(claims.get("name") or email.split("@")[0] or "JanAdhikar User").strip()

    if not sub or not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token missing required identity claims.")
    if not email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Google account email address is not verified.",
        )

    return GoogleIdentity(
        sub=sub,
        email=email,
        email_verified=True,
        full_name=name[:150],
        picture=claims.get("picture"),
    )


class ProductionGoogleOAuthService:
    """Real Google OAuth 2.0 & OIDC verifier with redirect allowlisting and single-use state."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def _validate_redirect_uri(self, redirect_uri: str | None) -> str:
        cb_uri = (redirect_uri or self.settings.google_redirect_uri or "").strip()
        if not cb_uri:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing OAuth redirect URI.")
        allowed = {self.settings.google_redirect_uri.strip()}
        for origin in self.settings.cors_origin_list:
            allowed.add(f"{origin.rstrip('/')}/auth/google/callback")
        parsed = urlparse(cb_uri)
        if parsed.scheme not in {"http", "https"} or cb_uri not in allowed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Untrusted OAuth redirect URI.")
        return cb_uri

    def create_oauth_state(self, redirect_uri: str | None = None) -> str:
        validated_uri = self._validate_redirect_uri(redirect_uri)
        now = datetime.now(timezone.utc)
        payload = {
            "purpose": "google_oauth_state",
            "nonce": secrets.token_urlsafe(16),
            "jti": secrets.token_urlsafe(16),
            "redirect_uri": validated_uri,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        }
        return jwt.encode(payload, self.settings.secret_key, algorithm=self.settings.jwt_algorithm)

    def verify_oauth_state(self, state_token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(state_token, self.settings.secret_key, algorithms=[self.settings.jwt_algorithm])
            if payload.get("purpose") != "google_oauth_state":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state.")
            jti = payload.get("jti")
            if not jti or cache_get(f"oauth_state_used:{jti}"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OAuth state expired or already used.")
            cache_set(f"oauth_state_used:{jti}", "1", ttl_seconds=900)
            return payload
        except HTTPException:
            raise
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google sign-in session expired. Please try again.")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Google OAuth state parameter.")

    def _pkce_verifier(self, jti: str) -> str:
        """Derive a stateless, server-only PKCE verifier from SECRET_KEY and state JTI."""
        raw = hmac.new(
            self.settings.secret_key.encode("utf-8"),
            f"pkce:{jti}".encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def _pkce_challenge(self, verifier: str) -> str:
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")

    def build_authorization_url(self, state_token: str, redirect_uri: str | None = None) -> str:
        if not self.settings.google_client_id:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google Sign-In is not configured on this server (missing GOOGLE_CLIENT_ID).",
            )
        cb_uri = self._validate_redirect_uri(redirect_uri)
        state_claims = jwt.decode(
            state_token,
            self.settings.secret_key,
            algorithms=[self.settings.jwt_algorithm],
            options={"verify_exp": False},
        )
        verifier = self._pkce_verifier(str(state_claims.get("jti", "")))
        challenge = self._pkce_challenge(verifier)
        from urllib.parse import urlencode

        params = urlencode(
            {
                "client_id": self.settings.google_client_id,
                "redirect_uri": cb_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state_token,
                "nonce": str(state_claims.get("nonce", "")),
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "prompt": "select_account",
                "access_type": "online",
            }
        )
        return f"{GOOGLE_AUTH_URL}?{params}"

    def exchange_code_for_identity(
        self,
        code: str,
        redirect_uri: str | None = None,
        *,
        state_payload: dict[str, Any] | None = None,
    ) -> GoogleIdentity:
        if not (self.settings.google_client_id and self.settings.google_client_secret):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google OAuth credentials (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET) are not configured.",
            )
        cb_uri = redirect_uri or self.settings.google_redirect_uri
        token_form = {
            "code": code,
            "client_id": self.settings.google_client_id,
            "client_secret": self.settings.google_client_secret,
            "redirect_uri": cb_uri,
            "grant_type": "authorization_code",
        }
        expected_nonce: Optional[str] = None
        if state_payload and state_payload.get("jti"):
            token_form["code_verifier"] = self._pkce_verifier(str(state_payload["jti"]))
            expected_nonce = state_payload.get("nonce")

        resp = httpx.post(
            GOOGLE_TOKEN_URL,
            data=token_form,
            timeout=12.0,
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google authorization code exchange failed.")
        token_data = resp.json()
        id_token = token_data.get("id_token")
        if not id_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google response missing ID token.")
        return self.verify_id_token(id_token, expected_nonce=expected_nonce)

    def verify_id_token(self, id_token: str, expected_nonce: Optional[str] = None) -> GoogleIdentity:
        keys = _fetch_google_jwks(force_refresh=False)
        try:
            return verify_google_jwt_with_keys(id_token, self.settings.google_client_id, keys, expected_nonce=expected_nonce)
        except HTTPException as exc:
            if "Unknown Google signing key" in str(exc.detail):
                keys = _fetch_google_jwks(force_refresh=True)
                return verify_google_jwt_with_keys(id_token, self.settings.google_client_id, keys, expected_nonce=expected_nonce)
            raise


def get_google_oauth_service() -> GoogleVerifierBackend:
    return ProductionGoogleOAuthService()
