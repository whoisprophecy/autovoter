# Top.gg Cloud AutoVoter

A serverless, multi-bot voting automation pipeline for Top.gg built with Python, Patchright, and GitHub Actions. Designed to execute reliably in the cloud on a self-adjusting 12-hour schedule without requiring a continuously running local machine.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated-2088FF)
![Patchright](https://img.shields.io/badge/Browser-Patchright_Chromium-45B8D8)

---

## Overview

Top.gg enforces a 12-hour voting cooldown and protects its endpoints with Cloudflare Turnstile verification. This repository automates the voting workflow on GitHub Actions Ubuntu runners by combining a stealth Chromium runtime (`patchright`), a virtual display server (`xvfb`), session cookie injection, and a self-modifying cron schedule.

## Key Capabilities

* **Serverless Execution:** Runs entirely on GitHub Actions (`ubuntu-latest`) with zero local hardware dependency.
* **Multi-Bot Batch Processing:** Iterates through a configurable list of Discord bot IDs within a single browser context, reusing the established Cloudflare clearance across targets.
* **Headed Virtual Display:** Executes Chromium with `headless=False` inside `xvfb-run` to avoid headless browser fingerprinting and handle Cloudflare Turnstile challenges.
* **Self-Rescheduling Cron:** Automatically calculates the next execution time (`+12 hours 10 minutes` UTC) at the end of each run and commits the updated schedule back to the workflow file, eliminating timing drift and preventing GitHub's 60-day inactivity pause.
* **Fault Isolation and Diagnostics:** Detects active 12-hour cooldowns to exit cleanly, isolates failures per bot, and uploads full-page debug screenshots (`debug_*.png`) as workflow artifacts whenever an error occurs.

---

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── autovote.yml   # GitHub Actions runner and auto-rescheduling workflow
├── autovote.py            # Multi-bot Patchright automation script
├── requirements.txt       # Python dependencies (patchright)
└── README.md
```

---

## Setup Guide

### 1. Export Session Cookies
1. Install the **Cookie-Editor** extension in your browser (Chrome, Edge, or Firefox).
2. Navigate to `https://top.gg` and verify that you are logged into your Discord account.
3. Open **Cookie-Editor**, select **Export**, and choose **Export as JSON**.

### 2. Configure Repository Secrets
1. Ensure this GitHub repository is set to **Private**. Session cookies grant full access to your authenticated Top.gg session and must never be exposed publicly.
2. Navigate to **Settings > Secrets and variables > Actions**.
3. Select **New repository secret**, set the name to `TOPGG_COOKIES`, paste the exported JSON array as the value, and save.

### 3. Configure Target Bots
Open `autovote.py` and list the numeric Top.gg bot IDs inside `BOT_IDS`:

```python
BOT_IDS = [
    "432610292342587392",  # Mudae
    "408785106942164992",  # OwO
]
```

### 4. Initialize the Schedule
1. Open the **Actions** tab and select **Top.gg AutoVoter** from the workflow list.
2. Click **Run workflow** to trigger the initial execution.
3. Upon completion, the workflow commits an updated cron expression scheduled for 12 hours and 10 minutes from the current UTC timestamp, maintaining the cycle automatically.

---

## Troubleshooting

* **Session Expiration:** Authentication cookies expire periodically. If runs begin redirecting to the login screen, re-export fresh cookies from Top.gg using Cookie-Editor and update the `TOPGG_COOKIES` secret.
* **Failure Diagnostics:** When a vote fails or times out, open the corresponding job in the **Actions** tab and download the `debug-screenshot` artifact from the summary page to inspect the exact browser state.
* **Workflow Permissions:** The self-rescheduling step requires write access to the repository. Confirm that `permissions: contents: write` is present in `.github/workflows/autovote.yml` and that repository Actions settings permit workflow read/write access.

---

## Disclaimer

This project is intended strictly for educational and personal testing purposes. 
