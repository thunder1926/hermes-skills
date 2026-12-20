> v0.1, work in progress. Verification is best-effort. Jobs on
JavaScript-rendered career pages and Keka-hosted pages often come back
`unverified`, and a job marked `live` can still be closed.
# fresher-job-scout

Find full-time fresher / entry-level / new-grad job openings (India-focused) and verify each posting is still open before listing it. Best-effort verification: find-only, never applies, never edits resumes.

## What It Does

- Searches company career pages and public ATS feeds for fresher/entry-level roles using the agent's own web search/fetch tools
- Filters: full-time only, 0–1 years experience, no internships, no senior roles
  - Seniority words (senior, lead, principal, staff) apply to the job TITLE only
  - Patterns like "2+ years" apply to the job DESCRIPTION
- Verifies each posting on the **company's own careers/ATS page** (not the job board)
- Drops closed/expired pages and pages that error out
- Enforces remote ratio: max 2 remote per 10 results (prefers onsite/hybrid)
- Deduplicates against `jobs_seen.csv`; unreachable jobs are retried, never hidden as closed
- Outputs a Markdown table with a `Source` column (Company site / Board only)

## Install

```bash
# 1. Copy the skill folder to your Hermes skills directory
cp -r fresher-job-scout ~/.hermes/skills/fresher-job-scout

# 2. Install Python dependencies
pip install requests beautifulsoup4 lxml

# 3. Create config at ~/.config/fresher-job-scout/config.yaml (or answer prompts at run time)
```

## Quick Start

```bash
# Verify a single URL
python scripts/check_open.py "https://careers.example.com/job/123"

# Verify with company name hint (sets source to 'company' if host matches)
python scripts/check_open.py --company "Example Corp" "https://careers.example.com/job/123"

# Batch verify URLs from a file (one URL per line)
python scripts/check_open.py --batch urls.txt --json
```

Exit codes: 0 = all live, 1 = any closed, 2 = any unverified, 3 = any unreachable.

## Config File

Create `~/.config/fresher-job-scout/config.yaml`:

```yaml
locations:
  - Bangalore
  - Hyderabad
  - Pune
roles:
  - Software Engineer
  - ML Engineer
  - Backend Developer
  - Data Engineer
  - DevOps Engineer
remote_ratio: 2          # max remote jobs per 10 results
seen_file: ~/.local/share/fresher-job-scout/jobs_seen.csv
```

No job boards are configured. All boards (Naukri, Wellfound, Freshersworld, etc.) were dropped due to robots.txt or ToS restrictions. Searches target company career pages and public ATS feeds directly.

`Remote` is not in the default locations. Add it only if you explicitly want remote roles.

## Example Output

| Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On | Source |
|---------|------|----------|-----------|------------|------|----------------|------------|--------|
| Example Corp | Associate Software Engineer | Bengaluru | Onsite | 0-1 years | https://careers.example.com/job/123 | 2026-12-18 / unknown | 2026-12-20 | Company site |
| Example Tech | Data Engineer (Fresher) | Hyderabad | Hybrid | 0 years | https://jobs.example.com/opening/456 | unknown / unknown | 2026-12-20 | Company site |

## Board-only (unverified)

Job boards were all dropped (robots.txt/ToS restrictions), so board-only jobs do not appear. Only company career pages and public ATS feeds are used as sources.

## Verification Script

`scripts/check_open.py` checks if a job URL is live:

```bash
# Single URL
python scripts/check_open.py "https://company.com/careers/job/123"

# Batch from file
python scripts/check_open.py --batch urls.txt --json
```

Returns one of four statuses:
- `live` — page loads (2xx) AND has positive proof: JobPosting JSON-LD with future validThrough, or a visible Apply link in the **job content container** (not header/nav/footer)
- `closed` — page explicitly says closed (closed keywords in main content, HTTP 404/410, or ATS API returns 404)
- `unverified` — page loads (2xx) with no closed keywords but no positive proof (no JSON-LD, no Apply link); goes under its own heading, never in the verified table
- `unreachable` — timeout, 5xx, robots.txt disallowed, or DNS failure (retried next run)

**Source detection**: `company` only if host is a known ATS domain (Greenhouse, Lever, Workable, etc.) or matches the employer (JSON-LD `hiringOrganization.url`, or company name via `--company`). All other sources are `unknown` and go under Unverified.

**robots.txt honored**: `check_open.py` checks `robots.txt` for the exact URL fetched before fetching. If disallowed, the URL returns `unreachable`.

**Honest User-Agent**: identifies the tool as `fresher-job-scout/0.1.0`. Never spoofs a browser.

## Output Tables

| Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On | Source |
|---------|------|----------|-----------|------------|------|----------------|------------|--------|
| Example Corp | Associate Software Engineer | Bengaluru | Onsite | 0-1 years | https://careers.example.com/job/123 | 2026-12-18 / unknown | 2026-12-20 | Company site |
| Example Tech | Data Engineer (Fresher) | Hyderabad | Hybrid | 0 years | https://jobs.example.com/opening/456 | unknown / unknown | 2026-12-20 | Company site |

## Unverified (proof pending)

Jobs that load but have no positive proof of being open appear under this separate heading, never in the verified table above.

## Board-only (unverified)

Job boards were all dropped (robots.txt/ToS restrictions), so board-only jobs do not appear. Only company career pages and public ATS feeds are used as sources.

- **No LinkedIn** — ToS prohibits automated access
- **JS-rendered career pages** — Workday and similar JS-rendered career sites often return HTTP 429 (rate-limited) or render content only via JavaScript. `check_open.py` cannot verify these from static HTML. They return `unreachable` (rate-limited) or `unverified` (no static proof). **Known limitation.**
- **JS-rendered Apply buttons** — not detected in static HTML; a missing Apply button does not mark a job closed
- **Anti-bot** — Cloudflare/CAPTCHAs may block some boards; polite delays help
- **Company career pages vary** — some block automated access or require login
- **Posted/closing dates often missing** — shown as "unknown" when not parseable
- **Seen file grows** — periodically archive old `closed` entries manually

## Files

```
fresher-job-scout/
├── SKILL.md                    # Main skill (teaches the agent)
├── LICENSE                     # MIT license
├── README.md                   # This file
├── scripts/
│   └── check_open.py          # URL verification script
└── references/
    └── job-sources.md         # Board selectors, search patterns, rate limits, robots.txt findings
```

## License

MIT