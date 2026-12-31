"""Prepare the five CC0 previews without checking audio into Git.

The committed Ah fixture is sufficient for all unit tests. Network access
is opt-in. The renderers only read local files and never fetch anything.
"""

import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
CACHE = PROJECT / "build" / "physical-inputs"
AH = PROJECT / "examples" / "input" / "ahh.wav"


def sources():
    items = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    for item in items:
        item["path"] = str(AH if item["id"] == "ah" else CACHE / (item["id"] + ".mp3"))
    return items


def verify(item, audio):
    if hashlib.sha256(audio).hexdigest() != item["sha256"]:
        raise ValueError(f"{item['id']} differs from the reference recording")


def default_takes():
    items = sources()
    for item in items:
        path = Path(item["path"])
        if not path.is_file():
            raise FileNotFoundError(
                f"Missing {path}. Run python3 research/physical/prepare_inputs.py --fetch "
                "or supply your own vocal paths."
            )
        verify(item, path.read_bytes())
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--fetch", action="store_true", help="Download the five CC0 previews"
    )
    source.add_argument("--from-dir", type=Path, help="Local previews named <id>.mp3")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for item in sources():
        path = Path(item["path"])
        if path == AH or path.exists():
            verify(item, path.read_bytes())
        else:
            if args.from_dir:
                data = (args.from_dir / path.name).read_bytes()
            else:
                req = urllib.request.Request(
                    item["input"], headers={"User-Agent": "throat-riot-reference-research/1.0"}
                )
                with urllib.request.urlopen(req, timeout=30) as response:
                    data = response.read()
            verify(item, data)
            with path.open("xb") as f:
                f.write(data)
        print(f"Verified {item['id']} ({item['credit']})")


if __name__ == "__main__":
    main()
