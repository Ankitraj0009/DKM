<div align="center">

# DKM

**OSINT & capture suite — single file, terminal-first, zero cloud.**

[![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-3da639?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20termux-1f2430?style=flat-square)](.)
[![Version](https://img.shields.io/badge/version-3.0-f5b301?style=flat-square)](.)
[![Stars](https://img.shields.io/github/stars/Ankitraj0009/dkm?style=flat-square&color=f5b301)](https://github.com/Ankitraj0009/dkm/stargazers)

`photo forensics` · `username enumeration` · `login clones` · `device harvester` · `wplog` · `spincash`

</div>

---

## Table of contents

- [What is DKM](#what-is-dkm)
- [Why single file](#why-single-file)
- [Modules](#modules)
- [Requirements](#requirements)
- [Install](#install)
- [Tunnel setup](#tunnel-setup)
- [Usage](#usage)
- [Module guide](#module-guide)
- [SpinCash deep dive](#spincash-deep-dive)
- [Harvester deep dive](#harvester-deep-dive)
- [Telegram alerts](#telegram-alerts)
- [Folder layout](#folder-layout)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Roadmap](#roadmap)
- [Disclaimer](#disclaimer)
- [Author](#author)

---

## What is DKM

DKM is a single-file OSINT and capture toolkit that runs entirely in your terminal. No database, no cloud, no account, no second file. One `dkm.py`, one menu, plain Python, colour-coded cards as data arrives.

```
██████  ██  ██ ██   ██
██  ██ ██ ██  ███ ███
██  ██ ████   ██ █ ██
██  ██ ██ ██  ██   ██
█████  ██  ██ ██   ██
```

Built for red-teamers, OSINT learners and anyone who wants a fast local toolkit instead of ten browser tabs open.

Everything writes to disk in plain text, JSONL or CSV — no lock-in, no proprietary format, no sync. Grep it, diff it, commit it, delete it.

## Why single file

| | Typical toolkit | DKM |
|---|---|---|
| Install | 6 deps, venv, docker | `pip install -r requirements.txt` |
| Config | YAML + env + flags | menu, zero config |
| Files | 40+ modules | one `dkm.py` |
| Cloud | account + API key | none |
| Storage | external DB | local folders |

Single file matlab: copy karke kisi bhi box pe le jao, chalao, kaam karo, folder delete karke chhod do. Koi install footprint nahi.

## Modules

| # | Module | What it does | Output |
|---|--------|--------------|--------|
| 1 | **Photo OSINT** | EXIF dump, GPS extraction, MD5/SHA256, reverse-image links, full report | `dkm_results/report_*.txt` |
| 2 | **Username OSINT** | 35+ platform enumeration, three-state verdicts | `dkm_results/<user>_*.txt` |
| 3 | **Phishing Pages** | 90+ login clone templates with geo-stamped captures | `dkm_results/phish_*.jsonl` |
| 4 | **Harvester** | Mic, GPS and camera capture through one link | `loot/<sid>/` |
| 5 | **wplog** | WhatsApp login clone — country picker, number, OTP | `loot/<sid>_wplog/` |
| 6 | **SpinCash** | Spin & earn clone — wheel, wallet, register, bank, google, withdraw | `loot/<sid>_spin/` |

Every module that serves a page can open a public HTTPS tunnel automatically and prints a QR code.

## Requirements

- Python 3.8 or newer
- `requests`, `pillow` — core
- `qrcode` — optional, sirf QR printing ke liye
- Linux, macOS ya Termux
- Tunnel ke liye ek provider binary (neeche dekho) — sirf un modules ke liye jo public link banate hain

## Install

```bash
git clone https://github.com/Ankitraj0009/dkm.git
cd dkm
pip install -r requirements.txt
python3 dkm.py
```

Termux pe `pillow` ke liye:

```bash
pkg install python libjpeg-turbo libpng
pip install -r requirements.txt
```

## Tunnel setup

Capture modules ko public HTTPS chahiye, warna browser permissions (mic, camera, geolocation) block ho jati hain. `cloudflared` recommended hai — account nahi maangta:

```bash
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
  -o /tmp/cf && sudo mv /tmp/cf /usr/local/bin/cloudflared && sudo chmod +x /usr/local/bin/cloudflared
```

Termux pe:

```bash
pkg install cloudflared
```

Agar `cloudflared` PATH me nahi hai to DKM link generate nahi karega aur sirf LAN URL dega — us case me permissions kaam nahi karengi.

## Usage

```bash
python3 dkm.py
```

Menu se module chuno. Har server `Ctrl+C` se band hota hai. Results apne aap `dkm_results/` ya `loot/` me chale jate hain.

Session ke darmiyan:

| Key | Kya karta hai |
|---|---|
| `Ctrl+C` | server band |
| `n` / `p` | captured leads me next / previous page |
| `g` | page number pe jump |
| `e` | leads ko CSV me export |

## Module guide

**1 — Photo OSINT.** Image do, EXIF tags, camera model, timestamp, GPS coordinates, hashes aur reverse-image search links milte hain. Ek hi command me poora report file ban jata hai. GPS mile to map link bhi print hota hai.

**2 — Username OSINT.** Username do, 35+ platforms pe check hota hai. Verdict three-state hai — found / not found / unknown — taaki rate-limit ya block ko "account nahi hai" samajh ke galat na chalo.

**3 — Phishing Pages.** 90+ ready login clone templates. Template chuno, tunnel khulta hai, QR print hota hai, aur har submission IP + geo ke saath JSONL me append hota hai.

**4 — Harvester.** Ek link, teen permission — mic, GPS, camera, ya sab ek saath. Detail neeche.

**5 — wplog.** WhatsApp jaisa login flow: country picker, number, phir OTP screen. Number aur OTP dono capture hote hain, session folder me.

**6 — SpinCash.** Fake spin-and-earn platform, poora multi-step flow. Detail neeche.

## SpinCash deep dive

Poora fake earning platform: spinning wheel, wallet, Rs 50 signup bonus, payout account, Google verification, Rs 50 minimum withdrawal, terms aur conditions. Logo aur favicon built-in hain — koi external asset nahi.

Flow: `spin → register → bank → google → withdraw`

- Spin outcome server-side hai — client se wheel ko manipulate nahi kar sakta.
- Link auto-generate hota hai, QR print hota hai, browser khud khulta hai.
- Terminal cards per step colour-coded hote hain, taaki live dekh sako kaun kahan pahuncha.
- `[2]` saved leads paginate karta hai (`n` / `p` / `g`, `e` se CSV).
- Captured fields: name, email, phone, DOB, city, bank holder, account number, IFSC, UPI, google email, google password, IP, geo, user agent.

Payouts simulated hain — koi asli transfer nahi hota.

## Harvester deep dive

Mic, location, camera ya all — chuno aur link bhejo. Page "battery health check" ke bahane permission maangta hai, phir GPS fix, 12 second audio aur 8 camera frames upload karta hai.

- HTTPS tunnel link zaroori hai. Plain LAN `http://` par browser permission prompt dikhata hi nahi.
- Audio aur frames base64 chunks me aate hain, server decode karke `loot/<sid>/` me likhta hai.
- User ko page band karne ki zarurat nahi — capture background me ho jata hai.

## Telegram alerts

Token aur chat id `dkm.py` me default hain, isliye kuch set karne ki zarurat nahi. Bas ek baar apne bot ko `/start` bhej do, warna bot aapko message nahi kar sakta.

Override karna ho to:

```bash
export SPIN_TG_TOKEN=""
export SPIN_TG_CHAT=""
```

Register, bank details, google login aur withdrawal instantly push hote hain, IP + geo ke saath.

> Repo public hai, to token code me dikhta hai. Leak ho jaye to @BotFather se `/revoke` karke naya token lena padega.

## Folder layout

```
dkm.py              whole toolkit, single file
requirements.txt    requests, pillow, qrcode
dkm_results/        reports, enumeration dumps, capture logs
loot/               per-session folders (photos, audio, location, session.txt)
```

`dkm_results/` aur `loot/` dono gitignored hain — capture data repo me nahi jata.

## Troubleshooting

**`command not found: cloudflared`** — binary PATH me nahi hai. `which cloudflared` se check karo, ya `/usr/local/bin` me move karo.

**Permission prompt nahi aa raha** — aap `http://192.168.x.x` khole hue ho. Tunnel ka `https://` link use karo.

**Mic 12 second se kam** — user ne tab background me bheja ya screen lock kiya. Browser background tabs throttle karta hai, ye expected hai.

**`pip install pillow` fail** — build headers missing. Debian/Ubuntu pe `sudo apt install libjpeg-dev zlib1g-dev python3-dev`.

**QR nahi print hota** — `qrcode` install nahi hai. `pip install qrcode`. Baaki sab kaam karta rahega.

**Port already in use** — purana run atka hua hai. `pkill -f dkm.py` ya port badlo.

**Termux pe tunnel band** — Termux ko battery optimization se exempt karo, warna process sleep me chala jata hai.

## FAQ

**Kya data cloud pe jata hai?** Nahi. Sab local disk pe. Sirf Telegram alerts outbound jate hain, aur wahi optional hai.

**Credentials asli hain ya fake?** Capture asli hota hai, lekin login real provider pe verify nahi hota — clone page khud accept kar leta hai.

**Kitne concurrent users?** Do-teen aaram se. Python dev server hai, production load ke liye nahi.

**Mobile pe chalega?** Termux pe chalta hai. Tunnel setup karna padega.

**SpinCash se paisa milta hai?** Nahi, simulated hai. UI real jaisa hai bas.

## Roadmap

- [ ] Template chooser me search aur preview
- [ ] Harvester me video clip capture
- [ ] `dkm_results/` ke liye local HTML viewer
- [ ] Optional SQLite backend for large sessions
- [ ] Windows support

## Disclaimer

Authorised testing aur padhne ke liye banaya gaya hai. Cloned pages credentials collect karte hain — jo capture ho use verify karo, sach maan ke mat chalo. SpinCash ke payouts simulated hain, asli paisa nahi jata.

## Author

Ankitraj0009 — [github.com/Ankitraj0009](https://github.com/Ankitraj0009)

MIT licensed. Issues aur PRs welcome.
