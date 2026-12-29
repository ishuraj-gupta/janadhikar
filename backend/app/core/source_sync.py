"""Official Government Source Sync & Link Integrity Checker (queues for human review, never auto-publishes)."""

import hashlib
import ipaddress
import logging
import re
import socket
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

import httpx
from sqlalchemy.orm import Session

from app.models.models import GovernmentNews, Scheme, SchemeSyncCandidate, SchemeVersion

logger = logging.getLogger("janadhikar.source_sync")

OFFICIAL_RSS_FEEDS = [
    ("PIB India", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Reg=3"),
]

_CATEGORY_KEYWORDS = {
    "agriculture": ("kisan", "farmer", "agriculture", "crop", "fasal", "mandi"),
    "education": ("scholarship", "student", "education", "nsp", "school", "university"),
    "healthcare": ("health", "ayushman", "pm-jay", "hospital", "medical", "maternity"),
    "employment": ("rozgar", "mgnrega", "employment", "worker", "shram", "skill", "vishwakarma"),
    "pension": ("pension", "nsap", "old age", "widow", "divyang"),
}

_MAX_FEED_BYTES = 2 * 1024 * 1024

SCHEME_KEYWORDS = (
    "yojana",
    "scheme",
    "pension",
    "scholarship",
    "kisan",
    "awas",
    "bima",
    "rozgar",
    "mission",
    "portal",
    "cabinet approves",
    "welfare",
)

_ALLOWED_OFFICIAL_SUFFIXES = (".gov.in", ".nic.in", ".ac.in", ".org.in")


def is_official_gov_url(url: str, *, check_dns: bool = False) -> bool:
    parsed = urlparse((url or "").strip())
    if parsed.scheme != "https" or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":")[0]
    if not any(host.endswith(suffix) for suffix in _ALLOWED_OFFICIAL_SUFFIXES):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        pass
    if check_dns:
        try:
            for info in socket.getaddrinfo(host, None):
                ip = ipaddress.ip_address(info[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                    return False
        except OSError:
            return False
    return True


def _classify_news_category(text: str) -> str:
    lowered = text.lower()
    for cat, kws in _CATEGORY_KEYWORDS.items():
        if any(kw in lowered for kw in kws):
            return cat
    return "welfare"


def _news_content_hash(source_url: str, headline: str) -> str:
    return hashlib.sha256(f"{source_url.strip()}|{headline.strip()}".encode("utf-8")).hexdigest()


def _safe_parse_rss(xml_text: str) -> list[dict[str, str]]:
    """Parse RSS XML safely after stripping any DOCTYPE/ENTITY declarations to prevent XXE."""
    cleaned = re.sub(
        r"<!DOCTYPE[^>\[]*(?:\[[^\]]*\])?\s*>|<!ENTITY[^>]*>",
        "",
        xml_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    root = ET.fromstring(cleaned)
    items: list[dict[str, str]] = []
    for item in root.findall(".//item")[:40]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        if title and link:
            items.append({"title": title[:300], "link": link[:500], "summary": re.sub(r"<[^>]+>", "", desc)[:600]})
    return items


def run_official_source_sync(db: Session, *, http_client: httpx.Client | None = None) -> dict[str, int]:
    """Check official gov RSS feeds and existing scheme URLs, queuing findings as pending review."""
    new_notices = 0
    new_news_pending = 0
    broken_alerts = 0
    own_client = http_client is None
    client = http_client or httpx.Client(timeout=6.0, follow_redirects=False)

    try:
        # 1. Monitor official RSS feeds for newly announced schemes/notices
        for source_name, feed_url in OFFICIAL_RSS_FEEDS:
            if not is_official_gov_url(feed_url, check_dns=own_client):
                continue
            try:
                resp = client.get(feed_url)
                if resp.status_code != 200 or len(resp.content) > _MAX_FEED_BYTES:
                    continue
                for entry in _safe_parse_rss(resp.text):
                    haystack = f"{entry['title']} {entry['summary']}".lower()
                    if not any(kw in haystack for kw in SCHEME_KEYWORDS):
                        continue
                    if not is_official_gov_url(entry["link"]):
                        continue
                    c_hash = _news_content_hash(entry["link"], entry["title"])
                    if not db.query(GovernmentNews).filter(GovernmentNews.content_hash == c_hash).first():
                        db.add(
                            GovernmentNews(
                                headline=entry["title"],
                                summary=entry["summary"],
                                details=entry["summary"],
                                category=_classify_news_category(haystack),
                                jurisdiction_scope="national",
                                department=source_name,
                                source_name=source_name,
                                source_url=entry["link"],
                                content_hash=c_hash,
                                verification_status="level_2_pending",
                            )
                        )
                        new_news_pending += 1

                    exists = (
                        db.query(SchemeSyncCandidate)
                        .filter(
                            SchemeSyncCandidate.source_url == entry["link"],
                            SchemeSyncCandidate.candidate_type == "new_scheme_notice",
                        )
                        .first()
                    )
                    if exists:
                        continue
                    db.add(
                        SchemeSyncCandidate(
                            candidate_type="new_scheme_notice",
                            source_name=source_name,
                            title=entry["title"],
                            summary=entry["summary"],
                            source_url=entry["link"],
                            status="pending",
                        )
                    )
                    new_notices += 1
            except Exception as exc:
                logger.warning("Official RSS check skipped for %s: %s", source_name, exc)

        # 2. Check currently published schemes for dead/removed official URLs (404/410)
        published = (
            db.query(Scheme, SchemeVersion)
            .join(SchemeVersion, SchemeVersion.scheme_id == Scheme.id)
            .filter(SchemeVersion.status == "published")
            .all()
        )
        for scheme, version in published:
            try:
                r = client.head(scheme.official_application_url)
                if r.status_code in (405, 403):
                    r = client.get(scheme.official_application_url)
                if r.status_code in (404, 410):
                    exists = (
                        db.query(SchemeSyncCandidate)
                        .filter(
                            SchemeSyncCandidate.scheme_id == scheme.id,
                            SchemeSyncCandidate.candidate_type == "broken_url_alert",
                            SchemeSyncCandidate.status == "pending",
                        )
                        .first()
                    )
                    if not exists:
                        db.add(
                            SchemeSyncCandidate(
                                candidate_type="broken_url_alert",
                                source_name="Official Portal Check",
                                title=f"Possible discontinued/moved portal ({r.status_code}): {version.title_en}",
                                summary=f"Official URL returned HTTP {r.status_code}. Verify before archiving.",
                                source_url=scheme.official_application_url,
                                scheme_id=scheme.id,
                                status="pending",
                            )
                        )
                        broken_alerts += 1
            except Exception:
                # Transient timeouts should not falsely flag schemes as discontinued
                continue

        db.commit()
    finally:
        if own_client:
            client.close()

    return {"new_notices": new_notices, "new_news_pending": new_news_pending, "broken_url_alerts": broken_alerts}
