"""Load the site's 50 words into the Supabase `words` table, straight from the project files.

Data sources: index.html (word, meaning, examples), audio/ (pronunciation files), icons.js (icons),
api/photo.py + .cache/photos.json (Unsplash photos).

Usage:
    python tools/seed_supabase.py rows                 # print row count and per-row checksums (no network)
    python tools/seed_supabase.py send <token-file>    # call the one-time public.seed_words() function

Note: the 50 words were loaded on 2026-12-02 and public.seed_words() was then disabled (it now always refuses).
To load again, recreate that function with a new one-time code first.

The checksum matches this SQL, so the database can be compared row by row:
    md5(concat_ws('|', word, part_of_speech, meaning_id, example_en, example_id, audio_path,
        coalesce(icon_id,''), coalesce(icon_svg_body,''), coalesce(icon_width::text,''), coalesce(icon_height::text,''),
        coalesce(photo_query,''), coalesce(photo_url,''), coalesce(photo_alt,''), coalesce(photo_photographer,''),
        coalesce(photo_photographer_url,''), coalesce(photo_page_url,'')))
"""
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from api.photo import PHOTO_QUERIES  # noqa: E402

SUPABASE_URL = "https://vvvuvrfwiwbrlcwsxdrx.supabase.co"
PUBLISHABLE_KEY = "sb_publishable_K7znmeNMpqrRDlwkv575cQ_mDVcFsSE"  # public browser key, not a secret

FIELDS = ["word", "part_of_speech", "meaning_id", "example_en", "example_id", "audio_path",
          "icon_id", "icon_svg_body", "icon_width", "icon_height",
          "photo_query", "photo_url", "photo_alt", "photo_photographer", "photo_photographer_url", "photo_page_url"]


def build_rows() -> list[dict]:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    words = [json.loads(m) for m in re.findall(
        r'^\s*(\["[a-z]+","(?:verb|noun|adjective|adverb)".*\]),?\s*$', html, re.M)]
    icons_js = (ROOT / "icons.js").read_text(encoding="utf-8")
    icons = json.loads(icons_js[icons_js.index("{"):icons_js.rindex("}") + 1])
    photos = json.loads((ROOT / ".cache" / "photos.json").read_text(encoding="utf-8"))

    rows = []
    for i, (word, pos, meaning, ex, ex_id) in enumerate(words, 1):
        ic = icons.get(word)
        ph = photos.get(word) if word in PHOTO_QUERIES else None
        if word in PHOTO_QUERIES and not ph:
            raise SystemExit(f"No cached photo for {word}: run the local server once to fetch it.")
        if not (ROOT / "audio" / f"{word}.mp3").is_file():
            raise SystemExit(f"Missing audio file for {word}")
        rows.append({
            "sort_order": i, "word": word, "part_of_speech": pos, "meaning_id": meaning,
            "example_en": ex, "example_id": ex_id, "audio_path": f"audio/{word}.mp3",
            "icon_id": ic and ic["id"], "icon_svg_body": ic and ic["body"],
            "icon_width": ic and ic["w"], "icon_height": ic and ic["h"],
            "photo_query": PHOTO_QUERIES.get(word),
            "photo_url": ph and ph["image"], "photo_alt": ph and ph["alt"],
            "photo_photographer": ph and ph["photographer"],
            "photo_photographer_url": ph and ph["photographer_url"], "photo_page_url": ph and ph["photo_page"],
        })
    if len(rows) != 50 or len({r["word"] for r in rows}) != 50:
        raise SystemExit(f"Expected 50 unique words, found {len(rows)}")
    return rows


def checksum(row: dict) -> str:
    text = "|".join("" if row[f] is None else str(row[f]) for f in FIELDS)
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def send(token_file: str) -> None:
    body = json.dumps({"seed_token": Path(token_file).read_text().strip(), "payload": build_rows()}).encode()
    req = urllib.request.Request(
        f"{SUPABASE_URL}/rest/v1/rpc/seed_words", data=body, method="POST",
        headers={"apikey": PUBLISHABLE_KEY, "Authorization": f"Bearer {PUBLISHABLE_KEY}",
                 "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            result = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Supabase error {e.code}: {e.read().decode()[:500]}")
    counts = {}
    for item in result:
        counts[item["action"]] = counts.get(item["action"], 0) + 1
    print("rows returned:", len(result), counts)
    print("updated:", [i["word"] for i in result if i["action"] == "updated"])


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "rows":
        rows = build_rows()
        print(len(rows), "rows")
        print(json.dumps({r["word"]: checksum(r) for r in rows}))
    elif len(sys.argv) == 3 and sys.argv[1] == "send":
        send(sys.argv[2])
    else:
        print(__doc__)
