"""Official Government Source Sync & Link Integrity Checker (queues for human review, never auto-publishes)."""

import logging
import re
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

import httpx
from sqlalchemy.orm import Session

from app.models.models import Scheme, SchemeSyncCandidate, SchemeVersion

logger = logging.getLogger("janadhikar.source_sync")

OFFICIAL_RSS_FEEDS = [
    ("PIB India", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Reg=3"),
]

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


def is_official_gov_url(url: str) -> bool:
    parsed = urlparse((url or "").strip())
    if parsed.scheme != "https" or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":")[0]
    return any(host.endswith(suffix) for suffix in _ALLOWED_OFFICIAL_SUFFIXES)


def _safe_parse_rss(xml_text: str) -> list[dict[str, str]]:
    """Parse RSS XML safely after stripping any DOCTYPE/ENTITY declarations to prevent XXE."""
    cleaned = re.sub(r"<!DOCTYPE[^>]*>|<!ENTITY[^>]*>", "", xml_text, flags=re.IGNORECASE)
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
    broken_alerts = 0
    own_client = http_client is None
    client = http_client or httpx.Client(timeout=6.0, follow_redirects=True)

    try:
        # 1. Monitor official RSS feeds for newly announced schemes/notices
        for source_name, feed_url in OFFICIAL_RSS_FEEDS:
            try:
                resp = client.get(feed_url)
                if resp.status_code != 200:
                    continue
                for entry in _safe_parse_rss(resp.text):
                    haystack = f"{entry['title']} {entry['summary']}".lower()
                    if not any(kw in haystack for kw in SCHEME_KEYWORDS):
                        continue
                    if not is_official_gov_url(entry["link"]):
                        continue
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

    return {"new_notices": new_notices, "broken_url_alerts": broken_alerts}
