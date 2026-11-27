<h1 align="center">DKM</h1>

<p align="center"><strong>All-in-One OSINT &amp; Capture Suite</strong></p>

<p align="center">Photo forensics · Username enumeration · Credential pages · Device capture</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9%2B-black?style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/platform-linux%20%7C%20windows%20%7C%20macos-black?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/deps-requests%20%7C%20pillow-black?style=flat-square" alt="deps">
  <img src="https://img.shields.io/badge/license-MIT-black?style=flat-square" alt="license">
  <img src="https://img.shields.io/badge/status-active-black?style=flat-square" alt="status">
</p>

---

## Overview

DKM is a single-file, menu-driven OSINT toolkit for reconnaissance work. It bundles four independent modules behind one terminal interface: image forensics with geolocation, cross-platform username discovery, localised credential-capture pages, and a browser-based device capture harness.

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
- [Tuning](#tuning)
- [Roadmap](#roadmap)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Features

| # | Module | Description |
|---|--------|-------------|
| **1** | **Photo OSINT** | Reads EXIF, GPS coordinates, camera/software tags, MD5 + SHA-256. Generates map, satellite and Street View links plus a reverse-image-search set across 8 engines. Writes a structured report. |
| **2** | **Username OSINT** | Concurrent enumeration across 35+ platforms with per-platform verdicts (`FOUND` / `NOT FOUND` / `UNKNOWN`) and a saved report. |
| **3** | **Phishing Pages** | 84 locally-served login clones with brand-consistent UI, live credential capture, formatted capture cards, IP geolocation and a saved-captures viewer. |
| **4** | **Harvester** | Sends a link that shows a battery-recovery ad, then captures microphone audio, GPS coordinates or camera frames — with live terminal output and an HTTPS tunnel helper. |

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
- **Optional:** `qrcode`, `cloudflared` or `ngrok`

---

## Installation

```bash
git clone https://github.com/Ankitraj0009/dkm.git
cd dkm

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
