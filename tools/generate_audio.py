"""Generate English pronunciation MP3s for the vocabulary in index.html using edge-tts.

Usage:
    python tools/generate_audio.py              # all words
    python tools/generate_audio.py achieve focus  # only these words

Existing files in audio/ are never regenerated. Failed words are listed at the end.
"""
import asyncio
import re
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "audio"
VOICE = "en-US-AriaNeural"
RATE = "-10%"  # slightly slower than normal, easier for learners
RETRIES = 3


def load_words() -> list[str]:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    return re.findall(r'^\s*\["([a-z]+)","(?:verb|noun|adjective|adverb)"', html, re.M)


async def make(word: str) -> str:
    out = AUDIO_DIR / f"{word}.mp3"
    if out.exists() and out.stat().st_size > 0:
        return "skipped"
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            tmp = out.with_suffix(".part")
            await edge_tts.Communicate(word, VOICE, rate=RATE).save(str(tmp))
            if tmp.stat().st_size == 0:
                raise RuntimeError("empty audio")
            tmp.replace(out)
            return "created"
        except Exception as e:  # network hiccups etc.
            last_err = e
            await asyncio.sleep(1.5 * attempt)
    out.with_suffix(".part").unlink(missing_ok=True)
    return f"failed: {last_err}"


async def main() -> int:
    AUDIO_DIR.mkdir(exist_ok=True)
    all_words = load_words()
    words = sys.argv[1:] or all_words
    unknown = [w for w in words if w not in all_words]
    if unknown:
        print("Not in index.html:", ", ".join(unknown))
        return 2
    failed = []
    for w in words:
        status = await make(w)
        print(f"{w:14} {status}")
        if status.startswith("failed"):
            failed.append(w)
    print(f"\nTotal {len(words)} | failed {len(failed)}" + (f": {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
