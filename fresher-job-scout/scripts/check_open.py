#!/usr/bin/env python3
"""
check_open.py — Verify a job posting URL is still live on the company careers page.

Usage:
    python scripts/check_open.py "https://careers.company.com/job/123"
    python scripts/check_open.py --batch urls.txt --json

Exit codes:
    0 = all checked URLs are live
    1 = any URL is closed (page explicitly says closed / HTTP 404/410)
    2 = any URL is unreachable (timeout, 5xx, blocked)

Output (JSON to stdout):
    {"url": "...", "status": "live|closed|unreachable", "reason": "...",
     "checked_on": "YYYY-MM-DD", "source": "company|board"}
"""

import sys
import json
import argparse
import re
from datetime import date
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

CLOSED_KEYWORDS = [
    "no longer accepting", "position filled", "applications are closed",
    "application closed", "job has expired", "this position is closed",
    "we are no longer hiring", "role has been filled", "requisition closed",
    "this job is no longer available", "recruitment closed",
    "vacancy closed", "hiring closed"
]

CLOSED_STATUS_CODES = {404, 410}

APPLY_SELECTORS = [
    'button:has-text("apply")', 'a:has-text("apply")',
    'button:has-text("Apply")', 'a:has-text("Apply")',
    'button[id*="apply" i]', 'a[id*="apply" i]',
    'button[class*="apply" i]', 'a[class*="apply" i]',
    'a[href*="apply" i]', 'form[action*="apply" i]',
    '[data-qa="apply-button"]', '#apply-button', '.apply-button',
    'button:has-text("submit application")', 'a:has-text("submit application")',
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Connection": "keep-alive",
}

TIMEOUT = 15


def extract_main_content(soup: BeautifulSoup) -> str:
    """Extract text from the main content area of the page, avoiding
    headers, footers, and navigation menus that cause false keyword hits."""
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
            # Skip if this looks like a footer/nav
            if not any(kw in text.lower()[:100] for kw in ["cookie", "privacy policy", "terms of service", "newsletter"]):
                best_text = text
                best_len = len(text)

    if best_text:
        return best_text

    # Last resort: whole page text
    return soup.get_text(" ", strip=True)


def has_apply_button(soup: BeautifulSoup) -> bool:
    """Heuristic: look for common apply button/link patterns."""
    text = soup.get_text(" ", strip=True).lower()
    if any(kw in text for kw in ["apply now", "apply here", "submit application", "click to apply", "apply online"]):
        return True
    for sel in APPLY_SELECTORS:
        try:
            if soup.select_one(sel):
                return True
        except Exception:
            pass
    # fallback: any button/link with "apply" in text
    for tag in soup.find_all(["button", "a"]):
        if "apply" in tag.get_text(strip=True).lower():
            return True
    return False


def check_url(url: str) -> dict:
    today = date.today().isoformat()
    result = {
        "url": url,
        "status": "unreachable",
        "reason": "",
        "checked_on": today,
        "source": "company",
    }

    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)

        # Explicitly closed status codes
        if resp.status_code in CLOSED_STATUS_CODES:
            result["status"] = "closed"
            result["reason"] = f"HTTP {resp.status_code}"
            return result

        # Server errors / client errors (other than 404/410)
        if resp.status_code >= 500:
            result["status"] = "unreachable"
            result["reason"] = f"HTTP {resp.status_code}"
            return result

        if resp.status_code >= 400:
            result["status"] = "closed"
            result["reason"] = f"HTTP {resp.status_code}"
            return result

        soup = BeautifulSoup(resp.content, "lxml")
        main_text = extract_main_content(soup).lower()

        # Check for closed keywords only in main content area
        for kw in CLOSED_KEYWORDS:
            if kw in main_text:
                result["status"] = "closed"
                result["reason"] = f"closed keyword in main content: '{kw}'"
                return result

        # Page loads fine, no closed indicators → live
        # (missing apply button is not treated as closed — it may be JS-rendered)
        result["status"] = "live"
        result["reason"] = "ok"
        return result

    except requests.Timeout:
        result["status"] = "unreachable"
        result["reason"] = "timeout"
        return result
    except requests.RequestException as e:
        result["status"] = "unreachable"
        result["reason"] = f"request error: {e}"
        return result
    except Exception as e:
        result["status"] = "unreachable"
        result["reason"] = f"parse error: {e}"
        return result


def main():
    parser = argparse.ArgumentParser(description="Verify job posting is live")
    parser.add_argument("url", nargs="?", help="Single job URL to check")
    parser.add_argument("--batch", help="File with one URL per line")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    urls = []
    if args.url:
        urls.append(args.url)
    if args.batch:
        with open(args.batch, "r", encoding="utf-8") as f:
            urls.extend([line.strip() for line in f if line.strip()])

    if not urls:
        parser.error("Provide a URL or --batch file")

    results = [check_url(u) for u in urls]

    if args.json or not args.url:
        print(json.dumps(results, indent=2))
    else:
        r = results[0]
        print(f"{r['status'].upper()}  {r['url']}")
        print(f"Reason: {r['reason']}")
        print(f"Checked: {r['checked_on']}")

    # Exit codes
    has_unreachable = any(r["status"] == "unreachable" for r in results)
    has_closed = any(r["status"] == "closed" for r in results)

    if has_unreachable:
        sys.exit(2)
    elif has_closed:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()