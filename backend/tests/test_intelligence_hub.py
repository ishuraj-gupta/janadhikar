"""Tests for Section 25 Government Intelligence Hub: SSRF protection, XXE-safe RSS, idempotency & Level-1/2/3 publication policy."""

import os
from pathlib import Path
import sys
import tempfile
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import Base, get_db  # noqa: E402
from app.core.notifications import get_notification_service  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.core.source_sync import is_official_gov_url, run_official_source_sync  # noqa: E402
from app.db.seed import seed_all  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import GovernmentNews, User  # noqa: E402

_tmp_db = os.path.join(tempfile.gettempdir(), f"janadhikar_intel_{uuid.uuid4().hex}.db")
_engine = create_engine(f"sqlite:///{_tmp_db}", connect_args={"check_same_thread": False})
_SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)


class _MemNotifier:
    def __init__(self):
        self.emails: list[dict] = []

    def send_email_otp(self, to_email: str, otp: str, purpose_label: str, expires_minutes: int) -> None:
        self.emails.append({"to": to_email, "otp": otp, "purpose": purpose_label})

    def send_sms_otp(self, *args, **kwargs) -> None:
        pass

    def send_security_alert_email(self, *args, **kwargs) -> None:
        pass

    def send_security_alert_sms(self, *args, **kwargs) -> None:
        pass


_notifier = _MemNotifier()


def _override_db():
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def _setup_intel_db():
    from app.core.config import get_settings

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_notification_service] = lambda: _notifier
    get_settings().captcha_enabled = False
    Base.metadata.create_all(bind=_engine)
    db = _SessionLocal()
    seed_all(db)
    db.close()
    yield
    _engine.dispose()
    if os.path.exists(_tmp_db):
        os.remove(_tmp_db)


_client = TestClient(app)


def _login(email: str, password: str) -> dict:
    start = _client.post("/api/v1/auth/login/email", json={"email": email, "password": password})
    assert start.status_code == 200, start.text
    data = start.json()
    otp = _notifier.emails[-1]["otp"]
    verify = _client.post(
        "/api/v1/auth/login/verify-otp",
        json={"flow_token": data["flow_token"], "challenge_id": data["challenge_id"], "otp": otp},
    )
    assert verify.status_code == 200, verify.text
    return verify.json()


def test_ssrf_and_official_url_validation():
    assert is_official_gov_url("https://pib.gov.in/PressReleasePage.aspx?PRID=1") is True
    assert is_official_gov_url("https://nsap.nic.in/") is True
    assert is_official_gov_url("http://pib.gov.in/") is False
    assert is_official_gov_url("https://127.0.0.1/admin") is False
    assert is_official_gov_url("https://169.254.169.254/latest/meta-data") is False
    assert is_official_gov_url("https://example.com/pib.gov.in") is False


def test_intelligence_rss_xxe_idempotency_and_verification_workflow():
    rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>
<rss version="2.0"><channel><title>PIB</title>
<item>
  <title>Synthetic PM-KISAN Scholarship Welfare Update</title>
  <link>https://pib.gov.in/PressReleasePage.aspx?PRID=999001</link>
  <description>&lt;p&gt;Synthetic test notice for kisan welfare scheme.&lt;/p&gt;</description>
</item>
<item>
  <title>Untrusted External Scheme Blog</title>
  <link>https://untrusted-blog.example.com/scheme</link>
  <description>Should be ignored</description>
</item>
</channel></rss>"""

    def handler(request: httpx.Request) -> httpx.Response:
        if "pib.gov.in" in str(request.url):
            return httpx.Response(200, text=rss_xml)
        return httpx.Response(200)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    db = _SessionLocal()
    try:
        res1 = run_official_source_sync(db, http_client=mock_client)
        assert res1["new_news_pending"] >= 1
        # Idempotency: running a second time must not duplicate the same news item
        res2 = run_official_source_sync(db, http_client=mock_client)
        assert res2["new_news_pending"] == 0

        pending_item = (
            db.query(GovernmentNews)
            .filter(GovernmentNews.source_url == "https://pib.gov.in/PressReleasePage.aspx?PRID=999001")
            .first()
        )
        assert pending_item is not None
        assert pending_item.verification_status == "level_2_pending"
        news_id = str(pending_item.id)

        cit = User(
            email="news.citizen@example.org",
            email_verified=True,
            phone_number=f"+9198{uuid.uuid4().int % 100000000:08d}",
            phone_verified=True,
            full_name="News Citizen",
            password_hash=hash_password("Cx8!PineLake#2026"),
            account_status="active",
            role="citizen",
            is_active=True,
        )
        rev = User(
            email="news.reviewer@example.org",
            email_verified=True,
            phone_number=f"+9197{uuid.uuid4().int % 100000000:08d}",
            phone_verified=True,
            full_name="News Reviewer",
            password_hash=hash_password("Rv8!MaplePeak#2026"),
            account_status="active",
            role="reviewer",
            is_active=True,
        )
        db.add(cit)
        db.add(rev)
        db.commit()
    finally:
        db.close()

    # Pending (Level 2) news MUST NOT be visible on public /api/v1/news
    pub_before = _client.get("/api/v1/news")
    assert pub_before.status_code == 200
    assert all(
        item["source_url"] != "https://pib.gov.in/PressReleasePage.aspx?PRID=999001"
        for item in pub_before.json()["items"]
    )

    # Unauthenticated & citizen access to admin news review queue must fail
    assert _client.get("/api/v1/admin/news").status_code == 401
    cit_tok = _login("news.citizen@example.org", "Cx8!PineLake#2026")["access_token"]
    assert _client.get("/api/v1/admin/news", headers={"Authorization": f"Bearer {cit_tok}"}).status_code == 403

    # Reviewer approves -> promoted to Level 1 Verified and visible publicly
    rev_tok = _login("news.reviewer@example.org", "Rv8!MaplePeak#2026")["access_token"]
    rev_h = {"Authorization": f"Bearer {rev_tok}"}
    q_res = _client.get("/api/v1/admin/news", headers=rev_h)
    assert q_res.status_code == 200
    assert any(x["id"] == news_id for x in q_res.json()["items"])

    ver_res = _client.post(
        f"/api/v1/admin/news/{news_id}/verify?decision=level_1_verified",
        headers=rev_h,
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["verification_status"] == "level_1_verified"

    pub_after = _client.get("/api/v1/news?category=agriculture")
    assert pub_after.status_code == 200
    assert any(
        item["source_url"] == "https://pib.gov.in/PressReleasePage.aspx?PRID=999001"
        for item in pub_after.json()["items"]
    )
