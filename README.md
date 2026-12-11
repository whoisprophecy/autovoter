# 🤖 Top.gg Cloud AutoVoter

A serverless, multi-bot automated voter for **Top.gg** powered by **Python**, **Patchright**, and **GitHub Actions**. Runs completely in the cloud on a self-adjusting 12-hour schedule—no local PC required.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated-2088FF?logo=github-actions&logoColor=white)
![Patchright](https://img.shields.io/badge/Browser-Patchright_Chromium-45B8D8)

---

## ✨ Features

* **100% Cloud-Hosted:** Runs on GitHub Actions Ubuntu runners while your PC is asleep or shut down.
* **Multi-Bot Support:** Votes for multiple Discord bots in a single browser session (reusing the same Cloudflare clearance).
* **Stealth Browser Automation:** Uses `patchright` running headed inside an `xvfb` virtual display to handle Cloudflare Turnstile checks.
* **Self-Rescheduling Cron:** Automatically rewrites its own workflow schedule to `+12h 10m` after every run to prevent timing drift and avoid GitHub's 60-day inactivity pause.
* **Cooldown-Aware & Safe:** Detects active 12-hour cooldowns, skips cleanly without failing the run, and saves debug screenshots as downloadable artifacts if an error occurs.

---

## 📂 Project Structure

```text
├── .github/
│   └── workflows/
│       └── autovote.yml   # GitHub Actions runner + auto-rescheduling cron
├── autovote.py            # Multi-bot Patchright voting script
├── requirements.txt       # Python dependencies (patchright)
└── README.md
