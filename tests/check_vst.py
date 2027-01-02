"""End-to-end VST3 signal tests. Requires numpy, scipy and pedalboard."""
import argparse
import os
import re
import sysconfig
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from scipy.io import wavfile
from scipy.signal import butter, hilbert, resample_poly, sosfilt


def vowel(sample_rate, pitch, seconds=2):
    """Band-limited pulse train with a fixed vowel envelope and known periodicity."""
    t = np.arange(round(seconds * sample_rate)) / sample_rate
    signal = np.zeros_like(t)
    for harmonic in range(1, int(5200 / pitch) + 1):
        f = harmonic * pitch
        envelope = 0.18 + sum(gain / (1 + ((f - centre) / width)**2)
                              for centre, width, gain in [(740, 100, 4), (1170, 130, 3), (2520, 175, 2)])
        signal += envelope * np.cos(2 * np.pi * f * t) / harmonic**0.9
    return (0.32 * signal / np.max(np.abs(signal))).astype('float32')


def pedalboard_path(bundle):
    # Pedalboard 0.9.26 tests existsAsFile() when scanning a Windows VST3.
    # Steinberg's validator checks the complete bundle in a separate CI step.
    if bundle.is_dir() and sysconfig.get_platform().startswith('win'):
        platform_dirs = {'win-amd64': 'x86_64-win', 'win-arm64': 'arm64-win'}
        module = bundle / 'Contents' / platform_dirs[sysconfig.get_platform()] / bundle.name
        if not module.is_file():
            raise FileNotFoundError(f'Missing VST3 module for this Python host: {module}')
        return module
    return bundle


LEGACY = b'__dpf_parameters_begin__\0rasp\00035.0\0__dpf_parameters_end__\0\xfe\0'
# Captured using Pedalboard 0.9.26 with the released 0.2.0 VST3 at 35%.
JUCE = (b'VC2!\xb6\0\0\0<?xml version="1.0" encoding="UTF-8"?> <VST3PluginState><IComponent>'
        b'60.e8EYvY1WvElbg0VYzUlby8kXkcVZt80W.HWXyAG.yTiKv.vWeQFbl8EbgIWXsUFckI2beUlaj80W.3O.'
        b'</IComponent></VST3PluginState>\0')
HOST = None
ARCH = None
VERSION = re.search(r'project\(whisky-and-cigars VERSION ([\d.]+)',
                    (Path(__file__).resolve().parents[1]/'CMakeLists.txt').read_text(encoding='utf-8'))[1]


if not __debug__:
    raise RuntimeError("Signal checks require enabled Python assertions")


def native(bundle, samples, rate, block, events, state=None, reject=False, *, mixed=False, offline=False,
           version=VERSION):
    with tempfile.TemporaryDirectory() as folder:
        d = Path(folder)
        samples.astype('float32').tofile(d/'in')
        (d/'events').write_text(''.join(f'{pos} {i} {v}\n' for pos, i, v in events))
        if state is not None:
            (d/'state').write_bytes(state)
        env = os.environ.copy()
        for key,enabled in (('WHISKY_AND_CIGARS_MIXED_BLOCKS',mixed),('WHISKY_AND_CIGARS_OFFLINE',offline)):
            env.pop(key,None)
            if enabled:
                env[key]='1'
        result = subprocess.run([HOST, bundle, 'in', 'out', str(rate), str(block), 'events',
                                 'state' if state is not None else '-'], cwd=d, env=env, capture_output=True)
        if reject:
            assert result.returncode == 1 and b'invalid state' in result.stderr, result
            return
        assert not result.returncode, result
        data = json.loads((d/'out.json').read_text(encoding='utf8'))
        assert data['layout']==[1, 1]
        assert data['version']==version, data
        assert data['mixed']==int(mixed) and data['offline']==int(offline)
        assert [p['id'] for p in data['parameters']]==list(range(8))
        assert [p['default'] for p in data['parameters']]==[0,.35,0,0,0,0,0,0]
        if ARCH:
            assert Path(data['path']).parent.name == ARCH, data
        assert Path(data['path']).is_relative_to(bundle.resolve()), data
        out = np.fromfile(d/'out', 'float32')
        assert len(out) == len(samples)+data['latency']
        return out[data['latency']:], (d/'out.state').read_bytes(), data


def render(bundle, samples, rate, amount, block=128, modern=None):
    v = [amount] if modern is None else modern
    if HOST:
        return native(bundle, samples, rate, block,
                      [(0,i+1,value) for i,value in enumerate(v if modern is not None else [amount/100])],
                      LEGACY if modern is None else None)[0]
    from pedalboard import load_plugin
    plugin = load_plugin(str(bundle))
    if modern is None:
        plugin.raw_state = JUCE
        plugin.rasp = float(amount)
    else:
        for name,value in zip(('rasp','growl','creaking','rattle','rattle_character','auto'),v):
            plugin.parameters[name].raw_value = float(value)
    return plugin(samples, rate, buffer_size=block).flatten()


def check_queues(bundle, x, rate):
    # Include simultaneous changes, short bypass gestures and multiple points
    # per parameter, including a change on the last sample of a 1024 block.
    frames = [0,17,111,125,260,1023,1024,1065,rate//2,rate//2+300,rate+1523]
    events = [(frame,i+1,((j+2*i)%5)/4 if i!=4 else j%2)
              for j,frame in enumerate(frames) for i in range(6)]
    events.extend([(rate//2+50,7,1),(rate//2+455,7,0)])
    events.sort()
    expected, state, _ = native(bundle,x,rate,32,events)
    for block in (32,127,1024):
        queued, saved, _ = native(bundle,x,rate,-block,events)
        err = np.max(np.abs(expected-queued))
        print(rate, 'queue', block, 'max error', err, flush=True)
        assert err < 1.e-5 and saved==state, (rate,block,err)
    for offline in (False,True):
        alt, saved, info = native(bundle,x,rate,-1024,events,mixed=True,offline=offline)
        err = np.max(np.abs(expected-alt))
        print(rate, 'mixed', 'offline' if offline else 'realtime', 'max error', err, flush=True)
        assert err < 1.e-5 and saved==state and info['latency']>0


def vowel_ripple(samples, rate, band):
    """Relative 30–100 Hz envelope motion in a sustained vowel."""
    filtered = sosfilt(butter(3, band, fs=rate, btype='bandpass', output='sos'), samples)
    envelope = resample_poly(np.abs(hilbert(filtered)), 1000, rate)
    ripple = sosfilt(butter(3, [30, 100], fs=1000, btype='bandpass', output='sos'), envelope)
    # Ignore onset and release, and compare bands independently of gain.
    return np.std(ripple[300:-300]) / np.mean(envelope[300:-300])


def held_note_stats(signal, original):
    """Only for the bundled 167 Hz Ah and its controls at 48 kHz."""
    def windows(y):
        return np.lib.stride_tricks.sliding_window_view(resample_poly(y.astype(float), 1, 4), 600)[::120]

    frames, dry = windows(signal), windows(original)
    longest = run = triple_run = doubled = 0
    for frame in frames:
        ref, search = frame[:340], frame[60:585]
        energy = np.cumsum(np.r_[0., search**2])
        norm = np.sqrt(np.dot(ref, ref) * (energy[340:] - energy[:-340]))
        corr = np.correlate(search, ref) / np.maximum(norm, 1.e-15)
        low = corr[70:101].max() > corr[:23].max() + .02
        doubled += int(low)
        run = run+1 if low else 0
        triple_run = triple_run+1 if corr[136:].max() > corr[:23].max()+.02 else 0
        longest = max(longest, run, triple_run)
    # Estimate the local carrier from the *dry* recording. Measure how much
    # wet power remains near its partials, even when a pitch tracker flips.
    def spectrum(x):
        return abs(np.fft.rfft(x*np.hanning(600), n=2048))**2
    hz = np.fft.rfftfreq(2048, 1/12000)
    band = (hz > 140) & (hz < 195)
    f0 = hz[band][spectrum(dry)[:, band].argmax(axis=1), None]
    power = spectrum(frames)
    lines = (hz > 100) & (abs(hz-np.round(hz/f0)*f0) < 32)
    carrier = (power*lines).sum(axis=1) / np.maximum(power.sum(axis=1), 1.e-16)
    return doubled, len(frames), longest*10, float(np.median(carrier))


def check_lock_controls():
    # A continuous half-rate tremolo must fail, even though its dry
    # harmonics survive. A short catch is allowed (#14).
    x = vowel(48000, 167)
    wobble = .84*np.sin(np.arange(len(x))*np.pi*167/48000)
    assert held_note_stats(x*(1+wobble), x)[2] > 350
    third = .84*np.sin(np.arange(len(x))*2*np.pi*167/(3*48000))
    assert held_note_stats(x*(1+third), x)[2] > 350
    assert held_note_stats(x, x)[2] == 0
    wobble[4800:] = 0
    assert held_note_stats(x*(1+wobble), x)[2] <= 150
    assert held_note_stats(vowel(48000, 83.5), x)[3] < .50


def check_sung_vowel(bundle):
    """Keep the original Ah audible under a substantial, irregular texture."""
    from audio_faults import defects, peak_location

    check_lock_controls()
    rate, dry = wavfile.read(Path(__file__).resolve().parents[1]/'examples/input/ahh.wav')
    assert rate == 48000 and dry.ndim == 1
    for name, controls, floor in [('Rasp', [1], .18), ('Growl', [0,1], .16),
                                  ('Creak', [0,0,1], .05),
                                  ('Melodic', [0,0,0,1], .10), ('Striking', [0,0,0,1,1], .14),
                                  ('Blend', [.58,.41,.68,.43,0,.26], .08)]:
        wet = render(bundle, dry, rate, 0, modern=controls)
        flags = defects(dry, wet, rate)
        for kind in ('click', 'dropout', 'plateau', 'pause', 'overload'):
            assert not flags[kind], (name, kind, flags[kind][:10])
        peak, sample = peak_location(wet)
        assert peak < 0, (name, 'interpolated peak dBTP', peak, sample)
        print(name, 'Ah dBTP', round(peak, 2), 'peak review', len(flags['peak-review']))
        # Discount pure gain so turning down the effect cannot pass this check.
        residual = wet - dry * (np.dot(wet, dry) / np.dot(dry, dry))
        strength = np.linalg.norm(residual) / np.linalg.norm(dry)
        assert strength > floor, (name, 'insufficient texture', strength)

        if name in ('Melodic', 'Striking'):
            # Keep the chatter on upper partials without shaking the lead.
            low = vowel_ripple(wet, rate, [100, 650])
            upper = vowel_ripple(wet, rate, [2000, 3800])
            assert upper > 3 * low, (name, 'excessive low pulsation', low, upper)

        doubled, count, lock_ms, carrier = held_note_stats(wet, dry)
        print(name, 'Ah texture', round(float(strength), 3), 'double-period frames', doubled, '/',
              count, 'longest ms', lock_ms, 'carrier', round(carrier, 3))
        if name in ('Rasp', 'Growl'):
            # Full depth may briefly alternate on consecutive cycles. Fail a
            # sustained lower note or loss of the dry harmonic ladder (#3, #14).
            # Independent of the matched listening decision in #9. A 350 ms
            # run spans more than two 150 ms contacts. Keep at least half the
            # median frame power within 32 Hz of the dry harmonics.
            assert lock_ms <= 350 and carrier >= .50, (name, lock_ms, carrier)
        else:
            assert doubled < .10 * count, (name, 'persistent octave below', doubled)


def check_wide(bundle):
    """Additional checks for the experimental 24 kHz core only (#10, #14)."""
    original_rate, source = wavfile.read(Path(__file__).resolve().parents[1]/'examples/input/ahh.wav')
    for rate in (44100, 48000, 96000):
        x = resample_poly(source, rate, original_rate).astype('f')
        hz = np.fft.rfftfreq(len(x), 1/rate)
        def band(samples, lo, hi):
            power = abs(np.fft.rfft(samples*np.hanning(len(samples))))**2
            return power[(hz >= lo) & (hz < hi)].sum()
        for controls in ([1], [0, 1]):
            delta = render(bundle, x, rate, 0, modern=controls)-x
            below, above = [(band(delta, lo, hi)/band(x, lo, hi))
                            for lo, hi in ((4000, 5000), (5300, 6300))]
            step = db_ratio(above, below)
            image = db_ratio(band(delta, 14500, 20000), band(delta, 100, 10000))
            print(rate, controls, "5 kHz step and image dB", round(step, 1), round(image, 1))
            # The first threshold catches a return to the old 5 kHz cutoff.
            # The second detects strong upsampling images, not all aliasing.
            assert -6 < step < 9 and image < -60, (rate, controls, step, image)
        for pitch in (156, 233):
            dry = vowel(rate, pitch)
            wet = render(bundle, dry, rate, 0, modern=[0, 1])
            body = sosfilt(butter(4, [300, 1200], fs=rate, btype="bandpass", output="sos"), wet)
            envelope = abs(hilbert(body))[rate//4:-rate//4]
            freq = np.fft.rfftfreq(len(envelope), 1/rate)
            spectrum = abs(np.fft.rfft((envelope-envelope.mean())*np.hanning(len(envelope))))
            region = (freq > 30) & (freq < 120)
            peak = freq[region][spectrum[region].argmax()]
            ripple = vowel_ripple(wet, rate, [300, 1200])
            print(rate, pitch, "body modulation", peak, ripple)
            assert 53 <= peak <= 92 and ripple > .10, (rate, pitch, peak, ripple)


def check_modern(bundle):
    for rate in (44100,48000,96000):
        x=vowel(rate,240)
        def run(v,block=127,signal=x):
            return render(bundle,signal,rate,0,block,modern=v)
        assert np.array_equal(run([0,0,0,0,1,1]),x)
        impulse=np.zeros_like(x)
        impulse[0]=1
        assert np.array_equal(run([1]*6,signal=impulse),impulse)
        assert not run([1]*6,signal=impulse*0).any()
        # A peak at -3 dBFS used to overload Growl and Striking. Check
        # reconstruction as well as native samples at all supported test rates.
        hot=x*(10**(-3/20)/np.max(np.abs(x)))
        for v in ([1], [0,1], [0,0,1], [0,0,0,1], [0,0,0,1,1], [1,1,1,1,1,0]):
            loud=run(v, signal=hot)
            assert np.max(np.abs(loud)) <= .951, (rate,v,'sample overload')
            assert np.max(np.abs(resample_poly(loud,4,1))) < 1, (rate,v,'intersample overload')
        # Full-scale and floating-point peaks must survive an inactive effect.
        overs=x*4
        assert np.array_equal(run([0]*6,signal=overs),overs)
        assert np.array_equal(run([1]*6,signal=impulse*1.25),impulse*1.25)
        noise=sosfilt(butter(4,4200,'high',fs=rate,output='sos'),
                      np.random.default_rng(42).normal(0,.08,x.size)).astype('float32')
        for start in [0,rate//2]:
            seq=noise.copy()
            seq[:start]=x[:start]
            delta=run([1]*6,signal=seq)-seq
            tail=slice(start+round(.035*rate) if start else 0,None)
            assert db_ratio(np.sum(delta[tail]**2),np.sum(seq[tail]**2)) < (-40 if start else -45)
        for i in [0,1,2,3]:
            prev=0
            for dose in [.15,.5,1.]:
                controls=[0]*6
                controls[i]=dose
                y=run(controls)
                diff=np.linalg.norm(y-x)
                assert np.isfinite(y).all() and diff>prev+1.e-3, (rate,i,dose,diff)
                prev=diff
        # A sustained periodic input should get one creaky onset. A constant
        # half-rate component under the remaining vowel is a regression.
        transient = run([0,0,1])-x
        assert np.linalg.norm(transient[:rate//4])>.01, 'missing creak attack'
        assert np.max(np.abs(transient[rate//2:]))<1.e-6, 'sustained creaking'
        # A long, steady note must rearm the detector, including low notes
        # where the fast power estimate follows individual glottal pulses.
        for pitch in (120,165,240,450):
            fading=vowel(rate,pitch)
            stop=rate+rate//4
            fading[rate:stop]*=np.linspace(1,.03,stop-rate)
            fading[stop:]*=.03
            creak=run([0,0,1],signal=fading)-fading
            assert np.max(np.abs(creak[rate//2:rate])) < 1.e-6
            assert np.linalg.norm(creak[rate:stop]) > .12*np.linalg.norm(fading[rate:stop]), (
                rate,pitch,'missing creak release')
            assert np.max(np.abs(creak[rate+rate//2:])) < 1.e-6
        assert np.linalg.norm(run([0,0,0,1,1])-run([0,0,0,1,0]))>.01
        assert np.linalg.norm(run([1,1,0,0,0,1])-run([1,1]))>.01
        # Rattle character and phrase control must never activate a muted branch.
        for v in ([.7,0,0,0],[0,.7,0,0],[0,0,.7,0]):
            assert np.array_equal(run(v+[1]),run(v+[0]))
        for v in ([0,0,.75,0],[0,0,0,.75],[0,0,0,.75,1]):
            values = list(v)+[0]*(5-len(v))
            assert np.array_equal(run(values+[1]),run(values+[0]))
        for dose in (.15,.5,1.):
            combo = run([dose,dose,dose,dose,1,dose])
            assert np.isfinite(combo).all() and np.linalg.norm(combo-x)>.01
        for controls in ([1,0],[0,1],[1,1],[1]*6):
            wet=run(controls)
            for block in (32,1024):
                assert np.max(np.abs(wet-run(controls,block))) < 1.e-5
            for pitch in (120,240,450):
                original=vowel(rate,pitch)
                section=slice(rate//2,rate*3//2)
                spectrum=lambda z: np.abs(np.fft.rfft(z[section]*np.hanning(rate)))**2
                change=run(controls,signal=original)
                ref=spectrum(original)
                final=spectrum(change)
                delta=spectrum(change-original)
                hz=np.arange(35,2800)
                offset=np.abs((hz+pitch/2)%pitch-pitch/2)
                motion=db_ratio(delta[hz[(offset>=32)&(offset<=95)]].sum(),ref.sum())
                melody=db_ratio(final[pitch],ref[pitch])
                print(rate,pitch,controls,'melody / sidebands dB',round(melody,1),round(motion,1))
                assert -7 < melody < 7 and -42 < motion < 2
        if HOST:
            check_queues(bundle,x,rate)
            passed,state,_=native(bundle,x,rate,127,[(0,1,1),(0,7,1)])
            assert np.array_equal(passed,x) and b'dpf_bypass' in state
            assert np.array_equal(native(bundle,x,rate,64,[],state)[0],x)
            toggled=native(bundle,x,rate,32,[(0,1,1),(rate//2,7,1),(rate,7,0)])[0]
            assert np.array_equal(toggled[rate*3//4:rate-1024],x[rate*3//4:rate-1024])
            assert np.linalg.norm(toggled[-rate//2:]-x[-rate//2:])>.1
            events=[(j*1201,i+1,((j+2*i)%5)/4 if i!=4 else j%2)
                    for j in range(50) for i in range(6)]
            a,state,data=native(bundle,x,rate,32,events)
            if rate==48000:
                again,saved,_=native(bundle,x,rate,32,events)
                assert np.array_equal(a,again) and saved==state, "reload mismatch"
                dense=[(j,i,((i+j)%2)) for j in range(1024) for i in range(1,8)]
                one=native(bundle,x[:4096],rate,-1,dense)
                many=native(bundle,x[:4096],rate,-1024,dense)
                assert np.array_equal(one[0],many[0]) and one[1]==many[1]
            print(data,flush=True)
            assert np.max(np.abs(a-native(bundle,x,rate,1024,events)[0]))<1.e-5
            assert b'independent-1' in state
            b,restored,_=native(bundle,x,rate,127,[],state)
            assert restored==state
            assert np.array_equal(b,native(bundle,x,rate,127,[(0,i,v) for _,i,v in events[-6:]])[0])
            old,converted,_=native(bundle,x,rate,32,[],LEGACY)
            assert b'legacy-02' in converted and np.array_equal(old,native(bundle,x,rate,32,[],converted)[0])
            for bad in [LEGACY[:-2],LEGACY.replace(b'35.0',b'nan'),state[:47],state.replace(b'independent-1',b'unknown')]:
                native(bundle,x,rate,32,[],bad,reject=True)


def db_ratio(value, reference):
    return float(10 * np.log10(value / reference)) if value > 0 else -np.inf


def band_measure(samples, rate, pitch):
    # Middle one second. Measure groups of narrow frequency bands centred
    # on thirds of F0, excluding the existing integer harmonics.
    segment = samples[rate // 2:rate // 2 + rate]
    spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment))))**2
    energy = [0., 0.]
    for third in range(1, int(3 * 2800 / pitch)):
        centre = round(third * pitch / 3)
        energy[int(third % 3 != 0)] += spectrum[max(0, centre-4):centre+5].sum()
    return db_ratio(energy[1], energy[0])


def mid_texture(dry, wet, rate, pitch):
    # One second from the stationary portion gives 1 Hz FFT bins.
    segment = slice(rate // 2, rate // 2 + rate)
    window = np.hanning(rate)
    delta = (wet[segment] - dry[segment]) * window
    reference = np.abs(np.fft.rfft(dry[segment] * window))**2
    changed = np.abs(np.fft.rfft(delta))**2
    frequency = np.arange(len(changed))
    below_limit = (frequency >= 35) & (frequency <= 2800)

    def band_power(centres):
        return sum(changed[round(f) - 4:round(f) + 5].sum() for f in centres)

    halves = np.arange(pitch / 2, 2800 - pitch / 8 - 4, pitch)
    side = (band_power(halves - pitch / 8) + band_power(halves + pitch / 8)) / 2
    prominence = db_ratio(band_power(halves), max(side, 1.e-30))

    # Exclude narrow bands around integer and half-integer harmonics. A fixed
    # EQ or an alternating gain on an otherwise clean vowel cannot supply
    # enough energy in the remaining bins. These are fixture-specific targets.
    grid_step = pitch / 2
    distance = np.abs((frequency + grid_step / 2) % grid_step - grid_step / 2)
    texture = changed[below_limit & (distance > 10)].sum()
    return prominence, db_ratio(texture, reference[below_limit].sum())


def check(bundle):
    block = 128
    for rate in [44100, 48000, 96000]:
        for pitch in [120, 240, 450]:
            dry = vowel(rate, pitch)
            bypass = render(bundle, dry, rate, 0, block)
            assert np.array_equal(bypass, dry), f'Dry null failed at {rate} Hz'
            texture_levels = []
            for knob in [35, 50]:
                wet = render(bundle, dry, rate, knob, block)
                assert np.isfinite(wet).all()
                prominence, texture = mid_texture(dry, wet, rate, pitch)
                print(f'{rate:5} Hz | input {pitch:3} Hz | {knob}%: half-grid prominence '
                      f'{prominence:5.1f} dB, off-grid change/input {texture:5.1f} dB')
                assert prominence <= 6, (rate, pitch, knob, 'stable suboctave', prominence)
                assert texture >= -30, (rate, pitch, knob, 'insufficient irregular change', texture)
                texture_levels.append(texture)
            assert texture_levels[1] > texture_levels[0] + 1, (rate, pitch, 'rasp control response', texture_levels)
            outputs = [render(bundle, dry, rate, knob, block) for knob in [40, 100]]
            assert all(np.isfinite(y).all() for y in outputs)
            mid, high = [band_measure(y, rate, pitch) for y in outputs]
            # Threshold for detecting a secondary pulse family in this fixture.
            # This is not a perceptual threshold for vocal growl.
            assert high > -38 and high > mid + 3, (rate, pitch, mid, high)
            print(f'{rate:5} Hz | input {pitch:3} Hz | noninteger third partials, '
                  f'relative to integer harmonics: {mid:6.1f} dB at 40%, {high:6.1f} dB at 100%')
        silence = np.zeros(rate, dtype=np.float32)
        impulse = silence.copy()
        impulse[rate // 3] = 0.3
        rng = np.random.default_rng(2026)
        fricative = sosfilt(butter(4, 4200, btype='highpass', fs=rate, output='sos'),
                            rng.normal(0, 0.08, size=rate)).astype('float32')
        # A fricative after a held vowel catches stale voicing decisions.
        sequence = np.concatenate([vowel(rate, 180, seconds=0.5), fricative, silence])
        noise_region = slice(rate // 2 + round(rate * 0.035), 3 * rate // 2)
        for knob in [50, 100]:
            assert np.array_equal(render(bundle, silence, rate, knob), silence)
            assert np.max(np.abs(render(bundle, impulse, rate, knob) - impulse)) < 1.e-6
            noise_out = render(bundle, fricative, rate, knob)
            noise_diff = db_ratio(np.sum((noise_out-fricative)**2), np.sum(fricative**2))
            assert noise_diff < -45, (rate, knob, noise_diff)
            seq_out = render(bundle, sequence, rate, knob)
            error = seq_out[noise_region] - sequence[noise_region]
            tail_db = db_ratio(np.sum(error**2), np.sum(sequence[noise_region]**2))
            assert tail_db < -40, (rate, knob, tail_db)
            assert np.max(np.abs(seq_out[-rate // 4:])) < 1.e-7
            print(f'{rate:5} Hz | {knob}% difference/input: isolated fricative {noise_diff:.1f} dB, '
                  f'fricative after a voiced vowel (from 35 ms): {tail_db:.1f} dB')
    probe = vowel(48000, 240)
    for knob in [35, 50, 100]:
        out_a = render(bundle, probe, 48000, knob, 32)
        out_b = render(bundle, probe, 48000, knob, 1024)
        assert np.max(np.abs(out_a - out_b)) < 1e-5, f'Block-size dependence at {knob}%'



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path, help='Path to a VST3 bundle built for this computer')
    parser.add_argument('--host',type=Path)
    parser.add_argument('--arch')
    parser.add_argument('--vocal-model', action='store_true', help='Check wide-band response and Growl rate')
    args=parser.parse_args()
    HOST=args.host.resolve() if args.host else None
    ARCH=args.arch
    plugin_path=args.bundle.resolve() if HOST else pedalboard_path(args.bundle.resolve())
    print(f'Rendering through {plugin_path}', flush=True)
    check_sung_vowel(plugin_path)
    if args.vocal_model:
        check_wide(plugin_path)
    check_modern(plugin_path)
    check(plugin_path)
