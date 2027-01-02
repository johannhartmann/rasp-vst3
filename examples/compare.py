"""Render a level-matched A/B with two Whisky and Cigars VST3 builds and any dry mono take."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from check_vst import pedalboard_path, render

RATE = 48000


def decode(path):
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(path),
               '-map', '0:a:0', '-vn', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.check_output(command), dtype='<f4').copy()


def measure(signal):
    command = ['ffmpeg', '-hide_banner', '-nostdin', '-f', 'f32le', '-ar', str(RATE),
               '-ac', '1', '-i', '-', '-af', 'loudnorm=print_format=json', '-f', 'null', '-']
    log = subprocess.run(command, input=signal.astype('<f4').tobytes(),
                         stderr=subprocess.PIPE, check=True).stderr.decode()
    result, _ = json.JSONDecoder().raw_decode(log[log.rindex('{'):])
    loudness, peak = float(result['input_i']), float(result['input_tp'])
    if not np.isfinite(loudness) or not np.isfinite(peak):
        raise ValueError('A take needs at least 400 ms of measurable audio for integrated loudness.')
    return loudness, peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path, help='VST3 bundle of the older build')
    parser.add_argument('new', type=Path, help='VST3 bundle of the newer build')
    parser.add_argument('output', type=Path, help='destination mono PCM16 WAV')
    parser.add_argument('takes', nargs='+', type=Path, help='one or more dry audio files in listening order')
    parser.add_argument('--percent', type=int, default=50, choices=range(101), metavar='0..100',
                        help='identical setting for A and B, default 50')
    args = parser.parse_args()
    if args.output.resolve() in {path.resolve() for path in args.takes}:
        parser.error('Output and input paths must differ.')
    old, new = [pedalboard_path(path.resolve()) for path in (args.old, args.new)]
    if old == new:
        parser.error('Pass separate older and newer plug-in builds.')

    segments = []
    max_true_peak = -np.inf
    gap = np.zeros(round(RATE * 0.22), dtype=np.float32)
    group_gap = np.zeros(round(RATE * 0.55), dtype=np.float32)
    total = 0
    for take in args.takes:
        dry = decode(take)
        variants = [('dry', dry), ('old', render(old, dry, RATE, args.percent)),
                    ('new', render(new, dry, RATE, args.percent))]
        if args.percent != 100:
            variants.append(('new 100%', render(new, dry, RATE, 100)))
        dry_lufs, dry_peak = measure(dry)
        for i, (name, variant) in enumerate(variants):
            if len(dry) != len(variant):
                raise ValueError(f'Host returned {len(variant)} samples for {len(dry)} input samples.')
            lufs, peak = (dry_lufs, dry_peak) if i == 0 else measure(variant)
            gain_db = dry_lufs - lufs
            max_true_peak = max(max_true_peak, peak + gain_db)
            pause = group_gap if i == len(variants) - 1 else gap
            segments.extend([variant * (10 ** (gain_db / 20)), pause])
            print(f'{total/RATE:6.2f}s  {take.name}  {name:8}  {lufs:6.2f} LUFS,  match {gain_db:+.2f} dB')
            total += len(variant) + len(pause)
    # One shared headroom correction keeps the dry-to-wet matches intact.
    headroom_db = min(0., -1.0 - max_true_peak)
    output = np.concatenate(segments[:-1]) * 10 ** (headroom_db / 20)
    with wave.open(str(args.output), 'wb') as wav:
        wav.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(np.rint(np.clip(output, -1, 1) * 32767).astype('<i2').tobytes())
    print(f'{len(output)/RATE:.2f} s, shared gain {headroom_db:+.2f} dB')


if __name__ == '__main__':
    main()
