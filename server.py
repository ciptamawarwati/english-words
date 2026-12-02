"""Local backend for the vocabulary site.

- Serves the site (only the public files, never .env or tools/).
- GET /api/photo/<word> searches Unsplash with the Access Key from .env and returns
  the photo URL plus the photographer credit. The key never leaves this server.

Run:  .venv\\Scripts\\python.exe server.py      then open http://127.0.0.1:8000
"""
import json
import mimetypes
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from api.config import build_config_js  # shared with the Vercel function (/config.js)
from api.photo import PHOTO_QUERIES, lookup  # shared with the Vercel function

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
CACHE_FILE = ROOT / ".cache" / "photos.json"
HOST, PORT = "127.0.0.1", 8000

# Only these files/folders are ever served to the browser.
PUBLIC_FILES = {"index.html", "icons.js"}
PUBLIC_DIRS = {"audio", "licenses"}

_cache_lock = threading.Lock()


def read_env(name: str) -> str:
    """Read one variable from .env (then .env.local) on every call, so editing needs no restart."""
    value = ""
    for path in (ENV_FILE, ROOT / ".env.local"):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith(name + "="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
    return value


def read_key() -> str:
    return read_env("UNSPLASH_ACCESS_KEY")


def load_cache() -> dict:
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_cache(cache: dict) -> None:
    CACHE_FILE.parent.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")


def get_photo(word: str) -> tuple[int, dict]:
    if word not in PHOTO_QUERIES:
        return 404, {"error": "Kata ini belum punya foto."}
    with _cache_lock:
        cached = load_cache().get(word)
    if cached:
        return 200, cached
    status, photo = lookup(word, read_key(), "API key Unsplash belum diisi di file .env (UNSPLASH_ACCESS_KEY).")
    if status != 200:
        return status, photo
    with _cache_lock:
        cache = load_cache()
        cache[word] = photo
        save_cache(cache)
    return 200, photo


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: dict) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        if path == "/config.js":
            body = build_config_js(read_env).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path.startswith("/api/photo/"):
            status, data = get_photo(path[len("/api/photo/"):].lower())
            return self._json(status, data)

        rel = "index.html" if path == "/" else path.lstrip("/")
        parts = rel.split("/")
        allowed = (rel in PUBLIC_FILES) or (len(parts) == 2 and parts[0] in PUBLIC_DIRS and not parts[1].startswith("."))
        target = (ROOT / rel).resolve()
        if not allowed or ".." in parts or not target.is_file() or ROOT not in target.parents:
            return self._send(404, b"Not found", "text/plain; charset=utf-8")
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    def log_message(self, fmt, *args) -> None:  # keep the console quiet except errors
        if len(args) > 1 and str(args[1])[:1] == "5":  # 404s are normal (words without a photo)
            super().log_message(fmt, *args)


class Server(ThreadingHTTPServer):
    # On Windows, address reuse lets a second copy bind the same port silently and serve stale code.
    allow_reuse_address = False


if __name__ == "__main__":
    try:
        httpd = Server((HOST, PORT), Handler)
    except OSError:
        raise SystemExit(f"Port {PORT} sudah dipakai: server situs ini kemungkinan sudah berjalan di jendela lain. "
                         f"Buka saja http://{HOST}:{PORT}, atau tutup jendela server yang lama dulu.")
    print(f"Situs berjalan di http://{HOST}:{PORT}  (tekan Ctrl+C untuk berhenti)")
    if not read_key():
        print("Catatan: UNSPLASH_ACCESS_KEY di .env masih kosong, jadi foto belum akan tampil.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Server dihentikan.")
