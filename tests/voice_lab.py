"""Local listening bench for dry Omnivocal prints and the native VST3 test host."""
import argparse
import base64
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import json
from pathlib import Path
import webbrowser

import numpy as np
import parselmouth
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import resample_poly

import check_vst as vst


ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "local/omnivocal"
RATE = 48000
NAMES = ["Rasp", "Growl", "Creaking", "Rattle", "Character", "Auto"]
METER = pyln.Meter(RATE)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(values):
    if (len(values) != 6 or any(type(v) is not int or not 0 <= v <= 100 for v in values)
            or values[4] not in (0, 100)):
        raise ValueError("Use six integer percentages. Character must be 0 or 100.")
    return tuple(values)


def measure(samples):
    if not np.isfinite(samples).all() or np.max(abs(samples)) < 1e-6:
        raise ValueError("Invalid or silent render")
    mono = samples.astype(float)
    pitch = parselmouth.Sound(mono, sampling_frequency=RATE).to_pitch(
        time_step=.01, pitch_floor=77, pitch_ceiling=500)
    level = METER.integrated_loudness(mono)
    if not np.isfinite(level):
        raise ValueError("No measurable loudness")
    peak = 20 * np.log10(np.max(abs(resample_poly(mono, 4, 1))))
    return mono, level, peak, pitch.selected_array["frequency"]


def render_samples(bundle, source, values, version):
    events = [(0, i, v / 100) for i, v in enumerate(values, 1)]
    samples, _, meta = vst.native(bundle, source, RATE, 128, events, version=version)
    return samples, meta


def render(bundle, source, values, version):
    samples, meta = render_samples(bundle, source, values, version)
    return measure(samples), meta


@lru_cache(maxsize=24)
def reference(voice, values):
    return render(LAB / manifest.get("bundle", "throat-riot.vst3"), dry[voice][0], values, manifest["reference"])


def prepare(bundle, host, version=vst.VERSION):
    global manifest, dry, presets, current, current_version
    current_version = version
    current = bundle.resolve()
    vst.HOST = host.resolve()
    manifest = json.loads((LAB / "manifest.json").read_text(encoding="utf-8"))
    for name, checksum in manifest["files"].items():
        if digest(LAB / name) != checksum:
            raise ValueError(f"Changed reference file: {name}")
    dry, presets = {}, {}
    for i, voice in enumerate(manifest["voices"]):
        samples, sr = sf.read(LAB / f"{voice}.wav")
        if sr != RATE or samples.shape != (9 * RATE,):
            raise ValueError(f"Expected nine seconds of 48 kHz mono for {voice}")
        dry[voice] = measure(samples)
        if not np.any(dry[voice][3]):
            raise ValueError(f"No voiced frames in {voice}")
        presets[voice] = {}
        for case, record in manifest["cubase"].items():
            values = record["params"]
            if values is not None:
                presets[voice][case] = validate(values[i] if isinstance(values[0], list) else values)
    reference.cache_clear()


def run(voice, values):
    if voice not in dry:
        raise ValueError("Unknown voice")
    values = validate(values)
    baseline, old = reference(voice, values)
    candidate, new = render(current, dry[voice][0], values, current_version)
    clips = {"Dry": dry[voice], "Baseline": baseline, "Current": candidate}
    key = next((k for k, v in presets[voice].items() if v == values), None)
    if key:
        i = manifest["voices"].index(voice)
        data, sr = sf.read(LAB / f"{key}.wav", start=i * 9 * RATE, frames=9 * RATE)
        if sr != RATE or data.shape != (9 * RATE, 2):
            raise ValueError("Unexpected Cubase print format")
        clips["Cubase"] = measure(data.mean(axis=1))

    diff = candidate[0] - baseline[0]
    rms = np.linalg.norm(diff) / np.linalg.norm(baseline[0])
    report = dict(voice=voice, preset=key, controls=dict(zip(NAMES, values)),
                  source=manifest["files"][voice + ".wav"], rate=RATE, block=128,
                  versions=[old["version"], new["version"]],
                  hashes=[digest(Path(m["path"])) for m in (old, new)],
                  latency=[old["latency"], new["latency"]],
                  cubase=manifest["cubase"][key]["revision"] if key else None,
                  changed=int(np.count_nonzero(diff)), max_abs=float(np.max(abs(diff))),
                  residual_db=round(float(20*np.log10(rms)), 2) if rms else None, clips={})

    target = min(-23., min(level - peak - 1.5 for _, level, peak, _ in clips.values()))
    out = {}
    f0 = dry[voice][3]
    voiced = f0 > 0
    for name, (signal, level, peak, freq) in clips.items():
        gain = target - level
        cents = 1200 * np.log2(np.maximum(freq, 1) / np.maximum(f0, 1))
        flagged = voiced & ((np.abs(cents) > 50) | (freq == 0))
        report["clips"][name] = dict(
            lufs=round(float(level), 2), gain=round(float(gain), 2),
            peak=round(float(peak), 2), matched=round(float(target), 2),
            within=round(float(100*(1-flagged.sum()/voiced.sum())), 2),
            flags=np.flatnonzero(flagged).tolist())
        out[name] = signal * 10**(gain/20)
    return report, out, candidate[0]


def batch(args):
    folder = args.out or ROOT / "build/voice-lab" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    results = []
    for voice in ([args.voice] if args.voice else dry):
        cases = presets[voice]
        if args.controls:
            cases = {"custom": args.controls}
        elif args.case:
            cases = {k: cases[k] for k in args.case}
        for key, values in cases.items():
            report, clips, raw = run(voice, values)
            dest = folder / voice / key
            dest.mkdir(parents=True)
            sf.write(dest / "raw.wav", raw, RATE, subtype="FLOAT")
            for name, audio in clips.items():
                sf.write(dest / (name + ".wav"), audio, RATE, subtype="PCM_24")
            results.append(report)
            print(voice, key, report["changed"], "changed samples,",
                  report["clips"]["Current"]["within"], "% pitch within 50 cents", flush=True)
    (folder / "report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    if args.check and any(r["changed"] or len(set(r["latency"])) != 1 for r in results):
        raise SystemExit("Audio or latency differs from the frozen native reference.")


class Handler(BaseHTTPRequestHandler):
    def send(self, value, code=200):
        html = isinstance(value, bytes)
        body = value if html else json.dumps(value, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8" if html else "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        if self.path == "/":
            return self.send(Path(__file__).with_suffix(".html").read_bytes())
        if self.path == "/config":
            return self.send(dict(app="whisky-and-cigars-voice-lab", presets=presets,
                                  controls=NAMES, version=manifest["reference"]))
        self.send_error(404)

    def do_POST(self):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        if (self.path == "/stop" and "Origin" not in self.headers
                and self.headers.get("X-Voice-Lab") == "stop"):
            self.server.stopping = True
            return self.send({"stopping": True})
        if (self.path != "/render" or self.headers.get("Origin") != self.server.url
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 1024:
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(n))
            report, clips, _ = run(request["voice"], request["controls"])
            report["audio"] = {}
            for name, samples in clips.items():
                data = BytesIO()
                sf.write(data, samples, RATE, format="WAV", subtype="PCM_24")
                report["audio"][name] = base64.b64encode(data.getvalue()).decode("ascii")
        except (ValueError, KeyError, TypeError) as error:
            return self.send({"error": str(error)}, 400)
        except Exception as error:
            return self.send({"error": f"Render failed. {str(error)[:250]}"}, 500)
        self.send(report)


def existing(port, stop):
    client = HTTPConnection("127.0.0.1", port, timeout=8)
    try:
        client.request("GET", "/config")
        if json.load(client.getresponse()).get("app") != "whisky-and-cigars-voice-lab":
            raise SystemExit("Port belongs to a different application.")
        if stop:
            client.request("POST", "/stop", headers={"X-Voice-Lab": "stop"})
            if client.getresponse().status != 200:
                raise SystemExit("Could not stop the lab.")
        else:
            webbrowser.open(f"http://127.0.0.1:{port}")
        return True
    except ConnectionRefusedError:
        return False
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=ROOT / "build/win/bin/whisky-and-cigars.vst3")
    parser.add_argument("--host", type=Path, default=LAB / "whisky-and-cigars-host.exe")
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--version", default=vst.VERSION, help="Expected version of an archived candidate bundle")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--batch", action="store_true")
    parser.add_argument("--check", action="store_true", help="Require unchanged samples and latency")
    parser.add_argument("--out", type=Path, help="New batch directory")
    parser.add_argument("--voice", choices=["Reeve", "Sophie"])
    cases = parser.add_mutually_exclusive_group()
    cases.add_argument("--case", action="append", help="Run only this preset. Repeat to combine.")
    cases.add_argument("--controls", type=int, nargs=6, metavar=tuple(NAMES))
    args = parser.parse_args()
    if args.controls:
        try:
            validate(args.controls)
        except ValueError as error:
            parser.error(str(error))
    if (args.stop or args.open) and existing(args.port, args.stop):
        return
    if args.stop:
        return
    if not (LAB / "manifest.json").exists():
        parser.error("Missing local Omnivocal fixtures. See docs/voice-lab.md.")
    prepare(args.bundle, args.host, args.version)
    if args.case and not set(args.case) <= set(presets["Reeve"]):
        parser.error("Use " + ", ".join(presets["Reeve"]))
    if args.batch or args.check or args.out or args.voice or args.case or args.controls:
        return batch(args)
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.address = f"127.0.0.1:{server.server_port}"
        server.url = "http://" + server.address
        server.stopping = False
        print(server.url, flush=True)
        if args.open:
            webbrowser.open(server.url)
        try:
            while not server.stopping:
                server.handle_request()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
