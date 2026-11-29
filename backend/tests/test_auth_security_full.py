"""Comprehensive High-Security Authentication, OTP, Google OIDC, Recovery, CSRF & Isolation Test Suite."""

from datetime import datetime, timedelta, timezone
import os
import tempfile
import uuid

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient
import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

_tmp_db = os.path.join(tempfile.gettempdir(), f"janadhikar_auth_test_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"
os.environ["SECRET_KEY"] = "test-secret-key-janadhikar-high-sec-auth"

from app.core.database import Base, get_db  # noqa: E402
from app.core.google_oauth import GoogleIdentity, get_google_oauth_service, verify_google_jwt_with_keys  # noqa: E402
from app.core.notifications import get_notification_service  # noqa: E402
from app.core.rate_limit import _memory_buckets  # noqa: E402
from app.db.seed import seed_all  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import OTPChallenge, SecurityEvent, User, UserSession  # noqa: E402

engine = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class CaptureNotifier:
    def __init__(self):
        self.emails: list[dict] = []
        self.sms: list[dict] = []
        self.alerts: list[dict] = []

    def send_email_otp(self, to_email: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        self.emails.append({"to": to_email, "otp": otp, "purpose": purpose_label})

    def send_sms_otp(self, to_phone_e164: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        self.sms.append({"to": to_phone_e164, "otp": otp, "purpose": purpose_label})

    def send_security_alert_email(self, to_email: str, subject: str, body: str) -> None:
        self.alerts.append({"channel": "email", "to": to_email, "subject": subject, "body": body})

    def send_security_alert_sms(self, to_phone_e164: str, body: str) -> None:
        self.alerts.append({"channel": "sms", "to": to_phone_e164, "body": body})


# Generate a real RSA keypair for cryptographic RS256 Google OIDC testing
_rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_rsa_pub_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(_rsa_priv.public_key(), as_dict=True)
_rsa_pub_jwk["kid"] = "test-google-key-1"
_rsa_pub_jwk["alg"] = "RS256"
_rsa_pub_jwk["use"] = "sig"
_TEST_GOOGLE_CLIENT_ID = "test-google-client-id.apps.googleusercontent.com"


class TestGoogleOAuthService:
    def create_oauth_state(self, redirect_uri: str | None = None) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "purpose": "google_oauth_state",
                "redirect_uri": redirect_uri or "http://localhost:3000/auth/google/callback",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=10)).timestamp()),
            },
            os.environ["SECRET_KEY"],
            algorithm="HS256",
        )

    def verify_oauth_state(self, state_token: str) -> dict:
        try:
            payload = jwt.decode(state_token, os.environ["SECRET_KEY"], algorithms=["HS256"])
            if payload.get("purpose") != "google_oauth_state":
                raise HTTPException(status_code=400, detail="Invalid OAuth state.")
            return payload
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=400, detail="Invalid Google OAuth state parameter.")

    def build_authorization_url(self, state_token: str, redirect_uri: str | None = None) -> str:
        return f"https://accounts.google.com/o/oauth2/v2/auth?state={state_token}"

    def exchange_code_for_identity(self, code: str, redirect_uri: str | None = None) -> GoogleIdentity:
        # Treat `code` directly as a signed test ID token for deterministic OAuth testing
        return self.verify_id_token(code)

    def verify_id_token(self, id_token: str) -> GoogleIdentity:
        return verify_google_jwt_with_keys(id_token, _TEST_GOOGLE_CLIENT_ID, [_rsa_pub_jwk])


def _sign_google_token(
    *,
    sub: str = "google-sub-12345",
    email: str = "guser@example.org",
    email_verified: bool = True,
    name: str = "Google Citizen",
    iss: str = "https://accounts.google.com",
    aud: str = _TEST_GOOGLE_CLIENT_ID,
    exp_offset_sec: int = 300,
    priv_key=_rsa_priv,
    kid: str = "test-google-key-1",
) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "iss": iss,
            "aud": aud,
            "sub": sub,
            "email": email,
            "email_verified": email_verified,
            "name": name,
            "iat": int(now.timestamp()) - 5,
            "exp": int((now + timedelta(seconds=exp_offset_sec)).timestamp()),
        },
        priv_key,
        algorithm="RS256",
        headers={"kid": kid},
    )


_notifier = CaptureNotifier()
_google_svc = TestGoogleOAuthService()


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_module_and_overrides():
    from app.core.config import get_settings

    get_settings().captcha_enabled = False
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_notification_service] = lambda: _notifier
    app.dependency_overrides[get_google_oauth_service] = lambda: _google_svc
    _memory_buckets.clear()
    yield


@pytest.fixture(scope="module", autouse=True)
def init_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_all(db)
    db.close()
    yield
    engine.dispose()
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)


client = TestClient(app)


def _register_and_activate(name: str, email: str, phone: str, password: str) -> None:
    r = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": name,
            "email": email,
            "country_code": "+91",
            "phone_number": phone,
            "password": password,
            "confirm_password": password,
            "dpdp_consent": True,
        },
    )
    assert r.status_code == 201, r.text
    e_otp = _notifier.emails[-1]["otp"]
    # Verify OTP is never exposed in response
    assert e_otp not in r.text

    ev = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": r.json()["flow_token"], "challenge_id": r.json()["challenge_id"], "otp": e_otp},
    )
    assert ev.status_code == 200, ev.text
    p_otp = _notifier.sms[-1]["otp"]
    assert p_otp not in ev.text

    pv = client.post(
        "/api/v1/auth/register/verify-phone",
        json={"flow_token": ev.json()["flow_token"], "challenge_id": ev.json()["challenge_id"], "otp": p_otp},
    )
    assert pv.status_code == 200, pv.text
    assert pv.json()["status"] == "account_activated"


def test_registration_validation_and_incomplete_account_enforcement():
    # Missing fields / mismatch / weak / compromised / invalid Indian phone
    assert client.post("/api/v1/auth/register/start", json={"full_name": "A", "email": "bad"}).status_code == 422

    mismatch = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "StrongPass#2026!",
            "confirm_password": "DifferentPass#2026!",
            "dpdp_consent": True,
        },
    )
    assert mismatch.status_code == 400

    short_pw = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "Short#12",
            "confirm_password": "Short#12",
            "dpdp_consent": True,
        },
    )
    assert short_pw.status_code == 422

    compromised = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "Password@123",
            "confirm_password": "Password@123",
            "dpdp_consent": True,
        },
    )
    assert compromised.status_code == 400

    bad_phone = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "123456",
            "password": "UniqueCitizen#99!",
            "confirm_password": "UniqueCitizen#99!",
            "dpdp_consent": True,
        },
    )
    assert bad_phone.status_code == 400

    # Reject password containing user's own name/email
    personal_pw = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "AshaStrong#2026!",
            "confirm_password": "AshaStrong#2026!",
            "dpdp_consent": True,
        },
    )
    assert personal_pw.status_code == 400

    # Start registration, verify email ONLY -> account MUST remain inactive and cannot login!
    r = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Asha Devi",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "UniqueCitizen#99!",
            "confirm_password": "UniqueCitizen#99!",
            "dpdp_consent": True,
        },
    )
    assert r.status_code == 201
    e_otp = _notifier.emails[-1]["otp"]

    # Login attempt before email/phone verification blocked
    pre_login = client.post(
        "/api/v1/auth/login/email",
        json={"email": "asha@example.org", "password": "UniqueCitizen#99!"},
    )
    assert pre_login.status_code == 403

    # Verify email
    ev = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": r.json()["flow_token"], "challenge_id": r.json()["challenge_id"], "otp": e_otp},
    )
    assert ev.status_code == 200
    assert ev.json()["email_verified"] is True
    assert ev.json()["phone_verified"] is False

    # Replay email OTP MUST fail
    replay = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": r.json()["flow_token"], "challenge_id": r.json()["challenge_id"], "otp": e_otp},
    )
    assert replay.status_code == 400

    # Still blocked from login until SMS OTP verified!
    mid_login = client.post(
        "/api/v1/auth/login/email",
        json={"email": "asha@example.org", "password": "UniqueCitizen#99!"},
    )
    assert mid_login.status_code == 403

    # Wrong SMS OTP fails cleanly and counts attempts
    wrong_sms = client.post(
        "/api/v1/auth/register/verify-phone",
        json={"flow_token": ev.json()["flow_token"], "challenge_id": ev.json()["challenge_id"], "otp": "000000"},
    )
    assert wrong_sms.status_code == 400

    # Correct SMS OTP activates account
    p_otp = _notifier.sms[-1]["otp"]
    pv = client.post(
        "/api/v1/auth/register/verify-phone",
        json={"flow_token": ev.json()["flow_token"], "challenge_id": ev.json()["challenge_id"], "otp": p_otp},
    )
    assert pv.status_code == 200
    assert pv.json()["status"] == "account_activated"

    # Duplicate email & duplicate phone rejected
    dup_email = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Sunita Verma",
            "email": "asha@example.org",
            "country_code": "+91",
            "phone_number": "9822222222",
            "password": "C1t!zenUnique#2026",
            "confirm_password": "C1t!zenUnique#2026",
            "dpdp_consent": True,
        },
    )
    assert dup_email.status_code == 409

    dup_phone = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Sunita Verma",
            "email": "sunita2@example.org",
            "country_code": "+91",
            "phone_number": "9811111111",
            "password": "C1t!zenUnique#2026",
            "confirm_password": "C1t!zenUnique#2026",
            "dpdp_consent": True,
        },
    )
    assert dup_phone.status_code == 409


def test_otp_expiry_attempt_limit_and_resend_cooldown():
    r = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Vikram Singh",
            "email": "vikram@example.org",
            "country_code": "+91",
            "phone_number": "9833333333",
            "password": "C1t!zenVault#904",
            "confirm_password": "C1t!zenVault#904",
            "dpdp_consent": True,
        },
    )
    assert r.status_code == 201
    flow_token = r.json()["flow_token"]
    cid = r.json()["challenge_id"]
    first_otp = _notifier.emails[-1]["otp"]

    # Resend within 60 seconds MUST be rate-limited (429)
    early_resend = client.post("/api/v1/auth/otp/resend", json={"flow_token": flow_token, "purpose": "register_email"})
    assert early_resend.status_code == 429

    # Bypass cooldown timestamp in DB directly to test resend invalidating old OTP
    db = TestingSessionLocal()
    ch = db.query(OTPChallenge).filter(OTPChallenge.id == uuid.UUID(cid)).first()
    ch.resend_available_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db.commit()
    db.close()

    resend_ok = client.post("/api/v1/auth/otp/resend", json={"flow_token": flow_token, "purpose": "register_email"})
    assert resend_ok.status_code == 200
    new_cid = resend_ok.json()["challenge_id"]
    second_otp = _notifier.emails[-1]["otp"]

    # Old challenge must be invalidated and rejected
    old_try = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": flow_token, "challenge_id": cid, "otp": first_otp},
    )
    assert old_try.status_code == 400

    # Test 5 wrong attempts burns new challenge
    wrong_otp = "000001" if second_otp != "000001" else "000002"
    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/register/verify-email",
            json={"flow_token": flow_token, "challenge_id": new_cid, "otp": wrong_otp},
        )
        assert bad.status_code == 400

    burned = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": flow_token, "challenge_id": new_cid, "otp": second_otp},
    )
    assert burned.status_code == 400

    # Test OTP expiration enforcement
    db = TestingSessionLocal()
    ch2 = db.query(OTPChallenge).filter(OTPChallenge.id == uuid.UUID(new_cid)).first()
    ch2.invalidated_at = None
    ch2.attempts = 0
    ch2.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
    db.commit()
    db.close()

    expired_try = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": flow_token, "challenge_id": new_cid, "otp": second_otp},
    )
    assert expired_try.status_code == 400


def test_email_and_phone_login_lockout_refresh_rotation_and_logout():
    _register_and_activate("Rohan Mehta", "rohan@example.org", "9844444444", "Bharat$SafePass88")

    # Option A: Email + Password + Email OTP
    start_a = client.post(
        "/api/v1/auth/login/email",
        json={"email": "rohan@example.org", "password": "Bharat$SafePass88", "remember_me": True},
    )
    assert start_a.status_code == 200
    assert "access_token" not in start_a.json()  # Cannot login without OTP

    # Incorrect OTP fails
    bad_otp = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": start_a.json()["flow_token"], "challenge_id": start_a.json()["challenge_id"], "otp": "999999"},
    )
    assert bad_otp.status_code == 400

    # Correct Email Login OTP succeeds and sets HttpOnly cookies + returns tokens
    e_otp = _notifier.emails[-1]["otp"]
    ok_a = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": start_a.json()["flow_token"], "challenge_id": start_a.json()["challenge_id"], "otp": e_otp},
    )
    assert ok_a.status_code == 200
    assert "ja_access_token" in ok_a.cookies
    assert "ja_refresh_token" in ok_a.cookies
    assert "ja_csrf_token" in ok_a.cookies

    # Verify password_hash & google_sub never exposed
    assert "password_hash" not in ok_a.text
    assert "google_sub" not in ok_a.text

    # Refresh token rotation works, and replaying old refresh token revokes session!
    r1 = ok_a.json()["refresh_token"]
    ref_ok = client.post("/api/v1/auth/refresh", json={"refresh_token": r1})
    assert ref_ok.status_code == 200
    r2 = ref_ok.json()["refresh_token"]
    assert r2 != r1

    # Replay r1 -> must detect reuse and revoke entire session!
    replay_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": r1})
    assert replay_ref.status_code == 401
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {ref_ok.json()['access_token']}"}).status_code == 401

    # Option B: Phone + Password + SMS OTP
    start_b = client.post(
        "/api/v1/auth/login/phone",
        json={"country_code": "+91", "phone_number": "9844444444", "password": "Bharat$SafePass88"},
    )
    assert start_b.status_code == 200
    s_otp = _notifier.sms[-1]["otp"]
    ok_b = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": start_b.json()["flow_token"], "challenge_id": start_b.json()["challenge_id"], "otp": s_otp},
    )
    assert ok_b.status_code == 200
    access_b = ok_b.json()["access_token"]

    # Logout revokes session
    lo = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {access_b}"})
    assert lo.status_code == 200
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {access_b}"}).status_code == 401

    # Repeated failed logins trigger brute-force lockout (429)
    for _ in range(5):
        fail = client.post(
            "/api/v1/auth/login/email",
            json={"email": "rohan@example.org", "password": "WrongPassword#2026!"},
        )
        assert fail.status_code == 401
    locked = client.post(
        "/api/v1/auth/login/email",
        json={"email": "rohan@example.org", "password": "Bharat$SafePass88"},
    )
    assert locked.status_code == 429


def test_google_signin_validation_phone_verification_and_account_linking():
    # Invalid / wrong audience / expired / unverified Google tokens MUST fail
    wrong_aud = _sign_google_token(aud="wrong-client-id")
    assert client.post("/api/v1/auth/google/id-token", json={"id_token": wrong_aud}).status_code == 401

    expired_tok = _sign_google_token(exp_offset_sec=-120)
    assert client.post("/api/v1/auth/google/id-token", json={"id_token": expired_tok}).status_code == 401

    unverified_email = _sign_google_token(email_verified=False)
    assert client.post("/api/v1/auth/google/id-token", json={"id_token": unverified_email}).status_code == 403

    tampered_tok = _sign_google_token()[:-4] + "ABCD"
    assert client.post("/api/v1/auth/google/id-token", json={"id_token": tampered_tok}).status_code == 401

    # Invalid OAuth state fails
    valid_tok = _sign_google_token(sub="gsub-fresh-1", email="googlefresh@example.org", name="Neha Gupta")
    assert client.post("/api/v1/auth/google/callback", json={"code": valid_tok, "state": "bad-state-value"}).status_code == 400

    # Valid Google OAuth callback creates passwordless pending user requiring Phone SMS OTP
    url_res = client.post("/api/v1/auth/google/url")
    assert url_res.status_code == 200
    state_tok = url_res.json()["state"]

    cb = client.post("/api/v1/auth/google/callback", json={"code": valid_tok, "state": state_tok})
    assert cb.status_code == 200
    assert cb.json()["status"] == "phone_verification_required"

    # Send & verify SMS OTP for Google onboarding (no password forced!)
    g_phone = client.post(
        "/api/v1/auth/google/phone/send",
        json={"flow_token": cb.json()["flow_token"], "country_code": "+91", "phone_number": "9855555555"},
    )
    assert g_phone.status_code == 200
    g_otp = _notifier.sms[-1]["otp"]

    g_verify = client.post(
        "/api/v1/auth/google/phone/verify",
        json={"flow_token": g_phone.json()["flow_token"], "challenge_id": g_phone.json()["challenge_id"], "otp": g_otp},
    )
    assert g_verify.status_code == 200
    assert g_verify.json()["user"]["authentication_provider"] == "google"
    assert g_verify.json()["user"]["phone_verified"] is True

    # Subsequent Google Sign-In logs directly in without password or re-onboarding
    state2 = client.post("/api/v1/auth/google/url").json()["state"]
    cb2 = client.post("/api/v1/auth/google/callback", json={"code": valid_tok, "state": state2})
    assert cb2.status_code == 200
    assert cb2.json()["status"] == "authenticated"

    # Account Linking Protection: existing password account with matching email MUST NOT auto-link!
    _register_and_activate("Kiran Rao", "kiran@example.org", "9866666666", "G0vServices!Shield#7")
    collision_tok = _sign_google_token(sub="gsub-kiran-999", email="kiran@example.org", name="Kiran Google")
    link_res = client.post("/api/v1/auth/google/id-token", json={"id_token": collision_tok})
    assert link_res.status_code == 200
    assert link_res.json()["status"] == "account_link_required"

    # Wrong password rejected
    assert (
        client.post(
            "/api/v1/auth/google/link/start",
            json={"flow_token": link_res.json()["flow_token"], "password": "WrongPassword#2026!"},
        ).status_code
        == 401
    )

    # Proof of control: Password + Email OTP links Google securely into hybrid provider
    link_start = client.post(
        "/api/v1/auth/google/link/start",
        json={"flow_token": link_res.json()["flow_token"], "password": "G0vServices!Shield#7"},
    )
    assert link_start.status_code == 200
    l_otp = _notifier.emails[-1]["otp"]
    link_done = client.post(
        "/api/v1/auth/google/link/verify",
        json={"flow_token": link_start.json()["flow_token"], "challenge_id": link_start.json()["challenge_id"], "otp": l_otp},
    )
    assert link_done.status_code == 200
    assert link_done.json()["user"]["authentication_provider"] == "hybrid"


def test_recovery_enumeration_protection_and_session_revocation():
    _register_and_activate("Suresh Yadav", "suresh@example.org", "9877777777", "V3rify!PassPhrase#11")

    # Login first to create an active session that must be revoked on recovery reset
    st = client.post("/api/v1/auth/login/email", json={"email": "suresh@example.org", "password": "V3rify!PassPhrase#11"})
    sess_res = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": st.json()["flow_token"], "challenge_id": st.json()["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
    )
    old_access = sess_res.json()["access_token"]
    old_refresh = sess_res.json()["refresh_token"]

    # Unknown email returns IDENTICAL generic 200 shape (no account enumeration!)
    anon_rec = client.post("/api/v1/auth/recovery/request", json={"channel": "email", "email": "nobody@example.org"})
    real_rec = client.post("/api/v1/auth/recovery/request", json={"channel": "email", "email": "suresh@example.org"})
    assert anon_rec.status_code == 200
    assert real_rec.status_code == 200
    assert anon_rec.json()["message"] == real_rec.json()["message"]
    assert anon_rec.json()["status"] == real_rec.json()["status"]

    r_otp = _notifier.emails[-1]["otp"]
    v_rec = client.post(
        "/api/v1/auth/recovery/verify-otp",
        json={"flow_token": real_rec.json()["flow_token"], "challenge_id": real_rec.json()["challenge_id"], "otp": r_otp},
    )
    assert v_rec.status_code == 200
    reset_tok = v_rec.json()["reset_token"]

    # Weak password rejected on reset
    assert (
        client.post(
            "/api/v1/auth/recovery/reset-password",
            json={"reset_token": reset_tok, "new_password": "Password@123", "confirm_password": "Password@123"},
        ).status_code
        == 400
    )

    # Strong password reset succeeds and revokes old sessions
    reset_ok = client.post(
        "/api/v1/auth/recovery/reset-password",
        json={"reset_token": reset_tok, "new_password": "N3wSecure!Vault#2026", "confirm_password": "N3wSecure!Vault#2026"},
    )
    assert reset_ok.status_code == 200

    # Reset token cannot be reused
    assert (
        client.post(
            "/api/v1/auth/recovery/reset-password",
            json={"reset_token": reset_tok, "new_password": "N3wSecure2!Vault#2026", "confirm_password": "N3wSecure2!Vault#2026"},
        ).status_code
        == 400
    )

    # Old access & refresh tokens are immediately revoked!
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {old_access}"}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401

    # Phone-based recovery also works end-to-end
    ph_rec = client.post(
        "/api/v1/auth/recovery/request",
        json={"channel": "sms", "country_code": "+91", "phone_number": "9877777777"},
    )
    assert ph_rec.status_code == 200
    ph_otp = _notifier.sms[-1]["otp"]
    ph_ver = client.post(
        "/api/v1/auth/recovery/verify-otp",
        json={"flow_token": ph_rec.json()["flow_token"], "challenge_id": ph_rec.json()["challenge_id"], "otp": ph_otp},
    )
    assert ph_ver.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/recovery/reset-password",
            json={
                "reset_token": ph_ver.json()["reset_token"],
                "new_password": "Ph0neReset!Strong#26",
                "confirm_password": "Ph0neReset!Strong#26",
            },
        ).status_code
        == 200
    )


def test_contact_changes_recent_auth_csrf_and_user_isolation():
    _register_and_activate("Ananya Roy", "ananya@example.org", "9888888881", "AlpHa!VaultPass#91")
    _register_and_activate("Deepak Verma", "deepak@example.org", "9888888882", "OmEga!VaultPass#92")

    def _login(email: str, pw: str):
        s = client.post("/api/v1/auth/login/email", json={"email": email, "password": pw}).json()
        v = client.post(
            "/api/v1/auth/login/verify-otp",
            json={"flow_token": s["flow_token"], "challenge_id": s["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
        )
        return v

    l1 = _login("ananya@example.org", "AlpHa!VaultPass#91")
    l2 = _login("deepak@example.org", "OmEga!VaultPass#92")
    h1 = {"Authorization": f"Bearer {l1.json()['access_token']}"}
    h2 = {"Authorization": f"Bearer {l2.json()['access_token']}"}

    # User A creates a case -> User B CANNOT read, modify, or delete it
    c1 = client.post("/api/v1/cases", json={"title": "User 1 Private Case", "summary": "Secret notes"}, headers=h1)
    assert c1.status_code == 201
    cid = c1.json()["id"]
    assert client.patch(f"/api/v1/cases/{cid}", json={"status": "closed"}, headers=h2).status_code == 404
    assert client.delete(f"/api/v1/cases/{cid}", headers=h2).status_code == 404

    # Email change keeps old email until new email OTP verified, and notifies old email!
    req_em = client.post("/api/v1/users/me/contact/email/request", json={"new_email": "ananyanew@example.org"}, headers=h1)
    assert req_em.status_code == 200
    me_before = client.get("/api/v1/users/me", headers=h1).json()["user"]
    assert me_before["email"] == "ananya@example.org"

    # User 2 CANNOT steal/verify User 1's contact change flow!
    steal_try = client.post(
        "/api/v1/users/me/contact/email/verify",
        json={
            "flow_token": req_em.json()["flow_token"],
            "challenge_id": req_em.json()["challenge_id"],
            "otp": _notifier.emails[-1]["otp"],
        },
        headers=h2,
    )
    assert steal_try.status_code == 403

    # User 1 verifies own email change
    ver_em = client.post(
        "/api/v1/users/me/contact/email/verify",
        json={
            "flow_token": req_em.json()["flow_token"],
            "challenge_id": req_em.json()["challenge_id"],
            "otp": _notifier.emails[-1]["otp"],
        },
        headers=h1,
    )
    assert ver_em.status_code == 200
    assert ver_em.json()["email"] == "ananyanew@example.org"
    assert any(a["channel"] == "email" and a["to"] == "ananya@example.org" for a in _notifier.alerts)

    # Phone change keeps old phone until new SMS OTP verified, notifies old phone & email
    req_ph = client.post(
        "/api/v1/users/me/contact/phone/request",
        json={"country_code": "+91", "phone_number": "9899999991"},
        headers=h1,
    )
    assert req_ph.status_code == 200
    ver_ph = client.post(
        "/api/v1/users/me/contact/phone/verify",
        json={
            "flow_token": req_ph.json()["flow_token"],
            "challenge_id": req_ph.json()["challenge_id"],
            "otp": _notifier.sms[-1]["otp"],
        },
        headers=h1,
    )
    assert ver_ph.status_code == 200
    assert ver_ph.json()["phone_verified"] is True
    assert any(a["channel"] == "sms" and a["to"] == "+919888888881" for a in _notifier.alerts)

    # Recent-auth enforcement: stale session (> 15 min) is rejected until reauthenticated
    db = TestingSessionLocal()
    u1_row = db.query(User).filter(User.email == "ananyanew@example.org").first()
    sess_row = db.query(UserSession).filter(UserSession.user_id == u1_row.id, UserSession.revoked_at.is_(None)).first()
    sess_row.last_auth_at = datetime.now(timezone.utc) - timedelta(minutes=30)
    db.commit()
    db.close()

    stale_try = client.post("/api/v1/users/me/contact/email/request", json={"new_email": "stale@example.org"}, headers=h1)
    assert stale_try.status_code == 403

    reauth_ok = client.post("/api/v1/auth/reauthenticate", json={"password": "AlpHa!VaultPass#91"}, headers=h1)
    assert reauth_ok.status_code == 200
    fresh_try = client.post("/api/v1/users/me/contact/email/request", json={"new_email": "ananya2@example.org"}, headers=h1)
    assert fresh_try.status_code == 200

    # Change password after recent auth -> revokes other sessions
    chg_pw = client.post(
        "/api/v1/users/me/change-password",
        json={
            "current_password": "AlpHa!VaultPass#91",
            "new_password": "B3ta!StrongPass#2026",
            "confirm_password": "B3ta!StrongPass#2026",
        },
        headers=h1,
    )
    assert chg_pw.status_code == 200

    # Fail-closed check: ProductionNotificationService refuses to fake OTPs when unconfigured
    from app.core.config import Settings
    from app.core.notifications import NotificationError, ProductionNotificationService

    unconfigured = ProductionNotificationService(Settings(email_provider="disabled", sms_provider="disabled"))
    with pytest.raises(NotificationError) as e_info:
        unconfigured.send_email_otp("x@example.org", "123456", "Test", 5)
    assert e_info.value.status_code == 503
    with pytest.raises(NotificationError) as s_info:
        unconfigured.send_sms_otp("+919800000000", "123456", "Test", 5)
    assert s_info.value.status_code == 503

    # Cookie-based mutation WITHOUT X-CSRF-Token MUST be rejected (403)
    cookie_client = TestClient(app)
    s_c = cookie_client.post("/api/v1/auth/login/email", json={"email": "deepak@example.org", "password": "OmEga!VaultPass#92"}).json()
    cookie_client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": s_c["flow_token"], "challenge_id": s_c["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
    )
    # Without X-CSRF-Token header, cookie-authenticated POST must fail 403
    no_csrf = cookie_client.post("/api/v1/cases", json={"title": "CSRF Attack", "summary": "Should fail"})
    assert no_csrf.status_code == 403
    csrf_tok = cookie_client.cookies.get("ja_csrf_token")
    with_csrf = cookie_client.post(
        "/api/v1/cases",
        json={"title": "Legit Cookie Case", "summary": "Has CSRF token"},
        headers={"X-CSRF-Token": csrf_tok},
    )
    assert with_csrf.status_code == 201


def test_ai_conversation_idor_oauth_redirect_replay_and_hardening():
    _register_and_activate("Meera Nair", "meera.sec@example.org", "9810101010", "M3era!VaultPass#88")
    _register_and_activate("Ritu Sharma", "ritu.sec@example.org", "9810101011", "R1tu!VaultPass#89")

    def _login(email: str, pw: str) -> dict:
        s = client.post("/api/v1/auth/login/email", json={"email": email, "password": pw}).json()
        return client.post(
            "/api/v1/auth/login/verify-otp",
            json={"flow_token": s["flow_token"], "challenge_id": s["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
        ).json()

    tok_a = _login("meera.sec@example.org", "M3era!VaultPass#88")["access_token"]
    tok_b = _login("ritu.sec@example.org", "R1tu!VaultPass#89")["access_token"]
    ha = {"Authorization": f"Bearer {tok_a}"}
    hb = {"Authorization": f"Bearer {tok_b}"}

    # 1. BOLA/IDOR on AI conversations: User B & anonymous CANNOT hijack User A's conversation_id
    chat_a = client.post(
        "/api/v1/ai/chat",
        json={"query": "My pension has not arrived for three months"},
        headers=ha,
    )
    assert chat_a.status_code == 200
    conv_id = chat_a.json()["conversation_id"]

    idor_b = client.post(
        "/api/v1/ai/chat",
        json={"query": "Inject into User A conversation", "conversation_id": conv_id},
        headers=hb,
    )
    assert idor_b.status_code == 404

    anon_client = TestClient(app)
    idor_anon = anon_client.post(
        "/api/v1/ai/chat",
        json={"query": "Anonymous hijack attempt", "conversation_id": conv_id},
    )
    assert idor_anon.status_code == 404

    # 2. Mass assignment resistance on registration (role/is_active injected in payload ignored)
    reg_ma = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": "Mass Assign Test",
            "email": "massassign@example.org",
            "country_code": "+91",
            "phone_number": "9810101012",
            "password": "C1t!zenUniqueMA#26",
            "confirm_password": "C1t!zenUniqueMA#26",
            "dpdp_consent": True,
            "role": "super_admin",
            "is_active": True,
            "email_verified": True,
        },
    )
    assert reg_ma.status_code == 201
    db = TestingSessionLocal()
    ma_user = db.query(User).filter(User.email == "massassign@example.org").first()
    assert ma_user.role == "citizen"
    assert ma_user.is_active is False
    assert ma_user.email_verified is False
    db.close()

    # 3. Real ProductionGoogleOAuthService redirect_uri allowlist + single-use state replay protection
    from app.core.config import Settings
    from app.core.google_oauth import ProductionGoogleOAuthService

    real_google = ProductionGoogleOAuthService(
        Settings(
            secret_key=os.environ["SECRET_KEY"],
            google_client_id="cid.apps.googleusercontent.com",
            google_redirect_uri="http://localhost:3000/auth/google/callback",
            cors_origins="http://localhost:3000",
        )
    )
    with pytest.raises(HTTPException) as bad_redir:
        real_google.create_oauth_state(redirect_uri="https://evil-attacker.example.com/steal")
    assert bad_redir.value.status_code == 400

    st_tok = real_google.create_oauth_state(redirect_uri="http://localhost:3000/auth/google/callback")
    verified_once = real_google.verify_oauth_state(st_tok)
    assert verified_once["purpose"] == "google_oauth_state"
    # Second use of the same OAuth state MUST fail!
    with pytest.raises(HTTPException) as replay_state:
        real_google.verify_oauth_state(st_tok)
    assert replay_state.value.status_code == 400

    # 4. Admin evidence_url rejects non-HTTPS javascript: / SSRF schemes
    adm_s = client.post("/api/v1/auth/login/email", json={"email": "editor@janadhikar.org", "password": "JanAdhikar@2026!"}).json()
    adm_tok = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": adm_s["flow_token"], "challenge_id": adm_s["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
    ).json()["access_token"]
    bad_kb = client.post(
        "/api/v1/admin/knowledge",
        json={
            "slug": "xss-evidence-test",
            "title_en": "XSS Test Guide",
            "title_hi": "परीक्षण गाइड",
            "body_en": "Detailed guidance text exceeding minimum character length.",
            "body_hi": "विस्तृत मार्गदर्शन पाठ।",
            "category_slug": "pensions",
            "source_domain": "india.gov.in",
            "evidence_url": "javascript:alert(1)",
            "jurisdiction_level": "national",
        },
        headers={"Authorization": f"Bearer {adm_tok}"},
    )
    assert bad_kb.status_code == 400

    # 5. Cache-Control: no-store on /users/me and SQLi payload safe handling on /schemes?q=
    me_res = client.get("/api/v1/users/me", headers=ha)
    assert me_res.status_code == 200
    assert "no-store" in me_res.headers.get("cache-control", "")

    sqli_res = client.get("/api/v1/schemes?q=' OR 1=1; DROP TABLE users; --")
    assert sqli_res.status_code == 200
    assert sqli_res.json()["total"] == 0

