"""Browser configuration built from environment variables, served as /config.js.

A plain HTML page cannot read .env or Vercel's Environment Variables itself, so this endpoint turns
the two PUBLIC Supabase values into a small script:  window.APP_CONFIG = {...}

    SUPABASE_URL              e.g. https://<project-ref>.supabase.co
    SUPABASE_PUBLISHABLE_KEY  sb_publishable_... (or the legacy anon key)

Secret keys are refused: a value that looks like a secret or service_role key is never sent to the browser.
Used by Vercel (this file, via the /config.js rewrite in vercel.json) and by the local server.py.
"""
import base64
import json
import os
from http.server import BaseHTTPRequestHandler


def _is_secret_key(key: str) -> bool:
    if key.startswith(("sb_secret_", "sbp_")):
        return True
    parts = key.split(".")
    if len(parts) == 3:  # legacy JWT key: only the "anon" role is public
        try:
            payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
            return payload.get("role") != "anon"
        except ValueError:
            return True
    return False


def build_config_js(get_env) -> str:
    """get_env(name) -> str. Returns the JavaScript served as /config.js."""
    url = (get_env("SUPABASE_URL") or "").strip().rstrip("/")
    key = (get_env("SUPABASE_PUBLISHABLE_KEY") or "").strip()
    problems = []
    if not url:
        problems.append("SUPABASE_URL belum diisi")
    if not key:
        problems.append("SUPABASE_PUBLISHABLE_KEY belum diisi")
    elif _is_secret_key(key):
        problems.append("SUPABASE_PUBLISHABLE_KEY berisi secret/service_role key, jadi tidak dikirim ke browser")
        key = ""
    config = {"supabaseUrl": url, "supabasePublishableKey": key, "configError": "; ".join(problems)}
    return "window.APP_CONFIG = " + json.dumps(config) + ";\n"


class handler(BaseHTTPRequestHandler):
    """Vercel Python runtime entry point."""

    def do_GET(self) -> None:
        body = build_config_js(os.environ.get).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
