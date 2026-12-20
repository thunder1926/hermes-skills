#!/usr/bin/env python3
"""
check_open.py — Verify a job posting URL is still live on the company careers page.

Usage:
    python scripts/check_open.py "https://careers.company.com/job/123"
    python scripts/check_open.py --batch urls.txt --json
    python scripts/check_open.py --company "Example Corp" "https://careers.example.com/job/123"

Exit codes:
    0 = all checked URLs are live
    1 = any URL is closed (page explicitly says closed / HTTP 404/410)
    2 = any URL is unverified (page loads but no proof)
    3 = any URL is unreachable (timeout, 5xx, blocked)

Output (JSON to stdout):
    {"url": "...", "status": "live|closed|unverified|unreachable", "reason": "...",
     "checked_on": "YYYY-MM-DD", "source": "company|board|unknown"}
"""

import sys
import json
import argparse
import re
from datetime import date, timedelta
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

# Honest User-Agent identifying the tool — never spoofing a browser.
HEADERS = {
    "User-Agent": "fresher-job-scout/0.1.0 (+https://github.com/thunder1926/hermes-skills)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

TIMEOUT = 15

CLOSED_KEYWORDS = [
    "no longer accepting", "position filled", "applications are closed",
    "application closed", "job has expired", "this position is closed",
    "we are no longer hiring", "role has been filled", "requisition closed",
    "this job is no longer available", "recruitment closed",
    "vacancy closed", "hiring closed",
    "job not found", "position not found", "this job does not exist",
    "role not found", "job has been removed", "position has been removed",
    "this role is no longer available",
]

CLOSED_STATUS_CODES = {404, 410}

# Known ATS domains — treated as company sources.
ATS_DOMAINS = [
    "greenhouse.io", "boards.greenhouse.io",
    "lever.co", "jobs.lever.co",
    "workable.com", "apply.workable.com",
    "bamboohr.com",
    "recruitee.com",
    "keka.com",
]

# Known job boards / aggregators — treated as board sources.
BOARD_DOMAINS = [
    "naukri.com", "instahyre.com", "cutshort.io",
    "wellfound.com", "freshersworld.com",
]


def robots_allows(url: str) -> bool:
    """Check robots.txt for the host of url. Returns True if fetching is
    allowed for our User-Agent, False if explicitly disallowed.
    Handles Allow/Disallow precedence: more specific rules win."""
    try:
        parsed = urlparse(url)
        host = parsed.netloc
        scheme = parsed.scheme or "https"
        robots_url = f"{scheme}://{host}/robots.txt"
        resp = requests.get(robots_url, headers=HEADERS, timeout=10)
        if resp.status_code >= 400:
            # No robots.txt or error — default allow
            return True
        text = resp.text
        lines = text.splitlines()
        in_our_section = False
        in_star_section = False
        allow_paths = []
        disallow_paths = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.lower().startswith("user-agent:"):
                ua = line.split(":", 1)[1].strip()
                in_our_section = ua in ("*", "fresher-job-scout/0.1.0")
                in_star_section = ua == "*"
                continue
            if line.lower().startswith("allow:"):
                path = line.split(":", 1)[1].strip()
                if in_our_section or (in_star_section and not in_our_section):
                    allow_paths.append(path)
            if line.lower().startswith("disallow:"):
                path = line.split(":", 1)[1].strip()
                if in_our_section or (in_star_section and not in_our_section):
                    disallow_paths.append(path)
        path = parsed.path or "/"
        # Most specific matching rule wins (longest path match)
        best_allow = ""
        best_disallow = ""
        for a in allow_paths:
            if a and path.startswith(a) and len(a) > len(best_allow):
                best_allow = a
        for d in disallow_paths:
            if d and path.startswith(d) and len(d) > len(best_disallow):
                best_disallow = d
        # If a more specific Allow exists, it overrides Disallow
        if best_allow and len(best_allow) >= len(best_disallow):
            return True
        if best_disallow:
            return False
        return True
    except Exception:
        return True


def source_label(url: str, company_hint: str = None, soup: BeautifulSoup = None) -> str:
    """
    Decide source label:
    - 'company' if host is a known ATS domain, OR matches JSON-LD
      hiringOrganization (url or name), OR matches company_hint.
    - 'board' if host is a known job board.
    - 'unknown' otherwise (goes under Unverified).
    """
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    # Known ATS domains are company sources
    for ats in ATS_DOMAINS:
        if host == ats or host.endswith("." + ats):
            return "company"

    # Known boards are board sources
    for board in BOARD_DOMAINS:
        if host == board or host.endswith("." + board):
            return "board"

    # Company name hint match
    if company_hint:
        hint = company_hint.lower().replace(" ", "").replace("-", "").replace("_", "")
        if hint and hint in host.replace(".", "").replace("-", ""):
            return "company"

    # Check JSON-LD hiringOrganization
    if soup:
        try:
            import json as _json
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    data = _json.loads(script.string or script.get_text())
                except Exception:
                    continue

                def walk(obj):
                    if isinstance(obj, dict):
                        if obj.get("@type") == "JobPosting":
                            org = obj.get("hiringOrganization")
                            if isinstance(org, dict):
                                org_url = org.get("url", "")
                                if org_url:
                                    org_host = urlparse(org_url).netloc.lower()
                                    if org_host.startswith("www."):
                                        org_host = org_host[4:]
                                    if org_host == host:
                                        return "company"
                                org_name = org.get("name", "")
                                if org_name and org_name.lower().replace(" ", "") in host.replace(".", ""):
                                    return "company"
                        for v in obj.values():
                            r = walk(v)
                            if r:
                                return r
                    elif isinstance(obj, list):
                        for v in obj:
                            r = walk(v)
                            if r:
                                return r
                    return None

                r = walk(data)
                if r:
                    return r
        except Exception:
            pass

    return "unknown"


def extract_main_content(soup: BeautifulSoup) -> str:
    """Extract text from the main content area of the page, avoiding
    headers, footers, and navigation menus."""
    # Priority 1: <main> tag
    main = soup.find("main")
    if main:
        return main.get_text(" ", strip=True)

    # Priority 2: <article> tag
    article = soup.find("article")
    if article:
        return article.get_text(" ", strip=True)

    # Priority 3: common content containers
    for selector in [
        '[class*="job-description" i]', '[class*="job-content" i]',
        '[class*="job-details" i]', '[class*="job-posting" i]',
        '[class*="position-description" i]', '[class*="role-details" i]',
        '[id*="job-description" i]', '[id*="job-content" i]',
        '[class*="description" i][class*="job" i]'
    ]:
        try:
            el = soup.select_one(selector)
            if el:
                return el.get_text(" ", strip=True)
        except Exception:
            pass

    # Priority 4: largest text block heuristic (fallback)
    best_text = ""
    best_len = 0
    for tag in soup.find_all(["div", "section", "article"]):
        text = tag.get_text(" ", strip=True)
        if len(text) > best_len and len(text) > 200:
            if not any(kw in text.lower()[:100] for kw in ["cookie", "privacy policy", "terms of service", "newsletter"]):
                best_text = text
                best_len = len(text)

    if best_text:
        return best_text

    return soup.get_text(" ", strip=True)


def extract_job_content_container(soup: BeautifulSoup) -> BeautifulSoup:
    """Return the job-content container only (not header/nav/footer)."""
    for selector in [
        '[class*="job-description" i]', '[class*="job-content" i]',
        '[class*="job-details" i]', '[class*="job-posting" i]',
        '[class*="position-description" i]', '[class*="role-details" i]',
        '[id*="job-description" i]', '[id*="job-content" i]',
        'main', 'article'
    ]:
        try:
            el = soup.select_one(selector)
            if el:
                return el
        except Exception:
            pass
    return soup


def has_jobposting_jsonld_future(soup: BeautifulSoup) -> bool:
    """Check for JobPosting JSON-LD with validThrough in the future."""
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            import json as _json
            data = _json.loads(script.string or script.get_text())
        except Exception:
            continue

        def walk(obj):
            if isinstance(obj, dict):
                if obj.get("@type") == "JobPosting":
                    vt = obj.get("validThrough")
                    if vt:
                        try:
                            vt_date = date.fromisoformat(vt[:10])
                            if vt_date >= date.today():
                                return True
                        except Exception:
                            pass
                for v in obj.values():
                    if walk(v):
                        return True
            elif isinstance(obj, list):
                for v in obj:
                    if walk(v):
                        return True
            return False

        if walk(data):
            return True
    return False


def ats_api_check(url: str) -> tuple:
    """For Greenhouse/Lever/Workable URLs, check the public job API.
    Returns (status, reason) where status is 'live' or 'closed', or (None, None)."""
    host = urlparse(url).netloc.lower()
    path = urlparse(url).path

    # Greenhouse: https://boards.greenhouse.io/{company}/jobs/{id}
    # API: https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{id}
    if "greenhouse.io" in host:
        parts = path.strip("/").split("/")
        # Path: /{company}/jobs/{id}  -> parts[0]=company, parts[2]=job_id
        if len(parts) >= 3 and parts[1] == "jobs":
            company = parts[0]
            job_id = parts[2]
            api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{job_id}"
            try:
                resp = requests.get(api_url, headers=HEADERS, timeout=10)
                if resp.status_code == 404:
                    return "closed", f"Greenhouse API: job {job_id} not found (404)"
                if resp.status_code >= 400:
                    return "unverified", f"Greenhouse API: HTTP {resp.status_code}"
                data = resp.json()
                if data.get("id"):
                    return "live", f"Greenhouse API: job {job_id} exists (open)"
                return "closed", f"Greenhouse API: job {job_id} not open"
            except Exception as e:
                return "unreachable", f"Greenhouse API error: {e}"

    # Lever: https://jobs.lever.co/{company}/{hash}
    # API: https://api.lever.co/v0/postings/{company}?mode=json
    if "lever.co" in host:
        parts = path.strip("/").split("/")
        if len(parts) >= 2:
            company = parts[1]
            api_url = f"https://api.lever.co/v0/postings/{company}?mode=json"
            try:
                resp = requests.get(api_url, headers=HEADERS, timeout=10)
                if resp.status_code >= 400:
                    return "unverified", f"Lever API: HTTP {resp.status_code}"
                data = resp.json()
                if isinstance(data, list):
                    for posting in data:
                        if posting.get("id") in path or posting.get("hostname") in host:
                            if posting.get("state") == "published":
                                return "live", f"Lever API: posting {posting.get('id')} is published"
                    return "closed", f"Lever API: posting not found in company listings"
                return "unverified", "Lever API: unexpected response format"
            except Exception as e:
                return "unreachable", f"Lever API error: {e}"

    # Workable: no simple public job API without auth
    return None, None


def has_apply_link_in_job_content(soup: BeautifulSoup) -> bool:
    """Check for a visible Apply link INSIDE the job-content container only,
    not in header/nav/footer."""
    job_content = extract_job_content_container(soup)
    text = job_content.get_text(" ", strip=True).lower()
    if any(kw in text for kw in ["apply now", "apply here", "submit application", "click to apply", "apply online"]):
        return True
    apply_selectors = [
        'button:has-text("apply")', 'a:has-text("apply")',
        'button:has-text("Apply")', 'a:has-text("Apply")',
        'button[id*="apply" i]', 'a[id*="apply" i]',
        'button[class*="apply" i]', 'a[class*="apply" i]',
        'a[href*="apply" i]', 'form[action*="apply" i]',
        '[data-qa="apply-button"]', '#apply-button', '.apply-button',
        'button:has-text("submit application")', 'a:has-text("submit application")',
    ]
    for sel in apply_selectors:
        try:
            if job_content.select_one(sel):
                return True
        except Exception:
            pass
    for tag in job_content.find_all(["button", "a"]):
        if "apply" in tag.get_text(strip=True).lower():
            return True
    return False


def check_url(url: str, company_hint: str = None) -> dict:
    today = date.today().isoformat()
    result = {
        "url": url,
        "status": "unreachable",
        "reason": "",
        "checked_on": today,
        "source": "unknown",
    }

    # Honor robots.txt
    if not robots_allows(url):
        result["status"] = "unreachable"
        result["reason"] = "robots.txt disallows fetching this URL"
        result["source"] = source_label(url, company_hint)
        return result

    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)

        # Explicitly closed status codes
        if resp.status_code in CLOSED_STATUS_CODES:
            result["status"] = "closed"
            result["reason"] = f"HTTP {resp.status_code}"
            result["source"] = source_label(url, company_hint)
            return result

        # Server errors
        if resp.status_code >= 500:
            result["status"] = "unreachable"
            result["reason"] = f"HTTP {resp.status_code}"
            result["source"] = source_label(url, company_hint)
            return result

        # Client errors other than 404/410 (e.g. 403, 429)
        if resp.status_code == 429:
            result["status"] = "unreachable"
            result["reason"] = f"HTTP {resp.status_code} (rate limited)"
            result["source"] = source_label(url, company_hint)
            return result
        if resp.status_code >= 400:
            result["status"] = "closed"
            result["reason"] = f"HTTP {resp.status_code}"
            result["source"] = source_label(url, company_hint)
            return result

        soup = BeautifulSoup(resp.content, "lxml")
        main_text = extract_main_content(soup).lower()

        # Check for closed keywords only in main content area
        for kw in CLOSED_KEYWORDS:
            if kw in main_text:
                result["status"] = "closed"
                result["reason"] = f"closed keyword in main content: '{kw}'"
                result["source"] = source_label(url, company_hint, soup)
                return result

        # ATS API check for Greenhouse/Lever/Workable
        ats_status, ats_reason = ats_api_check(url)
        if ats_status:
            result["status"] = ats_status
            result["reason"] = ats_reason
            result["source"] = source_label(url, company_hint, soup)
            return result

        # Positive proof for "live"
        if has_jobposting_jsonld_future(soup):
            result["status"] = "live"
            result["reason"] = "JobPosting JSON-LD with future validThrough"
            result["source"] = source_label(url, company_hint, soup)
            return result

        if has_apply_link_in_job_content(soup):
            result["status"] = "live"
            result["reason"] = "visible Apply link in job content"
            result["source"] = source_label(url, company_hint, soup)
            return result

        # Page loads, no closed keywords, but no positive proof
        result["status"] = "unverified"
        result["reason"] = "page loads but no live proof (no JSON-LD, no Apply link in job content)"
        result["source"] = source_label(url, company_hint, soup)
        return result

    except requests.Timeout:
        result["status"] = "unreachable"
        result["reason"] = "timeout"
        result["source"] = source_label(url, company_hint)
        return result
    except requests.RequestException as e:
        result["status"] = "unreachable"
        result["reason"] = f"request error: {e}"
        result["source"] = source_label(url, company_hint)
        return result
    except Exception as e:
        result["status"] = "unreachable"
        result["reason"] = f"parse error: {e}"
        result["source"] = source_label(url, company_hint)
        return result


def main():
    parser = argparse.ArgumentParser(description="Verify job posting is live")
    parser.add_argument("url", nargs="*", help="One or more job URLs to check")
    parser.add_argument("--company", help="Company name hint for source labeling")
    parser.add_argument("--batch", help="File with one URL per line")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    urls = []
    if args.url:
        urls.extend(args.url)
    if args.batch:
        with open(args.batch, "r", encoding="utf-8") as f:
            urls.extend([line.strip() for line in f if line.strip()])

    if not urls:
        parser.error("Provide a URL or --batch file")

    results = [check_url(u, args.company) for u in urls]

    if args.json or not args.url:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['status'].upper()}  {r['url']}")
            print(f"Reason: {r['reason']}")
            print(f"Source: {r['source']}")
            print(f"Checked: {r['checked_on']}")
            print()

    # Exit codes: separate for unverified vs unreachable
    has_unreachable = any(r["status"] == "unreachable" for r in results)
    has_unverified = any(r["status"] == "unverified" for r in results)
    has_closed = any(r["status"] == "closed" for r in results)

    if has_unreachable:
        sys.exit(3)
    elif has_unverified:
        sys.exit(2)
    elif has_closed:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()