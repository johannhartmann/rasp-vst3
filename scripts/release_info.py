"""Check the current release heading and print its notes for GitHub."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Require a matching vMAJOR.MINOR.PATCH tag")
    parser.add_argument("--version", action="store_true", help="Print the validated version only")
    args = parser.parse_args()
    cmake = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
    match = re.search(r"^project\(whisky-and-cigars VERSION (\d+\.\d+\.\d+)\b", cmake, re.M)
    if not match:
        parser.error("Cannot find project version in CMakeLists.txt")
    version = match[1]
    if args.tag is not None and args.tag != f"v{version}":
        parser.error(f"Expected tag v{version}")
    changes = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section = re.split(r"^## ", changes, flags=re.M)
    if len(section) < 2 or not section[1].startswith((version + " ", version + "\n")):
        parser.error(f"First changelog entry must be {version}")
    notes = section[1].partition("\n")[2].strip()
    if not notes:
        parser.error("Empty release notes")
    print(version if args.version else notes)


if __name__ == "__main__":
    main()
