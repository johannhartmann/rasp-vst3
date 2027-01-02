"""Instrument a disposable copy of the pinned GlassVoice simulator, never the plug-in."""

from pathlib import Path
import argparse
import shutil
import subprocess

REV = "a7cc8ba8c6f3e877e1530833330608328ddb35ae"


def prepare(root, work):
    if (
        subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"])
        .decode()
        .strip()
        != REV
    ):
        raise ValueError("Unexpected GlassVoice revision")
    work.mkdir(parents=True)
    for name in ["chimera", "biomechanics"]:
        shutil.copytree(root / "crates" / name, work / "crates" / name)
    shutil.copyfile(root / "Cargo.lock", work / "Cargo.lock")
    manifest = (root / "Cargo.toml").read_text()
    (work / "Cargo.toml").write_text(
        manifest.replace(
            manifest.split("members = ")[1].splitlines()[0],
            '["crates/biomechanics", "crates/chimera"]',
        )
    )
    src = work / "crates/biomechanics/src"
    lib = src / "lib.rs"
    code = lib.read_text(encoding="utf8")
    for before, after in [
        (
            "pub struct Voice {",
            "pub struct Voice {\n    pub cycle_trace: Vec<[f64;4]>,",
        ),
        (
            "ventricular: VentricularFolds::default(),",
            "cycle_trace: Vec::new(), ventricular: VentricularFolds::default(),",
        ),
        ("for _ in 0..self.dec.factor {", "for phase in 0..self.dec.factor {"),
        (
            "let mut y = net.step(palv, area);",
            """let mut y = net.step(palv, area);
                if phase == 0 {
                    self.cycle_trace.push([raw_area, area, net.flow(), self.ventricular.x]);
                }""",
        ),
        (") + vf_wake;", ") + 0. * vf_wake;"),
    ]:
        if code.count(before) != 1:
            raise ValueError(before)
        code = code.replace(before, after)
    lib.write_text(code, encoding="utf8")
    (src / "bin").mkdir(exist_ok=True)
    shutil.copyfile(Path(__file__).with_suffix(".rs"), src / "bin/measure.rs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    prepare(args.checkout, args.work)
