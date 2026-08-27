#!/usr/bin/env python3
"""TrueCommunity status bot — Windows VPS + truehieu.pro.

Long-running:  python bot.py
One-shot:      python bot.py --once   (GitHub Actions)

Env:
  DISCORD_BOT_TOKEN     required
  DISCORD_CHANNEL_ID    default: 1542359809058283573
  DISCORD_MESSAGE_ID    default: 1542362355956977746
  WEBSITE_URL           default: https://truehieu.pro
  WINDOWS_HEALTH_URL    optional extra probe for Windows VPS
  INTERVAL_SECONDS      default: 60
  PORT                  health HTTP port (Koyeb/Railway), default 8080
"""
from __future__ import annotations

import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = "https://discord.com/api/v10"
TZ = timezone(timedelta(hours=7))
CTX = ssl.create_default_context()

CHANNEL_ID = os.environ.get("DISCORD_CHANNEL_ID", "1542359809058283573")
MESSAGE_ID = os.environ.get("DISCORD_MESSAGE_ID", "1542362355956977746")
WEBSITE_URL = os.environ.get("WEBSITE_URL", "https://truehieu.pro")
WINDOWS_URL = os.environ.get("WINDOWS_HEALTH_URL", "").strip()
INTERVAL = max(15, int(os.environ.get("INTERVAL_SECONDS", "60")))
PORT = int(os.environ.get("PORT", "8080"))

LAST: dict = {
    "ok": False,
    "windows": None,
    "website": None,
    "updated_at": None,
    "error": None,
}


def token() -> str:
    t = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
    if not t:
        raise SystemExit("Missing DISCORD_BOT_TOKEN")
    return t


def probe(url: str, timeout: int = 15) -> dict:
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(
            url,
            method="GET",
            headers={"User-Agent": "TrueCommunity-Status/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            body = r.read(4096)
            ms = int((time.monotonic() - t0) * 1000)
            code = r.status
            ok = 200 <= code < 400
            text = body.decode("utf-8", errors="replace")
            return {
                "ok": ok,
                "code": code,
                "ms": ms,
                "error": None,
                "has_windows": "Windows VPS" in text or "Windows" in text,
            }
    except urllib.error.HTTPError as e:
        ms = int((time.monotonic() - t0) * 1000)
        code = e.code
        return {
            "ok": 200 <= code < 400,
            "code": code,
            "ms": ms,
            "error": f"HTTP {code}",
            "has_windows": False,
        }
    except Exception as e:
        ms = int((time.monotonic() - t0) * 1000)
        return {
            "ok": False,
            "code": None,
            "ms": ms,
            "error": f"{type(e).__name__}",
            "has_windows": False,
        }


def discord(method: str, path: str, payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bot {token()}",
            "User-Agent": "TrueCommunity-Status/1.0",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8")
            return r.status, json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        return e.code, err


def fmt_service(name: str, result: dict) -> tuple[str, str]:
    if result["ok"]:
        extra = f"HTTP {result['code']} · {result['ms']}ms"
        return f"✅ {name}", f"Operational · {extra}"
    err = result["error"] or (f"HTTP {result['code']}" if result["code"] else "unreachable")
    return f"❌ {name}", f"Outage · {err} · {result['ms']}ms"


def build_embed(windows: dict, website: dict) -> dict:
    now = datetime.now(TZ)
    unix = int(now.timestamp())
    all_ok = bool(windows["ok"] and website["ok"])
    w_name, w_val = fmt_service("Windows VPS", windows)
    s_name, s_val = fmt_service("Website", website)
    return {
        "title": "📡 Status",
        "description": f"Auto-check · cập nhật <t:{unix}:R> · <t:{unix}:F>",
        "color": 5763719 if all_ok else 15548997,
        "fields": [
            {"name": w_name, "value": w_val, "inline": True},
            {
                "name": s_name,
                "value": f"[truehieu.pro]({WEBSITE_URL})\n{s_val}",
                "inline": True,
            },
        ],
        "footer": {"text": f"TrueCommunity • {now.strftime('%H:%M %d/%m/%Y')} (GMT+7)"},
    }


def run_check() -> dict:
    website = probe(WEBSITE_URL)
    # Windows VPS is provisioned from truehieu.pro. If WINDOWS_HEALTH_URL is
    # unset, the control plane (website) is the Windows status signal.
    windows = probe(WINDOWS_URL) if WINDOWS_URL else dict(website)
    embed = build_embed(windows, website)
    status, res = discord(
        "PATCH",
        f"/channels/{CHANNEL_ID}/messages/{MESSAGE_ID}",
        {"embeds": [embed], "content": ""},
    )
    snapshot = {
        "ok": status == 200 and windows["ok"] and website["ok"],
        "discord": status,
        "windows": windows,
        "website": website,
        "updated_at": datetime.now(TZ).isoformat(),
        "error": None if status == 200 else str(res)[:300],
    }
    LAST.update(snapshot)
    print(
        json.dumps(
            {
                "discord": status,
                "windows": windows["ok"],
                "website": website["ok"],
                "w_ms": windows["ms"],
                "s_ms": website["ms"],
            }
        ),
        flush=True,
    )
    return snapshot


class HealthHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        body = json.dumps(LAST).encode("utf-8")
        code = 200 if LAST.get("ok") else 503
        if self.path in ("/healthz", "/health", "/"):
            code = 200
            body = b'{"status":"ok"}'
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve():
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    httpd.serve_forever()


def main():
    once = "--once" in sys.argv
    if once:
        snap = run_check()
        sys.exit(0 if snap["discord"] == 200 else 1)

    threading.Thread(target=serve, daemon=True).start()
    print(f"health on :{PORT}  interval={INTERVAL}s", flush=True)
    while True:
        try:
            run_check()
        except Exception as e:
            LAST["error"] = repr(e)
            LAST["ok"] = False
            print("CHECK_FAIL", repr(e), flush=True)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
