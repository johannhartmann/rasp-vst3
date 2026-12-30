"""Extract only metadata-listed WAVs from the user-provided EMVD archive."""
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent / "references"
ARCHIVE = ROOT / "audio.tar.xz"
DEST = ROOT / "emvd"


def main():
    with (ROOT / "emvd_metadata_files.csv").open(encoding="utf-8-sig", newline="") as stream:
        expected = {r["file_name"] for r in csv.DictReader(stream)}
    DEST.mkdir(exist_ok=True)
    index = []
    seen = set()
    with tarfile.open(ARCHIVE, "r|xz") as archive:
        for member in archive:
            name = PurePosixPath(member.name).name
            if not member.isfile() or name not in expected or not name.endswith(".wav"):
                continue
            if name in seen:
                raise ValueError(f"Duplicate basename in archive: {name}")
            seen.add(name)
            if member.size > 100_000_000:
                raise ValueError(f"Unexpectedly large member: {name}")
            data = archive.extractfile(member).read()
            if data[:4] not in (b"RIFF", b"RF64") or data[8:12] != b"WAVE":
                raise ValueError(f"Not a WAV: {name}")
            target = DEST / name
            if target.exists() and target.read_bytes() != data:
                raise ValueError(f"Refusing to overwrite changed file: {target}")
            if not target.exists():
                target.write_bytes(data)
            index.append(dict(file=name, archive_member=member.name, bytes=len(data),
                              sha256=hashlib.sha256(data).hexdigest()))
            if len(index) % 100 == 0:
                print(f"Extracted {len(index)} WAV files", flush=True)
    missing = sorted(expected - seen)
    (DEST / "index.json").write_text(json.dumps(dict(files=index, missing=missing), indent=2), encoding="utf-8")
    print(json.dumps(dict(extracted=len(index), missing=missing, bytes=sum(r['bytes'] for r in index))), flush=True)
    if missing:
        raise ValueError("Some metadata-listed WAVs are missing")


if __name__ == "__main__":
    main()
