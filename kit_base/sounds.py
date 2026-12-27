"""SONS NATURELS procéduraux (aucun fichier audio, aucun téléchargement) : bruitages d'actions et ambiances.

Utilisé par assemble.py. Dans timing.json :
  "sfx": [[type, instant], …]          bruitages ponctuels (marteau, scie, eau, pas, métal…) — voir KINDS
  "amb": [[type, début, fin], …]       ambiances continues sous la voix (oiseaux, vent, pluie…) — voir BEDS
"""
import numpy as np

SR = 48000
RNG = np.random.default_rng(21)
BED_DB = 26.0          # niveau des ambiances sous la voix (dB) : présentes sans gêner

OLD_KINDS = {"whoosh", "beep", "click", "lock", "tap", "radio", "pulse", "packet", "rise", "mlo", "chime"}


# ---------- briques ----------
def tt(d):
    return np.arange(max(1, int(d * SR))) / SR


def env(n, attack=0.005, release=0.05):
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a:
        e[:a] *= np.linspace(0, 1, a)
    if r:
        e[n - r:] *= np.linspace(1, 0, r)
    return e


def bandnoise(d, lo, hi):
    n = max(2, int(d * SR))
    spec = np.fft.rfft(RNG.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4) / (1 + (f / hi) ** 4)
    x = np.fft.irfft(spec, n)
    return x / (np.abs(x).max() + 1e-9)


def put(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = max(0, -i)
    sig = sig[j:j + len(buf) - max(i, 0)]
    buf[max(i, 0):max(i, 0) + len(sig)] += sig


def tone(f, d, decay):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * decay)


def ring(freqs, amps, decays, d):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in zip(freqs, amps, decays))


# ---------- bruitages ponctuels ----------
def hit_metal():
    t = tt(0.25)
    return tone(1500, 0.25, 55) * 0.3 + tone(2900, 0.25, 70) * 0.25 + bandnoise(0.25, 1500, 8000) * np.exp(-t * 130) * 0.7 + tone(320, 0.25, 60) * 0.5


def hit_wood():
    t = tt(0.22)
    f = RNG.uniform(230, 330)
    return tone(f, 0.22, 48) * 0.9 + tone(f * 2.4, 0.22, 80) * 0.3 + bandnoise(0.22, 700, 4500) * np.exp(-t * 110) * 0.6


def hammer():
    x = np.zeros(int(0.9 * SR))
    for k in range(3):
        put(x, hit_metal() * (0.8 + 0.2 * RNG.random()), 0.0 + k * 0.23 + RNG.uniform(-0.015, 0.015))
    return x


def knock():
    x = np.zeros(int(0.5 * SR))
    for k in range(2):
        put(x, hit_wood(), k * 0.16)
    return x


def saw():
    d = 1.5
    t = tt(d)
    stroke = np.abs(np.sin(np.pi * 2.6 * t)) ** 0.6
    teeth = 0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 190 * t))
    return bandnoise(d, 900, 6000) * stroke * teeth * env(len(t), 0.05, 0.2)


def drill():
    d = 1.0
    n = int(d * SR)
    t = tt(d)
    f = np.where(t < 0.25, 150 + 560 * t, 290) + 12 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)
    return (x * 0.5 + bandnoise(d, 2500, 9000) * 0.35)[:n] * env(n, 0.04, 0.18)


def ratchet():
    x = np.zeros(int(0.8 * SR))
    for k in range(8):
        c = bandnoise(0.03, 1200, 7000) * np.exp(-tt(0.03) * 150) + tone(1700 + 80 * k, 0.03, 140) * 0.5
        put(x, c, k * (0.075 - 0.003 * k))
    return x


def splash():
    d = 1.0
    t = tt(d)
    x = bandnoise(d, 400, 7500) * np.exp(-t * 4.5) * env(len(t), 0.004, 0.1)
    for _ in range(6):
        b = RNG.uniform(0.05, 0.6)
        f0 = RNG.uniform(500, 1100)
        tb = tt(0.12)
        put(x, np.sin(2 * np.pi * (f0 * tb + 5000 * tb ** 2)) * np.exp(-tb * 35) * 0.35, b)
    return x


def pour():
    d = 1.8
    t = tt(d)
    x = bandnoise(d, 600, 5500) * (0.75 + 0.25 * bandnoise(d, 4, 16)) * env(len(t), 0.2, 0.45)
    for _ in range(10):
        tb = tt(0.1)
        put(x, np.sin(2 * np.pi * (RNG.uniform(600, 1200) * tb + 6000 * tb ** 2)) * np.exp(-tb * 40) * 0.25, RNG.uniform(0.15, d - 0.3))
    return x * 0.8


def drip():
    d = 0.5
    t = tt(d)
    x = np.sin(2 * np.pi * (1100 * t + 5200 * t ** 2 * np.exp(-t * 8))) * np.exp(-t * 26)
    put(x, np.sin(2 * np.pi * (700 * tt(0.2) + 3000 * tt(0.2) ** 2)) * np.exp(-tt(0.2) * 30) * 0.3, 0.12)
    return x * 0.8


def bubbles():
    d = 1.3
    x = np.zeros(int(d * SR))
    for k in range(7):
        tb = tt(0.1)
        put(x, np.sin(2 * np.pi * (RNG.uniform(400, 900) * tb + 4500 * tb ** 2)) * np.exp(-tb * 38) * RNG.uniform(0.3, 0.7), k * 0.15 + RNG.uniform(0, 0.08))
    return x


def clank():
    d = 1.0
    t = tt(d)
    return ring([520, 1180, 1870, 2760, 3930], [1, .7, .5, .35, .2], [8, 11, 16, 22, 30], d) * 0.6 + bandnoise(d, 800, 7000) * np.exp(-t * 90) * 0.5


def clink():
    return ring([1900, 3100, 4700], [1, .6, .35], [22, 32, 48], 0.5) * 0.7


def thud():
    t = tt(0.45)
    return tone(68, 0.45, 15) + 0.45 * bandnoise(0.45, 60, 500) * np.exp(-t * 22)


def step():
    x = np.zeros(int(0.35 * SR))
    c = bandnoise(0.16, 300, 3800) * np.exp(-tt(0.16) * 28) * RNG.uniform(0.7, 1.0)
    put(x, c, 0.0)
    put(x, tone(95, 0.2, 38) * 0.7, 0.0)
    return x


def steps():
    x = np.zeros(int(2.1 * SR))
    for k in range(4):
        put(x, step() * RNG.uniform(0.75, 1.0), k * 0.5 + RNG.uniform(-0.03, 0.03))
    return x


def dig():
    d = 0.8
    t = tt(d)
    gate = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 70 * t) + 0.3 * RNG.standard_normal(len(t)))
    x = bandnoise(d, 350, 3200) * gate * np.sin(np.pi * np.minimum(t / 0.5, 1) * 0.999) * (t < 0.5)
    put(x, thud() * 0.5, 0.52)
    return x


def creak():
    d = 1.1
    t = tt(d)
    f = 340 - 130 * (t / d) + 22 * np.sin(2 * np.pi * 7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 7))
    return x * (0.55 + 0.45 * np.sin(2 * np.pi * 13 * t)) * env(len(t), 0.1, 0.25) * 0.5


def door():
    x = thud() * 0.9
    put(x, bandnoise(0.05, 1500, 7000) * np.exp(-tt(0.05) * 100) * 0.5 + tone(1800, 0.05, 40) * 0.3, 0.06)
    return x


def valve():
    d = 0.55
    t = tt(d)
    f = 520 + 160 * t / d
    sq = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 * env(len(t), 0.03, 0.12)
    sq[: int(d * SR)] += bandnoise(d, 1500, 7000) * 0.12 * env(len(t), 0.05, 0.15)
    put(sq, tone(1700, 0.1, 80) * 0.5, d - 0.08)
    return sq


def motor():
    d = 2.2
    n = int(d * SR)
    t = tt(d)
    f = np.where(t < 0.7, 35 + 95 * (t / 0.7) ** 0.7, 130) + 1.5 * np.sin(2 * np.pi * 5 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.28 * np.sin(3 * ph)
    return (x * 0.5 + bandnoise(d, 150, 1800) * 0.25)[:n] * env(n, 0.15, 0.7)


def rustle():
    d = 1.0
    t = tt(d)
    am = np.clip(bandnoise(d, 6, 22), 0, None) ** 0.8
    return bandnoise(d, 2200, 9500) * am * np.sin(np.pi * t / d) ** 1.3


def snap():
    d = 0.14
    t = tt(d)
    return bandnoise(d, 1500, 9000) * np.exp(-t * 60) + tone(2200, d, 120) * 0.4


def gust():
    d = 2.4
    t = tt(d)
    return (bandnoise(d, 80, 1100) * 0.9 + bandnoise(d, 700, 3500) * 0.25) * np.sin(np.pi * t / d) ** 2


def thunder():
    d = 4.0
    t = tt(d)
    x = bandnoise(d, 28, 170) * np.exp(-t * 0.85) * env(len(t), 0.35, 1.2)
    for b in (0.0, 0.7, 1.5):
        put(x, bandnoise(0.8, 30, 220) * np.exp(-tt(0.8) * 3.0) * 0.6, b)
    return x


def chirps(syl=None):
    """un chant d'oiseau : quelques syllabes qui montent ou descendent."""
    n = syl or int(RNG.integers(2, 6))
    f0 = RNG.uniform(2300, 5200)
    out = np.zeros(int(0.9 * SR))
    pos = 0.0
    rising = RNG.random() > 0.5
    for _ in range(n):
        d = RNG.uniform(0.05, 0.11)
        tb = tt(d)
        k = tb / d
        f = f0 * (1 + (0.35 if rising else -0.3) * k) * (1 + 0.04 * np.sin(2 * np.pi * 30 * tb))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * k) ** 1.5
        put(out, s * 0.9, pos)
        pos += d + RNG.uniform(0.03, 0.09)
        if RNG.random() > 0.6:
            f0 *= RNG.uniform(0.85, 1.2)
    return out


def bird():
    return chirps() * 0.8


KINDS = {  # nom: (fonction, gain, décalage s)
    "hammer": (hammer, 0.9, 0.0), "hit": (hit_metal, 0.8, 0.0), "knock": (knock, 0.85, 0.0), "saw": (saw, 0.6, 0.0),
    "drill": (drill, 0.4, 0.0), "ratchet": (ratchet, 0.6, 0.0), "splash": (splash, 0.8, 0.0), "pour": (pour, 0.65, 0.0),
    "drip": (drip, 0.8, 0.0), "bubbles": (bubbles, 0.6, 0.0), "clank": (clank, 0.7, 0.0), "clink": (clink, 0.6, 0.0),
    "thud": (thud, 0.9, 0.0), "step": (step, 0.8, 0.0), "steps": (steps, 0.7, 0.0), "dig": (dig, 0.75, 0.0),
    "creak": (creak, 0.5, 0.0), "door": (door, 0.8, 0.0), "valve": (valve, 0.65, 0.0), "motor": (motor, 0.42, 0.0),
    "rustle": (rustle, 0.9, 0.0), "snap": (snap, 0.7, 0.0), "gust": (gust, 0.5, -0.4), "thunder": (thunder, 0.8, 0.0),
    "bird": (bird, 0.5, 0.0),
}


# ---------- ambiances continues ----------
def _stereo(x, pan=0.0):
    return np.stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)], axis=1)


def _chunks(fn, d):
    """bruit continu de n'importe quelle durée : segments tirés au hasard, enchaînés en fondu."""
    chunk, xf = 12.0, 1.5
    if d <= chunk:
        return fn(d)
    n = int(d * SR)
    out = np.zeros(n)
    pos = 0.0
    while pos < d:
        seg = fn(chunk)
        m = len(seg)
        f = int(xf * SR)
        if pos > 0:
            seg[:f] *= np.sin(np.linspace(0, np.pi / 2, f))
        if pos + chunk < d:
            seg[m - f:] *= np.cos(np.linspace(0, np.pi / 2, f))
        put(out, seg, pos)
        pos += chunk - xf
    return out


def _wind(d):
    def gen(dd):
        t = tt(dd)
        lfo = 0.55 + 0.45 * (0.5 * np.sin(2 * np.pi * 0.13 * t + RNG.uniform(0, 6)) + 0.5 * np.sin(2 * np.pi * 0.31 * t + RNG.uniform(0, 6)))
        return (bandnoise(dd, 60, 520) * 0.9 + bandnoise(dd, 350, 2200) * 0.3) * lfo
    return _stereo(_chunks(gen, d))


def _birds(d, rate=0.45):
    out = np.zeros((int(d * SR), 2))
    t = 0.5
    while t < d - 1:
        c = chirps() * RNG.uniform(0.25, 1.0)
        put_st(out, c, t, RNG.uniform(-0.8, 0.8))
        t += RNG.exponential(1 / rate)
        if RNG.random() < 0.25:                        # petite réponse d'un autre oiseau
            put_st(out, chirps() * RNG.uniform(0.2, 0.6), t - RNG.uniform(0.0, 0.3) + 0.4, RNG.uniform(-0.8, 0.8))
    return out


def put_st(buf, sig, at, pan):
    st = _stereo(sig, pan)
    i = int(at * SR)
    if i >= len(buf):
        return
    st = st[:len(buf) - i]
    buf[i:i + len(st)] += st


def _crickets(d):
    out = np.zeros((int(d * SR), 2))
    for k in range(4):
        f = RNG.uniform(4200, 5300)
        pan = RNG.uniform(-0.8, 0.8)
        gap = RNG.uniform(0.33, 0.5)
        t = RNG.uniform(0, gap)
        pulse_t = tt(0.014)
        pulse = np.sin(2 * np.pi * f * pulse_t) * np.sin(np.pi * pulse_t / 0.014) ** 2
        grp = np.zeros(int(0.2 * SR))
        for j in range(4):
            put(grp, pulse, j * 0.028)
        while t < d - 0.3:
            put_st(out, grp * 0.5, t, pan)
            t += gap * RNG.uniform(0.97, 1.03)
    return out


def _rain(d):
    def gen(dd):
        x = bandnoise(dd, 1300, 10000) * 0.55 + bandnoise(dd, 200, 1300) * 0.3
        for _ in range(int(dd * 14)):
            put(x, bandnoise(0.02, 2500, 9000) * np.exp(-tt(0.02) * 200) * RNG.uniform(0.2, 0.7), RNG.uniform(0, dd - 0.03))
        return x
    return _stereo(_chunks(gen, d))


def _stream(d):
    def gen(dd):
        a = bandnoise(dd, 250, 3200) * (0.72 + 0.28 * bandnoise(dd, 3, 12))
        b = bandnoise(dd, 1500, 7000) * (0.5 + 0.5 * np.clip(bandnoise(dd, 5, 18), 0, None)) * 0.35
        return a + b
    return _stereo(_chunks(gen, d))


def _sea(d):
    def gen(dd):
        t = tt(dd)
        sw = 0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + RNG.uniform(0, 6))
        return (bandnoise(dd, 90, 1400) * (0.35 + 0.65 * sw ** 1.5) + bandnoise(dd, 1500, 6000) * 0.2 * sw ** 2)
    return _stereo(_chunks(gen, d))


def _fire(d):
    def gen(dd):
        x = bandnoise(dd, 60, 700) * 0.4 * (0.7 + 0.3 * bandnoise(dd, 1, 5))
        for _ in range(int(dd * 22)):
            c = bandnoise(0.025, 1200, 8000) * np.exp(-tt(0.025) * RNG.uniform(90, 250)) * RNG.uniform(0.2, 1.0)
            put(x, c, RNG.uniform(0, dd - 0.03))
        return x
    return _stereo(_chunks(gen, d))


def _mix(*parts):
    n = min(len(p) for p, _ in parts)
    return sum(p[:n] * w for p, w in parts)


BEDS = {
    "wind": lambda d: _wind(d), "birds": lambda d: _birds(d), "crickets": lambda d: _crickets(d), "rain": lambda d: _rain(d),
    "stream": lambda d: _stream(d), "sea": lambda d: _sea(d), "fire": lambda d: _fire(d),
    "garden": lambda d: _mix((_birds(d, 0.5), 1.0), (_wind(d), 0.45)),
    "forest": lambda d: _mix((_birds(d, 0.7), 0.9), (_wind(d), 0.6), (_stream(d), 0.15)),
    "night": lambda d: _mix((_crickets(d), 1.0), (_wind(d), 0.35)),
    "storm": lambda d: _mix((_rain(d), 1.0), (_wind(d), 0.7)),
}


def merge(bus, T, N):
    """Ajoute les bruitages naturels de T['sfx'] à `bus` ; retourne (bus, ambiances) — ambiances de niveau 1 (rms), à régler ensuite."""
    unknown = set()
    for kind, at in T.get("sfx", []):
        if kind in KINDS:
            fn, gain, off = KINDS[kind]
            sig = fn()
            sig = sig / (np.abs(sig).max() + 1e-9) * gain
            i = max(0, int((at + off) * SR))
            if i < N:
                sig = sig[:N - i]
                bus[i:i + len(sig), 0] += sig
                bus[i:i + len(sig), 1] += sig
        elif kind not in OLD_KINDS:
            unknown.add(kind)
    if unknown:
        print("  sons inconnus ignores : " + ", ".join(sorted(unknown)) + "  (voir kit_base/sounds.py : KINDS et BEDS)")
    beds = np.zeros((N, 2))
    for item in T.get("amb", []):
        kind, a, b = item[0], float(item[1]), float(item[2])
        if kind not in BEDS:
            print(f"  ambiance inconnue ignoree : {kind}")
            continue
        b = min(b, N / SR)
        if b - a < 0.5:
            continue
        seg = BEDS[kind](b - a)
        seg = seg / (np.sqrt((seg ** 2).mean()) + 1e-9) * (1.0 if kind != "crickets" else 0.8)
        seg = seg * env(len(seg), 1.2, 1.5)[:, None]
        i = int(a * SR)
        seg = seg[:N - i]
        beds[i:i + len(seg)] += seg
    return bus, beds
