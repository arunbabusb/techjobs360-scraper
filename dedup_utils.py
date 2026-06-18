"""Shared deduplication helpers for the scraper and the live-cleanup job.

Stdlib-only and side-effect free on import, so it can be pulled into any module
(including cleanup_junk_jobs.py) without triggering job_scraper's module-level
WordPress probing.

Layers provided, in order of precision:
  1. canonical_url()        — same job under a different tracking link.
  2. content_fingerprint()  — identical posting body, differently-formatted
                              title/company across sources.
  3. is_probable_duplicate()— conservative fuzzy title match within one company,
                              guarded so distinct seniorities never merge.
"""

import re
import hashlib
import urllib.parse
from difflib import SequenceMatcher
from typing import Set

# Query params that are pure tracking / attribution noise — safe to drop so the
# same job under different marketing links collapses to one key. Anything that
# could identify the *specific* job (Greenhouse gh_jid, Lever/Ashby ids, which
# live in the path or in non-listed params) is deliberately NOT here, to avoid
# ever merging two genuinely different jobs.
_TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "utm_id", "gh_src", "fbclid", "gclid", "msclkid", "mc_cid", "mc_eid",
    "ref", "referrer", "trk", "trackingid", "_hsenc", "_hsmi", "igshid",
    "source", "src", "campaign",
}

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def norm_text(s: str) -> str:
    """Lowercase, collapse every run of non-alphanumerics to a single space."""
    return _NON_ALNUM.sub(" ", (s or "").lower()).strip()


def norm_compact(s: str) -> str:
    """Lowercase, alphanumerics only (matches the legacy title/company keys)."""
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def canonical_url(url: str) -> str:
    """Normalize an apply URL for dedup.

    Lowercases the host (dropping a leading ``www.``), removes tracking params,
    the fragment, and any trailing slash. Returns "" for falsy input.
    """
    if not url:
        return ""
    url = url.strip()
    try:
        u = urllib.parse.urlsplit(url)
        host = (u.hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        path = u.path.rstrip("/")
        kept = [
            (k, v)
            for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=False)
            if k.lower() not in _TRACKING_PARAMS
        ]
        kept.sort()
        query = urllib.parse.urlencode(kept)
        canon = host + path
        if query:
            canon += "?" + query
        return canon
    except Exception:
        return url.lower()


def looks_job_specific(canon: str) -> bool:
    """True when a canonical URL appears to identify one job (has a numeric id
    or a query string), rather than a generic careers landing page. Used by the
    *deletion* path so distinct jobs sharing a generic /careers URL are never
    merged."""
    if not canon:
        return False
    return ("?" in canon) or any(ch.isdigit() for ch in canon)


def content_fingerprint(company: str, description: str) -> str:
    """SHA1 of company + the first 600 chars of the normalized description.

    Returns "" when the description is too short to be a reliable signal, so
    thin/boilerplate listings are never collapsed on body alone.
    """
    body = norm_text(description)
    if len(body) < 80:
        return ""
    basis = norm_compact(company) + "::" + body[:600]
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()


# Seniority / level markers. Two titles that disagree on these are different
# roles (e.g. "Senior X" vs "Junior X"), even when the strings look alike.
_SENIORITY_TOKENS = {
    "intern", "internship", "trainee", "graduate", "apprentice", "fresher",
    "junior", "jr", "entry",
    "mid",
    "senior", "sr", "lead", "principal", "staff", "head", "director", "vp",
    "chief",
}


def seniority_tokens(title: str) -> Set[str]:
    return {w for w in norm_text(title).split() if w in _SENIORITY_TOKENS}


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, norm_text(a), norm_text(b)).ratio()


def is_probable_duplicate(title_a: str, title_b: str, threshold: float = 0.90) -> bool:
    """Conservative fuzzy title match for two listings at the *same* company.

    Requires high string similarity AND identical seniority markers, so titles
    that differ only by punctuation/whitespace/diacritics merge, while genuinely
    distinct roles (different level, or different discipline) never do.
    """
    if not title_a or not title_b:
        return False
    if seniority_tokens(title_a) != seniority_tokens(title_b):
        return False
    return title_similarity(title_a, title_b) >= threshold
