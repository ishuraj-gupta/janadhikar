"""Zero-Trust Security Attack Simulations & Regression Tests (Phases 3, 5, 6, 7, 8, 10, 12, 13)."""

from datetime import datetime, timedelta, timezone
import os
import tempfile
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

_tmp_db = os.path.join(tempfile.gettempdir(), f"janadhikar_zt_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"
os.environ["SECRET_KEY"] = "zt-test-secret-key-janadhikar-2026-strong"

from app.core.config import Settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.notifications import get_notification_service  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.seed import seed_all  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import ContentReport, OTPChallenge, User, UserPreference, UserSession  # noqa: E402

engine = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class ZeroTrustTestNotifier:
    def __init__(self):
        self.emails: list[dict] = []
        self.sms: list[dict] = []

    def send_email_otp(self, to_email: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        self.emails.append({"to": to_email, "otp": otp, "purpose": purpose_label})

    def send_sms_otp(self, to_phone_e164: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        self.sms.append({"to": to_phone_e164, "otp": otp, "purpose": purpose_label})

    def send_security_alert_email(self, to_email: str, subject: str, body: str) -> None:
        pass

    def send_security_alert_sms(self, to_phone_e164: str, body: str) -> None:
        pass


_notifier = ZeroTrustTestNotifier()


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _disable_captcha_unless_explicit():
    from app.core.config import get_settings

    get_settings().captcha_enabled = False
    yield


@pytest.fixture(scope="module", autouse=True)
def setup_module():
    from app.core.config import get_settings
    from app.core.rate_limit import _memory_buckets

    get_settings().captcha_enabled = False
    _memory_buckets.clear()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_notification_service] = lambda: _notifier
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_all(db)
    db.close()
    yield
    engine.dispose()
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)


client = TestClient(app)


def _register_and_activate(name: str, email: str, phone: str, password: str) -> str:
    r = client.post(
        "/api/v1/auth/register/start",
        json={
            "full_name": name,
            "email": email,
            "country_code": "+91",
            "phone_number": phone,
            "password": password,
            "confirm_password": password,
            "preferred_language": "en",
            "dpdp_consent": True,
        },
    )
    assert r.status_code == 201, r.text
    e_otp = _notifier.emails[-1]["otp"]
    ev = client.post(
        "/api/v1/auth/register/verify-email",
        json={"flow_token": r.json()["flow_token"], "challenge_id": r.json()["challenge_id"], "otp": e_otp},
    )
    assert ev.status_code == 200, ev.text
    s_otp = _notifier.sms[-1]["otp"]
    pv = client.post(
        "/api/v1/auth/register/verify-phone",
        json={"flow_token": ev.json()["flow_token"], "challenge_id": ev.json()["challenge_id"], "otp": s_otp},
    )
    assert pv.status_code == 200, pv.text

    # Return user id
    db = TestingSessionLocal()
    uid = str(db.query(User).filter(User.email == email.lower()).first().id)
    db.close()
    return uid


def _login(email: str, password: str) -> dict:
    s = client.post("/api/v1/auth/login/email", json={"email": email, "password": password})
    assert s.status_code == 200, s.text
    otp = _notifier.emails[-1]["otp"]
    v = client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": s.json()["flow_token"], "challenge_id": s.json()["challenge_id"], "otp": otp},
    )
    assert v.status_code == 200, v.text
    return v.json()


def test_attack_simulations_isolation_idor_rbac_and_tokens():
    # Create User A, User B
    uid_a = _register_and_activate("User Alpha", "zt.alpha@example.org", "9820000001", "Kx9!VaultMint#71")
    uid_b = _register_and_activate("User Beta", "zt.beta@example.org", "9820000002", "Qm4!VaultPine#72")

    sess_a = _login("zt.alpha@example.org", "Kx9!VaultMint#71")
    sess_b = _login("zt.beta@example.org", "Qm4!VaultPine#72")
    ha = {"Authorization": f"Bearer {sess_a['access_token']}"}
    hb = {"Authorization": f"Bearer {sess_b['access_token']}"}

    # User A creates private case, conversation, and generated document
    case_a = client.post(
        "/api/v1/cases",
        json={"title": "Alpha Private Grievance", "summary": "Confidential claim"},
        headers=ha,
    )
    assert case_a.status_code == 201
    case_a_id = case_a.json()["id"]

    conv_a = client.post(
        "/api/v1/ai/chat",
        json={"query": "My pension has not arrived for three months"},
        headers=ha,
    )
    assert conv_a.status_code == 200
    conv_a_id = conv_a.json()["conversation_id"]

    a_sessions = client.get("/api/v1/users/me/sessions", headers=ha).json()["items"]
    a_sid = a_sessions[0]["id"]

    # Attack 1 & 4: User B attempts cross-user IDOR/BOLA on A's case, conversation, and session
    assert client.get(f"/api/v1/cases/{case_a_id}", headers=hb).status_code == 404
    assert client.patch(f"/api/v1/cases/{case_a_id}", json={"status": "closed"}, headers=hb).status_code == 404
    assert client.post(
        f"/api/v1/cases/{case_a_id}/events",
        json={"event_type": "hijack", "description": "Injected by B"},
        headers=hb,
    ).status_code == 404
    assert client.delete(f"/api/v1/cases/{case_a_id}", headers=hb).status_code == 404
    assert client.post(
        "/api/v1/ai/chat",
        json={"query": "Read/inject into A conversation", "conversation_id": conv_a_id},
        headers=hb,
    ).status_code == 404
    assert client.delete(f"/api/v1/users/me/sessions/{a_sid}", headers=hb).status_code == 404

    # Attack 2 & 5: DevTools token tampering, alg=none, wrong secret, and privilege escalation
    forged_hs = jwt.encode(
        {
            "sub": uid_a,
            "role": "super_admin",
            "type": "access",
            "sv": 1,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=15)).timestamp()),
        },
        "wrong-attacker-secret-key-32-chars-minimum!",
        algorithm="HS256",
    )
    assert client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {forged_hs}"}).status_code == 401

    none_tok = jwt.encode({"sub": uid_b, "role": "super_admin", "type": "access"}, "", algorithm="none")
    assert client.get("/api/v1/admin/analytics", headers={"Authorization": f"Bearer {none_tok}"}).status_code == 401

    # Citizen B calls Admin APIs directly
    for path in ["/api/v1/admin/analytics", "/api/v1/admin/users", "/api/v1/admin/audit-logs", "/api/v1/admin/reports"]:
        assert client.get(path, headers=hb).status_code == 403
    assert (
        client.patch(f"/api/v1/admin/users/{uid_b}/role", json={"role": "super_admin"}, headers=hb).status_code == 403
    )

    # Attack 3: Unauthenticated direct access to protected APIs (fresh cookie-free client)
    anon_client = TestClient(app)
    for method, path in [
        ("GET", "/api/v1/users/me"),
        ("GET", "/api/v1/users/me/export"),
        ("GET", "/api/v1/users/me/sessions"),
        ("DELETE", "/api/v1/users/me"),
        ("GET", "/api/v1/cases"),
        ("POST", "/api/v1/cases"),
        ("GET", f"/api/v1/cases/{case_a_id}"),
        ("GET", "/api/v1/admin/users"),
    ]:
        resp = anon_client.request(method, path)
        assert resp.status_code == 401, f"{method} {path} returned {resp.status_code}"

    # Attack 4b: Anonymous conversation binding resists same-IP different-UA hijacking
    anon_a = TestClient(app)
    anon_1 = anon_a.post(
        "/api/v1/ai/chat",
        json={"query": "My pension has not arrived for three months"},
        headers={"User-Agent": "CitizenBrowserA/1.0"},
    )
    assert anon_1.status_code == 200
    anon_conv_id = anon_1.json()["conversation_id"]
    anon_b = TestClient(app)
    anon_2 = anon_b.post(
        "/api/v1/ai/chat",
        json={"query": "Same IP hijack", "conversation_id": anon_conv_id},
        headers={"User-Agent": "AttackerBrowserB/2.0"},
    )
    assert anon_2.status_code == 404


def test_admin_recent_auth_role_revocation_and_state_admin_scope():
    admin_sess = _login("superadmin@janadhikar.org", "JanAdhikar@2026!")
    adm_h = {"Authorization": f"Bearer {admin_sess['access_token']}"}

    # Create target user + state_admin user
    target_uid = _register_and_activate("Target Ops", "zt.target@example.org", "9820000003", "Rp7!VaultCedar#73")
    target_sess = _login("zt.target@example.org", "Rp7!VaultCedar#73")
    target_h = {"Authorization": f"Bearer {target_sess['access_token']}"}

    # Self-demotion blocked
    admin_me = client.get("/api/v1/users/me", headers=adm_h).json()["user"]["id"]
    self_demote = client.patch(f"/api/v1/admin/users/{admin_me}/role", json={"role": "citizen"}, headers=adm_h)
    assert self_demote.status_code == 400

    # Stale super_admin session (>15m) CANNOT change roles without re-authentication
    db = TestingSessionLocal()
    adm_sess_row = db.query(UserSession).filter(UserSession.user_id == uuid.UUID(admin_me), UserSession.revoked_at.is_(None)).first()
    adm_sess_row.last_auth_at = datetime.now(timezone.utc) - timedelta(minutes=30)
    db.commit()
    db.close()

    stale_role_chg = client.patch(f"/api/v1/admin/users/{target_uid}/role", json={"role": "reviewer"}, headers=adm_h)
    assert stale_role_chg.status_code == 403

    # Re-authenticate -> role update succeeds AND immediately revokes target's old sessions
    assert client.post("/api/v1/auth/reauthenticate", json={"password": "JanAdhikar@2026!"}, headers=adm_h).status_code == 200
    ok_role_chg = client.patch(f"/api/v1/admin/users/{target_uid}/role", json={"role": "reviewer"}, headers=adm_h)
    assert ok_role_chg.status_code == 200
    assert ok_role_chg.json()["sessions_revoked"] >= 1

    # Old access & refresh tokens of target user are immediately rejected
    assert client.get("/api/v1/users/me", headers=target_h).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": target_sess["refresh_token"]}).status_code == 401

    # State admin isolation check: UP state_admin cannot create national or MH knowledge article
    db = TestingSessionLocal()
    sa_user = User(
        email="up.stateadmin@janadhikar.org",
        email_verified=True,
        phone_number="+919820000009",
        phone_verified=True,
        full_name="UP State Admin",
        password_hash=hash_password("State!AdminPass#2026"),
        authentication_provider="password",
        account_status="active",
        role="state_admin",
        assigned_state_code="UP",
        is_active=True,
    )
    db.add(sa_user)
    db.flush()
    db.add(UserPreference(user_id=sa_user.id, preferred_language="en"))
    db.commit()
    db.close()

    sa_tok = _login("up.stateadmin@janadhikar.org", "State!AdminPass#2026")["access_token"]
    sa_h = {"Authorization": f"Bearer {sa_tok}"}

    cross_state = client.post(
        "/api/v1/admin/knowledge",
        json={
            "slug": "kb-cross-state-mh",
            "title_en": "Unauthorized MH Guide",
            "title_hi": "अनधिकृत महाराष्ट्र गाइड",
            "body_en": "Detailed guidance exceeding minimum length for test validation.",
            "body_hi": "विस्तृत परीक्षण मार्गदर्शन।",
            "category_slug": "pensions",
            "source_domain": "india.gov.in",
            "evidence_url": "https://www.india.gov.in",
            "jurisdiction_level": "state",
            "state_code": "MH",
        },
        headers=sa_h,
    )
    assert cross_state.status_code == 403

    own_state = client.post(
        "/api/v1/admin/knowledge",
        json={
            "slug": "kb-own-state-up",
            "title_en": "Authorized UP Guide",
            "title_hi": "उत्तर प्रदेश गाइड",
            "body_en": "Detailed guidance exceeding minimum length for test validation.",
            "body_hi": "विस्तृत परीक्षण मार्गदर्शन।",
            "category_slug": "pensions",
            "source_domain": "india.gov.in",
            "evidence_url": "https://www.india.gov.in",
            "jurisdiction_level": "state",
            "state_code": "UP",
        },
        headers=sa_h,
    )
    assert own_state.status_code == 201


def test_expired_cookie_logout_reauth_lockout_dpdp_erasure_and_prod_guards():
    # 1. Cookie logout works even after ja_access_token expired, revoking session & clearing cookies
    _register_and_activate("Cookie User", "zt.cookie@example.org", "9820000004", "Wn8!VaultMaple#74")
    c_client = TestClient(app)
    s = c_client.post("/api/v1/auth/login/email", json={"email": "zt.cookie@example.org", "password": "Wn8!VaultMaple#74"}).json()
    v = c_client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": s["flow_token"], "challenge_id": s["challenge_id"], "otp": _notifier.emails[-1]["otp"]},
    )
    assert v.status_code == 200
    csrf_tok = c_client.cookies.get("ja_csrf_token")
    old_refresh = v.json()["refresh_token"]

    # Overwrite ja_access_token cookie with an already-expired JWT
    from app.core.config import get_settings

    active_secret = get_settings().secret_key
    expired_access = jwt.encode(
        {
            "sub": v.json()["user"]["id"],
            "role": "citizen",
            "type": "access",
            "sv": 1,
            "sid": jwt.decode(v.json()["access_token"], active_secret, algorithms=["HS256"])["sid"],
            "iat": 1000,
            "exp": 1001,
        },
        active_secret,
        algorithm="HS256",
    )
    c_client.cookies.set("ja_access_token", expired_access)

    # Logout without CSRF must still fail 403
    assert c_client.post("/api/v1/auth/logout").status_code == 403
    # Logout WITH CSRF must succeed (200) even though access cookie expired, and revoke refresh session
    lo = c_client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_tok})
    assert lo.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401

    # 2. Re-authentication brute force revokes active session (401) AND triggers account lockout (429 on login)
    fresh = _login("zt.cookie@example.org", "Wn8!VaultMaple#74")
    fh = {"Authorization": f"Bearer {fresh['access_token']}"}
    for _ in range(5):
        bad_r = client.post("/api/v1/auth/reauthenticate", json={"password": "WrongPassword!999"}, headers=fh)
        assert bad_r.status_code == 401
    revoked_try = client.post("/api/v1/auth/reauthenticate", json={"password": "Wn8!VaultMaple#74"}, headers=fh)
    assert revoked_try.status_code == 401
    locked_login = client.post(
        "/api/v1/auth/login/email",
        json={"email": "zt.cookie@example.org", "password": "Wn8!VaultMaple#74"},
    )
    assert locked_login.status_code == 429

    # Create fresh unlocked session after test lockout reset for DPDP header + erasure checks
    db = TestingSessionLocal()
    cu = db.query(User).filter(User.email == "zt.cookie@example.org").first()
    cu.failed_login_attempts = 0
    cu.locked_until = None
    db.commit()
    db.close()
    fresh2 = _login("zt.cookie@example.org", "Wn8!VaultMaple#74")
    fh = {"Authorization": f"Bearer {fresh2['access_token']}"}

    # 3. Private route Cache-Control: no-store + zero sensitive hash/OTP exposure
    for ep in ["/api/v1/users/me", "/api/v1/cases"]:
        res = client.get(ep, headers=fh)
        assert res.status_code == 200
        assert "no-store" in res.headers.get("cache-control", "")
        body = res.text
        assert "password_hash" not in body
        assert "otp_hash" not in body
        assert "secret_key" not in body

    # 4. DPDP Right to Erasure cleans up user + OTP challenges + ContentReport email
    db = TestingSessionLocal()
    db.add(
        ContentReport(
            entity_type="scheme",
            entity_id="pm-kisan",
            reporter_email="zt.cookie@example.org",
            reason="Correction",
            details="Test cleanup on account deletion",
        )
    )
    db.commit()
    db.close()

    assert client.delete("/api/v1/users/me", headers=fh).status_code == 200
    db = TestingSessionLocal()
    assert db.query(User).filter(User.email == "zt.cookie@example.org").first() is None
    rem_rep = db.query(ContentReport).filter(ContentReport.reporter_email == "zt.cookie@example.org").first()
    assert rem_rep is None
    assert db.query(OTPChallenge).filter(OTPChallenge.target_value == "zt.cookie@example.org").first() is None
    db.close()

    # 5. Production startup config & production seed safety checks
    with pytest.raises(RuntimeError):
        Settings(
            environment="production",
            secret_key="dev-only-change-in-production-janadhikar-2026-key",
        ).validate_production_security()
    with pytest.raises(RuntimeError):
        Settings(environment="production", secret_key="too-short").validate_production_security()
    with pytest.raises(RuntimeError):
        Settings(
            environment="production",
            secret_key="a-very-strong-random-32-plus-char-prod-secret",
            cors_origins="*",
        ).validate_production_security()

    # Verify production seed_all creates NO active password users with hardcoded password
    prod_db_path = os.path.join(tempfile.gettempdir(), f"janadhikar_prod_seed_{uuid.uuid4().hex}.db")
    prod_engine = create_engine(f"sqlite:///{prod_db_path}", connect_args={"check_same_thread": False})
    ProdSession = sessionmaker(bind=prod_engine)
    Base.metadata.create_all(bind=prod_engine)
    old_env = os.environ.get("ENVIRONMENT")
    old_secret = os.environ.get("SECRET_KEY")
    try:
        import app.db.seed as seed_mod
        from app.core.config import get_settings

        os.environ["ENVIRONMENT"] = "production"
        os.environ["SECRET_KEY"] = "a-very-strong-random-32-plus-char-prod-secret"
        get_settings.cache_clear()
        pdb = ProdSession()
        seed_mod.seed_all(pdb)
        active_users = pdb.query(User).filter(User.is_active == True).all()  # noqa: E712
        pw_users = pdb.query(User).filter(User.password_hash.is_not(None)).all()
        assert len(active_users) == 0
        assert len(pw_users) == 0
        pdb.close()
    finally:
        if old_env is None:
            os.environ.pop("ENVIRONMENT", None)
        else:
            os.environ["ENVIRONMENT"] = old_env
        if old_secret is not None:
            os.environ["SECRET_KEY"] = old_secret
        get_settings.cache_clear()
        prod_engine.dispose()
        if os.path.exists(prod_db_path):
            os.remove(prod_db_path)


def test_google_signin_activates_without_sms_deadlock_when_sms_disabled():
    from app.core.google_oauth import get_google_oauth_service
    from app.core.notifications import ProductionNotificationService
    from tests.test_auth_security_full import TestGoogleOAuthService, _sign_google_token

    prev_google = app.dependency_overrides.get(get_google_oauth_service)
    app.dependency_overrides[get_google_oauth_service] = lambda: TestGoogleOAuthService()
    app.dependency_overrides[get_notification_service] = lambda: ProductionNotificationService(
        Settings(sms_provider="disabled", email_provider="disabled")
    )
    try:
        tok = _sign_google_token(
            sub="gsub-no-sms-prod-1",
            email="google.nosms@example.org",
            name="Ishu Google",
        )
        res = client.post("/api/v1/auth/google/id-token", json={"id_token": tok})
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["status"] == "authenticated"
        assert data["user"]["email"] == "google.nosms@example.org"
        assert data["user"]["email_verified"] is True
        assert data["user"]["phone_verified"] is False
        assert data["user"]["authentication_provider"] == "google"
        me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {data['access_token']}"})
        assert me.status_code == 200
    finally:
        app.dependency_overrides[get_notification_service] = lambda: _notifier
        if prev_google is not None:
            app.dependency_overrides[get_google_oauth_service] = prev_google
        else:
            app.dependency_overrides.pop(get_google_oauth_service, None)


def test_google_pkce_nonce_and_per_target_rate_limit():
    from urllib.parse import parse_qs, urlparse
    from app.core.google_oauth import ProductionGoogleOAuthService, verify_google_jwt_with_keys
    from app.core.rate_limit import check_rate_limit_key
    from tests.test_auth_security_full import _rsa_pub_jwk, _sign_google_token, _TEST_GOOGLE_CLIENT_ID

    svc = ProductionGoogleOAuthService(
        Settings(
            secret_key="zt-strong-test-secret-32-chars-minimum-1234",
            google_client_id=_TEST_GOOGLE_CLIENT_ID,
            google_redirect_uri="http://localhost:3000/auth/google/callback",
            cors_origins="http://localhost:3000",
        )
    )
    state_tok = svc.create_oauth_state("http://localhost:3000/auth/google/callback")
    auth_url = svc.build_authorization_url(state_tok, "http://localhost:3000/auth/google/callback")
    qs = parse_qs(urlparse(auth_url).query)
    assert qs["code_challenge_method"] == ["S256"]
    assert len(qs["code_challenge"][0]) >= 40
    assert len(qs["nonce"][0]) >= 16

    # Mismatched OIDC nonce must be rejected (401)
    tok_no_nonce = _sign_google_token(sub="gsub-nonce-1", email="nonce@example.org")
    with pytest.raises(Exception) as exc_info:
        verify_google_jwt_with_keys(
            tok_no_nonce,
            _TEST_GOOGLE_CLIENT_ID,
            [_rsa_pub_jwk],
            expected_nonce=qs["nonce"][0],
        )
    assert exc_info.value.status_code == 401

    # Per-target rate limiting enforces cap independent of client IP
    for _ in range(5):
        check_rate_limit_key("zt_target_rl", "victim@example.org", 5)
    with pytest.raises(Exception) as rl_exc:
        check_rate_limit_key("zt_target_rl", "victim@example.org", 5)
    assert rl_exc.value.status_code == 429


def test_harden_legacy_demo_accounts_and_operator_promotion():
    from app.core.config import get_settings
    from app.db.seed import harden_legacy_demo_accounts

    harden_db_path = os.path.join(tempfile.gettempdir(), f"janadhikar_harden_{uuid.uuid4().hex}.db")
    h_engine = create_engine(f"sqlite:///{harden_db_path}", connect_args={"check_same_thread": False})
    HSession = sessionmaker(bind=h_engine)
    Base.metadata.create_all(bind=h_engine)

    old_env = os.environ.get("ENVIRONMENT")
    old_secret = os.environ.get("SECRET_KEY")
    old_op = os.environ.get("BOOTSTRAP_SUPERADMIN_EMAIL")
    try:
        hdb = HSession()
        # Simulate pre-hardening seeded demo admin + real verified operator user
        demo_admin = User(
            email="superadmin@janadhikar.org",
            email_verified=True,
            phone_number="+919000000001",
            phone_verified=True,
            full_name="Demo SuperAdmin",
            password_hash=hash_password("JanAdhikar@2026!"),
            authentication_provider="password",
            account_status="active",
            role="super_admin",
            is_active=True,
        )
        op_user = User(
            email="operator@example.org",
            email_verified=True,
            phone_number=None,
            phone_verified=False,
            full_name="Real Operator",
            password_hash=None,
            authentication_provider="google",
            google_sub="gsub-op-1",
            account_status="active",
            role="citizen",
            is_active=True,
        )
        hdb.add_all([demo_admin, op_user])
        hdb.commit()

        os.environ["ENVIRONMENT"] = "production"
        os.environ["SECRET_KEY"] = "a-very-strong-random-32-plus-char-prod-secret"
        os.environ["BOOTSTRAP_SUPERADMIN_EMAIL"] = "operator@example.org"
        get_settings.cache_clear()

        result = harden_legacy_demo_accounts(hdb)
        assert result["disabled_demo_accounts"] == 1
        assert result["promoted_superadmins"] == 1

        hdb.refresh(demo_admin)
        hdb.refresh(op_user)
        assert demo_admin.is_active is False
        assert demo_admin.account_status == "system_disabled"
        assert demo_admin.password_hash is None
        assert op_user.role == "super_admin"
        hdb.close()
    finally:
        for k, v in [("ENVIRONMENT", old_env), ("SECRET_KEY", old_secret), ("BOOTSTRAP_SUPERADMIN_EMAIL", old_op)]:
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        get_settings.cache_clear()
        h_engine.dispose()
        if os.path.exists(harden_db_path):
            os.remove(harden_db_path)


def test_registration_requires_email_otp_and_fails_closed_on_delivery_error():
    from app.core.notifications import ProductionNotificationService

    app.dependency_overrides[get_notification_service] = lambda: ProductionNotificationService(
        Settings(email_provider="disabled", sms_provider="disabled")
    )
    try:
        # 1. When email delivery is disabled, registration MUST fail closed (503) and NEVER activate unverified account
        reg_disabled = client.post(
            "/api/v1/auth/register/start",
            json={
                "full_name": "Sunita Kumari",
                "email": "sunita.public@example.org",
                "country_code": "+91",
                "phone_number": "9833334444",
                "password": "S3cure!Jharkhand#2026",
                "confirm_password": "S3cure!Jharkhand#2026",
                "preferred_language": "hi",
                "state_code": "JH",
                "dpdp_consent": True,
            },
        )
        assert reg_disabled.status_code == 503

        # 2. Bypassing verification via direct login MUST fail (401/403) because account is not active
        bypass_login = client.post(
            "/api/v1/auth/login/email",
            json={"email": "sunita.public@example.org", "password": "S3cure!Jharkhand#2026"},
        )
        assert bypass_login.status_code in (401, 403)

        # 3. With a working notifier, registration issues 10-min (600s) Email OTP and remains pending until verified
        app.dependency_overrides[get_notification_service] = lambda: _notifier
        reg_ok = client.post(
            "/api/v1/auth/register/start",
            json={
                "full_name": "Sunita Kumari",
                "email": "sunita.public@example.org",
                "country_code": "+91",
                "phone_number": "9833334444",
                "password": "S3cure!Jharkhand#2026",
                "confirm_password": "S3cure!Jharkhand#2026",
                "preferred_language": "hi",
                "state_code": "JH",
                "dpdp_consent": True,
            },
        )
        assert reg_ok.status_code == 201, reg_ok.text
        rdata = reg_ok.json()
        assert rdata["status"] == "email_otp_required"
        assert rdata["expires_in"] == 600
        assert rdata["resend_cooldown"] == 60

        # Cannot log in before verifying email OTP
        pre_verify_login = client.post(
            "/api/v1/auth/login/email",
            json={"email": "sunita.public@example.org", "password": "S3cure!Jharkhand#2026"},
        )
        assert pre_verify_login.status_code == 403

        # Verify Email OTP activates account cleanly
        e_otp = _notifier.emails[-1]["otp"]
        ev = client.post(
            "/api/v1/auth/register/verify-email",
            json={
                "flow_token": rdata["flow_token"],
                "challenge_id": rdata["challenge_id"],
                "otp": e_otp,
            },
        )
        assert ev.status_code == 200, ev.text
        # Zero-Trust test notifier has SMS enabled -> completes SMS OTP; verify email_verified=True
        if ev.json()["status"] == "phone_otp_required":
            s_otp = _notifier.sms[-1]["otp"]
            pv = client.post(
                "/api/v1/auth/register/verify-phone",
                json={"flow_token": ev.json()["flow_token"], "challenge_id": ev.json()["challenge_id"], "otp": s_otp},
            )
            assert pv.status_code == 200
        else:
            assert ev.json()["status"] == "account_activated"
            assert ev.json()["email_verified"] is True

        # Reusing the same OTP must be rejected (single-use)
        reuse = client.post(
            "/api/v1/auth/register/verify-email",
            json={
                "flow_token": rdata["flow_token"],
                "challenge_id": rdata["challenge_id"],
                "otp": e_otp,
            },
        )
        assert reuse.status_code == 400

        # Verify ProductionNotificationService formats exact registration Email OTP subject & body
        captured_mail = {}
        svc = ProductionNotificationService(Settings(email_provider="smtp", smtp_host="localhost"))
        svc._send_email = lambda to, subj, html, txt: captured_mail.update({"to": to, "subj": subj, "txt": txt})
        svc.send_email_otp("citizen.check@example.org", "482910", "Account Registration (Email Verification)", 10)
        assert captured_mail["subj"] == "Verify Your Email Address — JanAdhikar"
        assert "Welcome to JanAdhikar!" in captured_mail["txt"]
        assert "482910" in captured_mail["txt"]
        assert "This code expires in 10 minutes." in captured_mail["txt"]
    finally:
        app.dependency_overrides[get_notification_service] = lambda: _notifier

    cfg_enabled = client.get("/api/v1/auth/google/config")
    assert cfg_enabled.status_code == 200
    assert cfg_enabled.json()["email_otp_enabled"] is True
    assert cfg_enabled.json()["sms_otp_enabled"] is True


def test_soft_gate_anonymous_ai_and_draft_quotas_enforced_on_backend():
    from app.core.rate_limit import _memory_buckets

    _memory_buckets.clear()
    anon_client = TestClient(app)
    anon_headers = {"User-Agent": "JanAdhikar-SoftGate-Client/1.0"}

    # 1. Anonymous user gets 3 free AI Assistant questions, then 4th is rejected with 401
    for idx, expected_rem in enumerate([2, 1, 0], start=1):
        res = anon_client.post(
            "/api/v1/ai/chat",
            json={"query": f"Pension payment delayed question {idx}"},
            headers=anon_headers,
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["free_preview_limit"] == 3
        assert body["free_preview_remaining"] == expected_rem

    blocked_chat = anon_client.post(
        "/api/v1/ai/chat",
        json={"query": "4th anonymous question without login"},
        headers=anon_headers,
    )
    assert blocked_chat.status_code == 401
    assert blocked_chat.headers.get("X-Auth-Required") == "true"

    # 2. Anonymous user gets 1 free document draft, then 2nd is rejected with 401
    draft_payload = {
        "template_slug": "pension-delay-grievance",
        "language": "en",
        "fields": {
            "applicant_name": "Ramesh Kumar",
            "state": "Jharkhand",
            "district": "Ranchi",
            "address": "Kanke Road",
            "scheme_name": "Old Age Pension",
            "application_id": "PEN-2026-99",
            "bank_name": "SBI",
            "delay_months": "2",
        },
    }
    first_draft = anon_client.post("/api/v1/ai/draft", json=draft_payload, headers=anon_headers)
    assert first_draft.status_code == 200, first_draft.text
    assert first_draft.json()["free_preview_limit"] == 1
    assert first_draft.json()["free_preview_remaining"] == 0

    second_draft = anon_client.post("/api/v1/ai/draft", json=draft_payload, headers=anon_headers)
    assert second_draft.status_code == 401
    assert second_draft.headers.get("X-Auth-Required") == "true"

    # 3. Signed-in citizen has unlimited AI chat & document drafting (free_preview_limit is None)
    _register_and_activate("Soft Gate Citizen", "zt.softgate@example.org", "9820000099", "Sg8!VaultOak#99")
    auth = _login("zt.softgate@example.org", "Sg8!VaultOak#99")
    tok_headers = {"Authorization": f"Bearer {auth['access_token']}", **anon_headers}

    auth_chat = anon_client.post(
        "/api/v1/ai/chat",
        json={"query": "Authenticated follow-up question on pension"},
        headers=tok_headers,
    )
    assert auth_chat.status_code == 200, auth_chat.text
    assert auth_chat.json()["free_preview_limit"] is None
    assert auth_chat.json()["free_preview_remaining"] is None

    auth_draft = anon_client.post("/api/v1/ai/draft", json=draft_payload, headers=tok_headers)
    assert auth_draft.status_code == 200, auth_draft.text
    assert auth_draft.json()["free_preview_limit"] is None


def test_captcha_required_single_use_and_10min_otp_expiry():
    from app.core.config import get_settings
    from app.core.captcha import generate_captcha_challenge
    from app.core.rate_limit import _memory_buckets

    _memory_buckets.clear()
    settings = get_settings()
    prev_captcha = settings.captcha_enabled
    settings.captcha_enabled = True
    c = TestClient(app)
    try:
        # 1. Endpoint serves valid base64 SVG challenge
        cap_res = c.get("/api/v1/auth/captcha")
        assert cap_res.status_code == 200
        assert cap_res.json()["image_data_url"].startswith("data:image/svg+xml;base64,")
        assert cap_res.json()["expires_in"] == 300

        # 2. Register & login without CAPTCHA are rejected with 400
        no_cap_reg = c.post(
            "/api/v1/auth/register/start",
            json={
                "full_name": "Captcha Test User",
                "email": "captcha.user@example.org",
                "country_code": "+91",
                "phone_number": "9844445555",
                "password": "C4ptcha!Pass#2026",
                "confirm_password": "C4ptcha!Pass#2026",
                "dpdp_consent": True,
            },
        )
        assert no_cap_reg.status_code == 400

        no_cap_login = c.post(
            "/api/v1/auth/login/email",
            json={"email": "captcha.user@example.org", "password": "C4ptcha!Pass#2026"},
        )
        assert no_cap_login.status_code == 400

        no_cap_phone = c.post(
            "/api/v1/auth/login/phone",
            json={"country_code": "+91", "phone_number": "9844445555", "password": "C4ptcha!Pass#2026"},
        )
        assert no_cap_phone.status_code == 400

        # 3. Wrong CAPTCHA answer is rejected with 400 AND consumes token (single-use)
        wrong_cap = c.post(
            "/api/v1/auth/login/email",
            json={
                "email": "captcha.user@example.org",
                "password": "C4ptcha!Pass#2026",
                "captcha_token": cap_res.json()["captcha_token"],
                "captcha_answer": "WRONG",
            },
        )
        assert wrong_cap.status_code == 400

        # 4. Valid CAPTCHA token from backend succeeds on register_start and sets 10-min (600s) OTP expiry
        import base64, re
        from app.core import captcha as captcha_mod

        known_code = "K7M2P"
        orig_choice = captcha_mod.secrets.choice
        idx = 0

        def _fake_choice(seq):
            nonlocal idx
            if isinstance(seq, str) and seq == captcha_mod._CAPTCHA_ALPHABET:
                ch = known_code[idx % len(known_code)]
                idx += 1
                return ch
            return orig_choice(seq)

        captcha_mod.secrets.choice = _fake_choice
        try:
            real_cap = generate_captcha_challenge()
        finally:
            captcha_mod.secrets.choice = orig_choice

        ok_reg = c.post(
            "/api/v1/auth/register/start",
            json={
                "full_name": "Captcha Verified User",
                "email": "captcha.ok@example.org",
                "country_code": "+91",
                "phone_number": "9844446666",
                "password": "C4ptcha!Pass#2026",
                "confirm_password": "C4ptcha!Pass#2026",
                "dpdp_consent": True,
                "captcha_token": real_cap["captcha_token"],
                "captcha_answer": known_code.lower(),
            },
        )
        assert ok_reg.status_code == 201, ok_reg.text
        assert ok_reg.json()["expires_in"] == 600

        # 5. Replaying the same solved CAPTCHA token is blocked (single-use)
        replay = c.post(
            "/api/v1/auth/login/email",
            json={
                "email": "captcha.ok@example.org",
                "password": "C4ptcha!Pass#2026",
                "captcha_token": real_cap["captcha_token"],
                "captcha_answer": known_code,
            },
        )
        assert replay.status_code == 400
    finally:
        settings.captcha_enabled = prev_captcha


def test_production_captcha_configuration_guard():
    from app.core.config import Settings

    strong_key = "a-very-strong-production-secret-key-2026"
    allowed_cors = "https://janadhikar-web.onrender.com"

    # 1. Production + CAPTCHA enabled -> passes
    Settings(
        environment="production",
        secret_key=strong_key,
        cors_origins=allowed_cors,
        captcha_enabled=True,
    ).validate_production_security()

    # 2. Production + CAPTCHA disabled -> fails closed
    with pytest.raises(RuntimeError, match="CAPTCHA_ENABLED=false is forbidden in production"):
        Settings(
            environment="production",
            secret_key=strong_key,
            cors_origins=allowed_cors,
            captcha_enabled=False,
        ).validate_production_security()

    # 3. Development + CAPTCHA disabled -> allowed
    Settings(
        environment="development",
        captcha_enabled=False,
    ).validate_production_security()

    # 4. Development + CAPTCHA enabled -> allowed
    Settings(
        environment="development",
        captcha_enabled=True,
    ).validate_production_security()


def test_distributed_security_state_and_fail_closed_captcha(monkeypatch):
    from fastapi import HTTPException
    from app.core import captcha as captcha_mod
    from app.core import rate_limit as rl_mod
    from app.core.captcha import generate_captcha_challenge, verify_captcha_challenge

    class FakeRedis:
        def __init__(self):
            self.kv = {}

        def incr(self, key):
            val = int(self.kv.get(key, 0)) + 1
            self.kv[key] = str(val)
            return val

        def expire(self, key, ttl):
            return True

        def set(self, key, value, ex=None, nx=False):
            if nx and key in self.kv:
                return False
            self.kv[key] = value
            return True

        def setex(self, key, ttl, value):
            self.kv[key] = value

        def get(self, key):
            return self.kv.get(key)

    class BrokenRedis:
        def set(self, *args, **kwargs):
            raise ConnectionError("Redis unavailable")

    fake_redis = FakeRedis()
    prev_redis_url = rl_mod.settings.redis_url
    prev_cap_redis = captcha_mod.get_settings().redis_url
    prev_cap_enabled = captcha_mod.get_settings().captcha_enabled

    try:
        rl_mod.settings.redis_url = "redis://localhost:6379/0"
        captcha_mod.get_settings().redis_url = "redis://localhost:6379/0"
        captcha_mod.get_settings().captcha_enabled = True
        monkeypatch.setattr(rl_mod, "_get_redis", lambda: fake_redis)

        # 1. Shared rate-limit counter across calls
        for _ in range(3):
            rl_mod.check_rate_limit_key("dist_test", "user-1", 3)
        with pytest.raises(HTTPException) as exc_rl:
            rl_mod.check_rate_limit_key("dist_test", "user-1", 3)
        assert exc_rl.value.status_code == 429

        # 2. Cross-worker CAPTCHA replay protection via shared Redis NX
        cap = generate_captcha_challenge()
        decoded = jwt.decode(
            cap["captcha_token"],
            captcha_mod.get_settings().secret_key,
            algorithms=[captcha_mod.get_settings().jwt_algorithm],
        )
        # Solve with known code via deterministic hash match using a helper challenge
        known_code = "AB34C"
        token = jwt.encode(
            {
                "purpose": "captcha",
                "jti": uuid.uuid4().hex,
                "code_hash": captcha_mod._hash_answer(known_code),
                "exp": decoded["exp"],
            },
            captcha_mod.get_settings().secret_key,
            algorithm=captcha_mod.get_settings().jwt_algorithm,
        )
        verify_captcha_challenge(token, known_code)
        with pytest.raises(HTTPException) as exc_replay:
            verify_captcha_challenge(token, known_code)
        assert exc_replay.value.status_code == 400

        # 3. Store outage must fail closed (503) when redis_url is configured
        monkeypatch.setattr(rl_mod, "_get_redis", lambda: BrokenRedis())
        token2 = jwt.encode(
            {
                "purpose": "captcha",
                "jti": uuid.uuid4().hex,
                "code_hash": captcha_mod._hash_answer(known_code),
                "exp": decoded["exp"],
            },
            captcha_mod.get_settings().secret_key,
            algorithm=captcha_mod.get_settings().jwt_algorithm,
        )
        with pytest.raises(HTTPException) as exc_down:
            verify_captcha_challenge(token2, known_code)
        assert exc_down.value.status_code == 503
    finally:
        rl_mod.settings.redis_url = prev_redis_url
        captcha_mod.get_settings().redis_url = prev_cap_redis
        captcha_mod.get_settings().captcha_enabled = prev_cap_enabled


def test_admin_totp_mfa_end_to_end(monkeypatch):
    from app.core import mfa as mfa_mod
    from app.core import security as sec_mod
    from app.models.models import AdminMfaConfig

    # Create a citizen, a state_admin, and a super_admin in isolated test DB
    _register_and_activate("User One", "mfa.citizen@example.org", "9811110001", "Vn7!CobaltOak#26")
    admin_uid = uuid.UUID(_register_and_activate("State Officer", "mfa.admin@example.org", "9811110002", "Km9!AmberRidge#26"))
    super_uid = uuid.UUID(_register_and_activate("Chief Officer", "mfa.super@example.org", "9811110003", "Pq4!SilverPine#26"))
    db = TestingSessionLocal()
    admin_user = db.query(User).filter(User.id == admin_uid).first()
    admin_user.role = "state_admin"
    admin_user.assigned_state_code = "MH"
    super_user = db.query(User).filter(User.id == super_uid).first()
    super_user.role = "super_admin"
    db.commit()
    db.close()

    citizen_login = _login("mfa.citizen@example.org", "Vn7!CobaltOak#26")
    citizen_headers = {"Authorization": f"Bearer {citizen_login['access_token']}"}
    assert client.post("/api/v1/auth/mfa/totp/enroll", headers=citizen_headers).status_code == 403

    prev_mfa_req = sec_mod.settings.admin_mfa_required
    try:
        sec_mod.settings.admin_mfa_required = True

        # 1. Admin without MFA verified cannot access /admin/analytics when admin_mfa_required=True
        admin_login = _login("mfa.admin@example.org", "Km9!AmberRidge#26")
        admin_headers = {"Authorization": f"Bearer {admin_login['access_token']}"}
        blocked = client.get("/api/v1/admin/analytics", headers=admin_headers)
        assert blocked.status_code == 403

        # 2. Admin can enroll in TOTP MFA (secret encrypted at rest)
        enroll = client.post("/api/v1/auth/mfa/totp/enroll", headers=admin_headers)
        assert enroll.status_code == 200, enroll.text
        enroll_data = enroll.json()
        assert enroll_data["otpauth_uri"].startswith("otpauth://totp/")
        secret = enroll_data["manual_entry_key"]

        db = TestingSessionLocal()
        cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == admin_uid).first()
        assert cfg is not None
        assert secret not in (cfg.pending_encrypted_secret or "")
        assert not cfg.is_enabled
        db.close()

        # 3. Wrong TOTP fails verify-enroll; valid TOTP activates MFA and issues 8 recovery codes
        bad_verify = client.post(
            "/api/v1/auth/mfa/totp/verify-enroll",
            json={"totp_code": "000000"},
            headers=admin_headers,
        )
        assert bad_verify.status_code == 401

        base_ts = 1_700_000_010
        monkeypatch.setattr(mfa_mod.time, "time", lambda: base_ts)
        code1 = mfa_mod.generate_totp_code(secret, now_ts=base_ts)
        ok_verify = client.post(
            "/api/v1/auth/mfa/totp/verify-enroll",
            json={"totp_code": code1},
            headers=admin_headers,
        )
        assert ok_verify.status_code == 200, ok_verify.text
        recovery_codes = ok_verify.json()["recovery_codes"]
        assert len(recovery_codes) == 8

        # 4. Login (password + email OTP) now requires MFA challenge
        step1 = client.post(
            "/api/v1/auth/login/email",
            json={"email": "mfa.admin@example.org", "password": "Km9!AmberRidge#26"},
        )
        assert step1.status_code == 200, step1.text
        assert step1.json()["status"] == "login_otp_required"
        step1_otp = _notifier.emails[-1]["otp"]
        step2 = client.post(
            "/api/v1/auth/login/verify-otp",
            json={
                "flow_token": step1.json()["flow_token"],
                "challenge_id": step1.json()["challenge_id"],
                "otp": step1_otp,
            },
        )
        assert step2.status_code == 200, step2.text
        assert step2.json()["status"] == "mfa_required"
        flow_token = step2.json()["flow_token"]

        # Replaying code1 from the same time step must be blocked
        replay_step = client.post(
            "/api/v1/auth/mfa/totp/challenge",
            json={"flow_token": flow_token, "totp_code": code1},
        )
        assert replay_step.status_code == 401

        # Next 30s window code succeeds and grants admin access + preserves mfa claim on refresh
        ts2 = base_ts + 30
        monkeypatch.setattr(mfa_mod.time, "time", lambda: ts2)
        code2 = mfa_mod.generate_totp_code(secret, now_ts=ts2)
        mfa_ok = client.post(
            "/api/v1/auth/mfa/totp/challenge",
            json={"flow_token": flow_token, "totp_code": code2},
        )
        assert mfa_ok.status_code == 200, mfa_ok.text
        mfa_tokens = mfa_ok.json()
        mfa_headers = {"Authorization": f"Bearer {mfa_tokens['access_token']}"}
        assert client.get("/api/v1/admin/analytics", headers=mfa_headers).status_code == 200

        refreshed = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": mfa_tokens["refresh_token"]},
        )
        assert refreshed.status_code == 200
        ref_headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
        assert client.get("/api/v1/admin/analytics", headers=ref_headers).status_code == 200

        # 5. Reauthentication requires TOTP when MFA is enabled
        reauth_no_mfa = client.post(
            "/api/v1/auth/reauthenticate",
            json={"password": "Km9!AmberRidge#26"},
            headers=ref_headers,
        )
        assert reauth_no_mfa.status_code == 400

        ts3 = base_ts + 60
        monkeypatch.setattr(mfa_mod.time, "time", lambda: ts3)
        code3 = mfa_mod.generate_totp_code(secret, now_ts=ts3)
        reauth_ok = client.post(
            "/api/v1/auth/reauthenticate",
            json={"password": "Km9!AmberRidge#26", "totp_code": code3},
            headers=ref_headers,
        )
        assert reauth_ok.status_code == 200

        # 6. Single-use recovery code works once and is rejected on reuse
        step_rec = client.post(
            "/api/v1/auth/login/email",
            json={"email": "mfa.admin@example.org", "password": "Km9!AmberRidge#26"},
        )
        step_rec2 = client.post(
            "/api/v1/auth/login/verify-otp",
            json={
                "flow_token": step_rec.json()["flow_token"],
                "challenge_id": step_rec.json()["challenge_id"],
                "otp": _notifier.emails[-1]["otp"],
            },
        )
        rec_flow = step_rec2.json()["flow_token"]
        rec_ok = client.post(
            "/api/v1/auth/mfa/totp/challenge",
            json={"flow_token": rec_flow, "recovery_code": recovery_codes[0]},
        )
        assert rec_ok.status_code == 200

        rec_reuse = client.post(
            "/api/v1/auth/mfa/totp/challenge",
            json={"flow_token": rec_flow, "recovery_code": recovery_codes[0]},
        )
        assert rec_reuse.status_code == 401

        # 7. Super admin MFA reset disables MFA and revokes target admin's sessions
        sec_mod.settings.admin_mfa_required = False
        super_login = _login("mfa.super@example.org", "Pq4!SilverPine#26")
        super_headers = {"Authorization": f"Bearer {super_login['access_token']}"}
        reset_res = client.post(
            f"/api/v1/admin/users/{admin_uid}/mfa/reset",
            headers=super_headers,
        )
        assert reset_res.status_code == 200
        assert reset_res.json()["mfa_reset"] is True
        assert client.get("/api/v1/users/me", headers=ref_headers).status_code == 401
    finally:
        sec_mod.settings.admin_mfa_required = prev_mfa_req
