"""Fetch public CC0 singing previews and preserve provenance for listening research."""
from pathlib import Path
import hashlib
import html
import json
import re
import urllib.request

ROOT = Path(__file__).resolve().parent / "references"
SOURCES = [
    ("clean_female_dry_chops", "https://freesound.org/people/f-r-a-g-i-l-e/sounds/478626/"),
    ("clean_female_freestyle", "https://freesound.org/people/buggly/sounds/697384/"),
    ("clean_female_soft_melody", "https://freesound.org/people/buggly/sounds/752368/"),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "whisky-and-cigars-reference-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read()


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    records = []
    for name, page in SOURCES:
        try:
            markup = get(page).decode("utf-8")
            if "creativecommons.org/publicdomain/zero/1.0" not in markup:
                raise ValueError("CC0 license link not present; download skipped")
            urls = re.findall(r'https?[^\s"<>]+', html.unescape(markup))
            previews = [u for u in urls if "previews/" in u and "-hq." in u]
            previews.sort(key=lambda u: (".ogg" not in u, u))
            if not previews:
                raise ValueError("No public HQ preview URL found")
            url = previews[0]
            extension = ".ogg" if ".ogg" in url else ".mp3"
            data = get(url)
            if not (data.startswith(b"OggS") or data.startswith(b"ID3") or data[:1] == b"\xff"):
                raise ValueError("Response is not recognized audio")
            path = ROOT / (name + extension)
            path.write_bytes(data)
            record = dict(name=name, file=path.name, source_page=page,
                          download_url=url, license="CC0-1.0",
                          license_url="https://creativecommons.org/publicdomain/zero/1.0/",
                          quality="Lossy public HQ preview, not original upload",
                          listening_status="Not yet auditioned; category based on source description",
                          sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
            records.append(record)
            print(json.dumps(record), flush=True)
        except Exception as exc:
            print(json.dumps(dict(name=name, error=str(exc))), flush=True)
    (ROOT / "manifest.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
