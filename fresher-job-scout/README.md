# fresher-job-scout

Find full-time fresher / entry-level / new-grad job openings (India-focused) and verify each posting is still open before listing it. Best-effort verification: find-only, never applies, never edits resumes.

## What It Does

- Searches Indian job boards for fresher/entry-level roles using the agent's own web search/fetch tools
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

# Batch verify URLs from a file (one URL per line)
python scripts/check_open.py --batch urls.txt --json
```

Exit codes: 0 = all live, 1 = any closed, 2 = any unreachable.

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
job_boards:
  - https://www.naukri.com
  - https://wellfound.com
  - https://www.freshersworld.com
seen_file: ~/.local/share/fresher-job-scout/jobs_seen.csv
```

`Remote` is not in the default locations. Add it only if you explicitly want remote roles.

## Example Output

| Company | Role | Location | Work Mode | Experience | Link | Posted/Closing | Checked On | Source |
|---------|------|----------|-----------|------------|------|----------------|------------|--------|
| Example Corp | Associate Software Engineer | Bengaluru | Onsite | 0-1 years | https://careers.example.com/job/123 | 2026-12-18 / unknown | 2026-12-20 | Company site |
| Example Tech | Data Engineer (Fresher) | Hyderabad | Hybrid | 0 years | https://jobs.example.com/opening/456 | unknown / unknown | 2026-12-20 | Company site |

## Board-only (unverified)

Some small companies only post on job boards without a careers page. These appear under a separate heading with `Source: Board only` and are **not** verified on a company careers page.

## Verification Script

`scripts/check_open.py` checks if a job URL is live:

```bash
# Single URL
python scripts/check_open.py "https://company.com/careers/job/123"

# Batch from file
python scripts/check_open.py --batch urls.txt --json
```

Returns one of three statuses:
- `live` — page loads (2xx), no closed keywords in main content
- `closed` — page explicitly says closed (closed keywords, HTTP 404/410)
- `unreachable` — timeout, 5xx, or blocked page (retried next run)

## Limitations (best-effort verification)

- **No LinkedIn** — ToS prohibits automated access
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