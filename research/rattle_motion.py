"""Rattle study. Only the input vocal supplies audio. Controls run offline."""
import numpy as np
from scipy import ndimage
from vocal_motion import low, rms, SR
from cvt_experiments import smoothstep


def resonate(x, freq, width):
    """Mix down, low-pass the complex envelope, mix back with continuous phase."""
    carrier = np.exp(2j*np.pi/SR*np.cumsum(freq))
    return 2*(low(x*carrier.conj(),width)*carrier).real


def render(x, controls, confidence, seed=613):
    rng = np.random.default_rng(seed)
    n = np.arange(len(x))
    def motion(step):
        knots = np.arange(0,len(n)+step,step)
        return np.interp(n,knots,rng.uniform(-1,1,len(knots)))
    w = np.interp(n,np.arange(len(controls))*48,controls)
    env = rms(x,15)
    ref = max(1e-8,np.percentile(env,95))
    local = env+.035*ref
    body = low(x,5700,4)
    present = rms(body-low(body,790),10)/local
    gate = smoothstep((env/ref-.05)/.33)*smoothstep((w-.02)/.65)
    # Isolate a single connected passage in the envelope for each vowel.
    mask = w[::48]>.065
    time = np.arange(len(mask))
    age = time-np.maximum.accumulate(np.where(mask,0,time))
    left = np.minimum.accumulate(np.where(mask,len(mask),time)[::-1])[::-1]-time
    length = np.interp(n,time*48,ndimage.gaussian_filter1d((age+left)*.001,32))
    rise = np.interp(n,time*48,ndimage.gaussian_filter1d(smoothstep((age-50)/550),16))
    speed = (9.3-4.1*rise)*(1+.24*motion(8700)+.08*motion(2900))
    ph = np.cumsum(2*np.pi*speed/SR)
    beat = smoothstep((np.cos(ph)+.39*np.sin(ph*2)+.42)/1.28)
    grain = motion(440)
    cycles = np.cumsum(2*np.pi*(73+16*motion(4900)+12*grain+5*motion(160))/SR)
    pulse = np.cos(cycles)+.4*np.cos(2*cycles+.35)+.12*np.cos(3*cycles)
    grain2 = motion(43)
    # Source-derived turbulence, with low-order saturation and time perturbation.
    warp = 1.7*grain2+2.6*grain+4*np.sin(cycles)
    rough = np.interp(n-warp,n,body)
    excite = local*np.tanh((2.3*rough+.7*body)/local)*(.87+.68*pulse+.22*grain2)
    mid = resonate(excite,960+353*rise+116*beat+45*grain,245)
    high = resonate(excite,2470+632*rise+168*beat+93*grain,354)
    def norm(z):
        return z*local/(rms(z,12)+.035*local)
    mid,high = norm(mid), norm(high)
    edge = norm(low(excite,6400)-low(excite,1250))
    force = .43+.57*smoothstep((present-.05)/.39)
    intensity = np.clip(low(gate*force,6),0,1)*smoothstep(w/.09)*smoothstep(confidence/.32)
    mix = (.21+.79*rise)*(.35+.65*smoothstep((length-.20)/.61))
    core = body-low(body,700)
    # Emphasise slow grouping only after the faster roughness has arrived.
    grain_level = .88+.23*motion(6500)
    accent = (beat-.43)*rise*grain_level
    rough_edge = .35*core*(pulse+.54*grain)+.22*(excite-rough)
    onset = intensity*(.76-.38*rise)*rough_edge
    # Keep the singer's formant balance. On a closed or airy vowel only
    # reinforce the upper bands that are actually present in the input.
    mid_ratio = rms(low(body,2100)-low(body,990),9)/local
    high_ratio = rms(body-low(body,2200),9)/local
    mid *= .12+.88*smoothstep((mid_ratio-.04)/.32)
    high *= .09+.91*smoothstep((high_ratio-.025)/.23)
    core_motion = core*(.46*pulse+.29*grain+.5*accent)
    strong = (.61+.93*accent)*mid+(.29+.15*accent)*high+.10*edge+.48*core_motion
    melodic = (.47+.67*accent)*mid+(.24+.15*accent)*high+.07*edge+.37*rough_edge+.42*core_motion
    # Keep lower registers centred on the sung note even in long passages.
    bottom = rms(low(body,260,4),9)/local
    protect = 1.-.44*smoothstep((bottom-.08)/.25)
    return dict(melodisch=x+protect*(intensity*mix*(melodic-.17*body)+onset),
                markant=x+np.sqrt(protect)*(intensity*mix*(strong-.33*body)+onset))
