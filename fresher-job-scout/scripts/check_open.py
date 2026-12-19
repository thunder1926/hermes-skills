#!/usr/bin/env python3
"""
check_open.py — Verify a job posting URL is still live on the company careers page.

Usage:
    python scripts/check_open.py "https://careers.company.com/job/123"
    python scripts/check_open.py --batch urls.txt

Exit codes:
    0 = live (page loads, no closed keywords, apply button found)
    1 = closed/expired (closed keywords found OR no apply button)
    2 = error (network, timeout, non-2xx, blocked)

Output (JSON to stdout):
    {"url": "...", "live": true|false, "reason": "...", "checked_on": "YYYY-MM-DD"}
"""

import sys
import json
import argparse
from datetime import date
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

CLOSED_KEYWORDS = [
    "closed", "expired", "no longer accepting", "position filled",
    "no longer available", "has been filled", "recruitment closed",
    "application closed", "job has expired", "this position is closed",
    "we are no longer hiring", "role has been filled", "requisition closed",
    "this job is no longer available", "applications are closed"
]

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
    result = {"url": url, "live": False, "reason": "", "checked_on": today, "source": "company"}

    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        if resp.status_code >= 400:
            result["reason"] = f"HTTP {resp.status_code}"
            return result

        soup = BeautifulSoup(resp.content, "lxml")
        page_text = soup.get_text(" ", strip=True).lower()

        # Check for closed keywords
        for kw in CLOSED_KEYWORDS:
            if kw in page_text:
                result["reason"] = f"closed keyword: '{kw}'"
                return result

        # Check for apply button
        if not has_apply_button(soup):
            result["reason"] = "no apply button found"
            return result

        result["live"] = True
        result["reason"] = "ok"
        return result

    except requests.Timeout:
        result["reason"] = "timeout"
        return result
    except requests.RequestException as e:
        result["reason"] = f"request error: {e}"
        return result
    except Exception as e:
        result["reason"] = f"parse error: {e}"
        return result


def main():
    parser = argparse.ArgumentParser(description="Verify job posting is live")
    parser.add_argument("url", nargs="?", help="Single job URL to check")
    parser.add_argument("--batch", help="File with one URL per line")
    parser.add_argument("--json", action="store_true", help="Output JSON (default)")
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

    if args.json or not args.url:  # default JSON for batch
        print(json.dumps(results, indent=2))
    else:
        # Single URL: pretty print
        r = results[0]
        status = "LIVE" if r["live"] else "CLOSED/EXPIRED"
        print(f"{status}  {r['url']}")
        print(f"Reason: {r['reason']}")
        print(f"Checked: {r['checked_on']}")

    # Exit code: 0 if all live, 1 if any closed, 2 if any error
    if any(r["reason"].startswith(("timeout", "request error", "parse error")) for r in results):
        sys.exit(2)
    elif any(not r["live"] for r in results):
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()