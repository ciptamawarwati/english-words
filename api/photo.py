"""Unsplash photo lookup, shared by the Vercel serverless function and the local server.py.

On Vercel this file is the function behind  GET /api/photo/<word>  (see vercel.json rewrite).
The Access Key comes from the UNSPLASH_ACCESS_KEY environment variable and never reaches the browser:
the response only contains the public image URL and the photographer credit.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

APP_NAME = "kosakata_inggris"  # used in Unsplash attribution links (utm_source)

# Words that have a photo, and the search query that best shows each meaning.
# Abstract words with no photo that clearly shows the meaning are left out on purpose:
# assume, crucial, determine, factor, involve, method, potential, previous, relevant,
# require, significant, sufficient, therefore.
PHOTO_QUERIES = {
    "achieve": "graduation celebration success",
    "analyze": "person analyzing charts data",
    "approach": "team planning whiteboard",
    "benefit": "person jogging park healthy",
    "challenge": "mountain climber steep",
    "consider": "woman thinking hand on chin",
    "contribute": "volunteers teamwork together",
    "define": "dictionary page",
    "demonstrate": "teacher demonstrating experiment classroom",
    "develop": "seedling growth stages",
    "efficient": "organized desk productivity",
    "emphasize": "yellow highlighter on book",
    "encourage": "friends cheering support",
    "environment": "green forest nature",
    "essential": "glass of drinking water",
    "evaluate": "teacher grading papers",
    "evidence": "detective magnifying glass fingerprint",
    "establish": "university campus building",
    "focus": "student focused studying",
    "identify": "magnifying glass search",
    "improve": "climbing stairs progress",
    "indicate": "road sign arrow direction",
    "influence": "falling dominoes",
    "maintain": "mechanic maintenance repair",
    "obtain": "graduate holding diploma certificate",
    "opinion": "people discussing debate",
    "opportunity": "open door light",
    "participate": "students raising hands classroom",
    "perspective": "person looking at city view from above",
    "process": "factory assembly line",
    "provide": "volunteer giving food donation",
    "purpose": "dartboard bullseye",
    "research": "scientist laboratory microscope",
    "resource": "library bookshelves",
    "respond": "person replying message phone",
    "strategy": "chess board game",
    "various": "colorful variety of fruits",
}

# Skip photos whose description suggests something unsuitable for a study app.
BLOCKED_ALT = re.compile(r"middle finger|obscene|nude|naked|lingerie|gun|weapon|blood|cigarette|alcohol|beer", re.I)


def utm(url: str) -> str:
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}utm_source={APP_NAME}&utm_medium=referral"


def search_unsplash(word: str, key: str) -> dict:
    params = urllib.parse.urlencode({
        "query": PHOTO_QUERIES[word], "per_page": 5, "orientation": "landscape", "content_filter": "high",
    })
    req = urllib.request.Request(
        f"https://api.unsplash.com/search/photos?{params}",
        headers={"Authorization": f"Client-ID {key}", "Accept-Version": "v1"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        results = json.load(r).get("results", [])
    results = [p for p in results if not BLOCKED_ALT.search(p.get("alt_description") or "")]
    if not results:
        raise LookupError("no results")
    p = results[0]
    return {
        "word": word,
        # Unsplash requires hotlinking its image URLs (no re-hosting).
        "image": p["urls"]["raw"] + "&w=640&h=360&fit=crop&q=80",
        "alt": p.get("alt_description") or word,
        "photographer": p["user"]["name"],
        "photographer_url": utm(p["user"]["links"]["html"]),
        "unsplash_url": utm("https://unsplash.com/"),
        "photo_page": utm(p["links"]["html"]),
    }


def lookup(word: str, key: str, missing_key_msg: str) -> tuple[int, dict]:
    """Search Unsplash for one word and map failures to a status code and a readable message."""
    if word not in PHOTO_QUERIES:
        return 404, {"error": "Kata ini belum punya foto."}
    if not key:
        return 503, {"error": missing_key_msg}
    try:
        return 200, search_unsplash(word, key)
    except urllib.error.HTTPError as e:
        msg = {401: "API key Unsplash tidak valid.",
               403: "Batas permintaan Unsplash per jam sudah habis. Coba lagi nanti."}.get(e.code, f"Unsplash error {e.code}")
        return 502, {"error": msg}
    except LookupError:
        return 404, {"error": "Unsplash tidak menemukan foto untuk kata ini."}
    except (urllib.error.URLError, TimeoutError):
        return 502, {"error": "Tidak bisa terhubung ke Unsplash."}


class handler(BaseHTTPRequestHandler):
    """Vercel Python runtime entry point."""

    def do_GET(self) -> None:
        url = urllib.parse.urlparse(self.path)
        word = (urllib.parse.parse_qs(url.query).get("word") or [url.path.rstrip("/").rsplit("/", 1)[-1]])[0]
        status, data = lookup(
            word.lower(),
            os.environ.get("UNSPLASH_ACCESS_KEY", "").strip(),
            "UNSPLASH_ACCESS_KEY belum diatur di Environment Variables Vercel.",
        )
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        # Let Vercel's CDN keep successful results for a week, so Unsplash's hourly limit is rarely touched.
        self.send_header("Cache-Control", "public, s-maxage=604800, stale-while-revalidate=86400" if status == 200 else "no-store")
        self.end_headers()
        self.wfile.write(body)
