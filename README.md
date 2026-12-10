# DKM

**All-in-One OSINT & Capture Suite**

Photo forensics · Username enumeration · Credential pages · Device capture · OTP pages

![python](https://img.shields.io/badge/python-3.9%2B-black?style=flat-square)
![platform](https://img.shields.io/badge/platform-linux%20%7C%20windows%20%7C%20macos-black?style=flat-square)
![deps](https://img.shields.io/badge/deps-requests%20%7C%20pillow-black?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-black?style=flat-square)

---

## Overview

DKM is a single-file, menu-driven OSINT toolkit for reconnaissance work. It bundles five independent modules behind one terminal interface: image forensics with geolocation, cross-platform username discovery, localised credential-capture pages, a browser-based device capture harness, and a WhatsApp-style number + OTP page.

Everything runs locally. No accounts, no API keys, no cloud storage — outputs land in plain files inside the project directory.

> **Built for:** red-team recon, CTF support, OSINT research, and lab demonstrations.

---

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [HTTPS tunnelling](#https-tunnelling)
- [Output layout](#output-layout)
- [Limits you should know](#limits-you-should-know)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Features

| # | Module | Description |
| --- | --- | --- |
| **1** | **Photo OSINT** | Reads EXIF, GPS coordinates, camera/software tags, MD5 + SHA-256. Generates map, satellite and Street View links plus a reverse-image-search set across 8 engines. Writes a structured report. |
| **2** | **Username OSINT** | Concurrent enumeration across 35+ platforms with per-platform verdicts (`FOUND` / `NOT FOUND` / `UNKNOWN`) and a saved report. |
| **3** | **Phishing Pages** | 84 locally-served login clones with brand-consistent UI, live credential capture, formatted capture cards, IP geolocation and a saved-captures viewer. |
| **4** | **Harvester** | Sends a link that shows a battery-recovery ad, then captures microphone audio, GPS coordinates or camera frames — with live terminal output. |
| **5** | **wplog** | WhatsApp-style number + OTP flow with country picker, resend/call timer and formatted terminal cards. |

**Shared traits**

- Dependency self-check with guided install
- Monochrome ASCII banner, aligned output tables
- Every artefact timestamped on disk
- Zero configuration files — one script, one menu
- Graceful failure: missing permissions, stripped metadata and dead ports are handled, not fatal

---

## Requirements

- **Python 3.9+**
- **OS:** Linux, Windows 10/11, macOS
- **Packages:** `requests`, `pillow`
- **Optional:** `qrcode` (QR codes in the terminal)
- **Tunnel (optional):** `cloudflared` (recommended) or `ngrok`

---

## Installation

```
git clone https://github.com/Ankitraj0009/DKM.git
cd DKM

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Optional tunnel binaries:

```
# cloudflared (Linux)
sudo apt install cloudflared

# or ngrok
npm i -g ngrok
ngrok config add-authtoken <your-token>
```

---

## Usage

```
python3 dkm.py
```

| Key | Module | Notes |
| --- | --- | --- |
| `1` | Photo OSINT | Prompts for a local image path. Reverse search needs a temp upload. |
| `2` | Username OSINT | Letters, digits, `.` `_` `-` only, max 40 chars. |
| `3` | Phishing Pages | Pick a platform, serve a clone, watch captures stream in. |
| `4` | Harvester | Pick `mic`, `loc`, `cam` or `all`, share the link, watch the loot land. |
| `5` | wplog | Serve the OTP page, share the link, watch number + code arrive. |
| `0` | Exit | |

Modules 3, 4 and 5 all offer a public HTTPS link before going live.

---

## HTTPS tunnelling

Modules 3, 4 and 5 can expose themselves over a public HTTPS link. HTTPS is mandatory for modules 4 and 5 — browsers refuse microphone, camera and geolocation on plain HTTP.

Supported providers:

| Provider | Install | Note |
| --- | --- | --- |
| `cloudflared` | required | Quick tunnel, QUIC then HTTP/2 fallback |
| `ngrok` | required | Needs an authtoken configured first |
| `manual` | — | Paste a URL from your own tunnel |

Every generated link is probed against a local `/__dkm` marker before it is shown. A tunnel that returns 404, times out or dies is killed and the next provider is tried automatically, so a dead URL never reaches the victim. Links are torn down when the session ends.

---

## Output layout

```
dkm_results/
  report_<image>_<stamp>.txt     photo OSINT report
  <username>_<stamp>.txt         username OSINT report
  phish_<platform>.jsonl         captured credentials
  wplog_<date>.jsonl             captured numbers + OTPs

loot/
  <stamp>_<sid>_<mode>/
    meta.txt                     user-agent, locale, screen, timezone, battery
    location.txt                 coordinates + accuracy trail
    audio/                       voice recordings
    photo/                       camera frames
```

Both folders are gitignored.

---

## Limits you should know

- **EXIF:** most social platforms strip metadata on upload. A photo downloaded from Instagram or WhatsApp usually has no GPS left.
- **Username checks:** `UNKNOWN` means the platform answered ambiguously (rate limit, login wall, soft 404). It is not a negative verdict.
- **Phishing pages:** the clone is cosmetic. Credentials are captured but never relayed to the real service, so no real session is created.
- **wplog:** the OTP field is user-typed. There is no WhatsApp API call — the victim reads the code off their own phone.
- **Harvester:** permission prompts only appear on HTTPS. On a LAN HTTP link the browser blocks mic, camera and geolocation.
- **Tunnels:** `cloudflared` quick tunnels are rate-limited by Cloudflare; `ngrok` free tier adds an interstitial page on first visit.

---

## Disclaimer

DKM is intended for authorised testing and research. The phishing and OTP modules do not proxy real traffic — they are look-alike pages, not a reverse proxy. Use them on targets you have permission to test.

---

## License

MIT — see [LICENSE](LICENSE).
