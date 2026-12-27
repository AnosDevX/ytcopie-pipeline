#!/usr/bin/env python3
"""ASSEMBLAGE : SFX procéduraux + mixage sous la voix + loudness + multiplexage + contrôles.

  python assemble.py              # -> out/kit_final.mp4
  python assemble.py --sfx-only   # -> out/sfx.wav et out/mix.wav (sans vidéo)
Dépendances : numpy, ffmpeg, ffprobe.
"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path

try:
    import numpy as np
except ImportError:
    raise SystemExit("Installer : pip install numpy")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
SR = 48000
T = json.loads((ROOT / "timing.json").read_text())
DUR = T["duration"]
N = int(round(DUR * SR))
RNG = np.random.default_rng(9)
SFX_BELOW_VOICE_DB = 22.0
DUCK_DB = 4.0


# ---------- synthèse ----------
def tt(d):
    return np.arange(int(d * SR)) / SR


def env(n, attack=0.005, release=0.05):
    e = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    e[:a] *= np.linspace(0, 1, a)
    e[n - r:] *= np.linspace(1, 0, r)
    return e


def bandnoise(d, lo, hi):
    n = int(d * SR)
    spec = np.fft.rfft(RNG.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    x = np.fft.irfft(spec, n)
    return x / (np.abs(x).max() + 1e-9)


def hum(d):
    t = tt(d)
    x = np.sin(2 * np.pi * 50 * t) + 0.55 * np.sin(2 * np.pi * 100 * t) + 0.2 * np.sin(2 * np.pi * 150 * t)
    return x / 1.75 * env(len(t), 0.6, 0.6)


def whoosh(d=0.55):
    t = tt(d)
    k = t / d
    x = bandnoise(d, 150, 900) * (1 - k) + bandnoise(d, 700, 3500) * k
    return x * np.sin(np.pi * k) ** 2


def click(f=2200):
    t = tt(0.05)
    return (0.6 * bandnoise(0.05, 1500, 7000) + 0.6 * np.sin(2 * np.pi * f * t)) * np.exp(-t * 130)


def relay():
    x = np.zeros(int(0.12 * SR))
    for off, f in ((0.0, 1400), (0.045, 900)):
        c = click(f)
        i = int(off * SR)
        x[i:i + len(c)] += c
    return x


def beep(f=1320, d=0.09):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * env(len(t), 0.004, 0.03)


def place():
    t = tt(0.3)
    thud = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 45)
    sizzle = bandnoise(0.3, 3000, 11000) * env(len(t), 0.04, 0.15) * 0.35
    return thud + sizzle


def squeegee(d):
    t = tt(d)
    return bandnoise(d, 250, 2200) * (0.75 + 0.25 * np.sin(2 * np.pi * 7 * t)) * env(len(t), 0.25, 0.35)


def sweep(f0, f1, d):
    t = tt(d)
    return np.sin(2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * d))) * env(len(t), 0.02, 0.1)


def zap(d):
    t = tt(d)
    gate = (RNG.random(len(t) // 240 + 1) > 0.45).repeat(240)[:len(t)]
    return bandnoise(d, 900, 9000) * gate * np.exp(-t * 2.0)


def pencil(d=1.2):
    t = tt(d)
    return bandnoise(d, 2500, 9000) * np.abs(np.sin(2 * np.pi * 5 * t)) * np.sin(np.pi * t / d)


def lock():
    t = tt(0.35)
    c = np.zeros(len(t))
    k = click(1800)
    c[:len(k)] = k
    return (np.sin(2 * np.pi * 220 * t) * np.exp(-t * 28) + c) * 0.8


def tap():
    t = tt(0.12)
    return np.sin(2 * np.pi * 140 * t) * np.exp(-t * 45) + 0.3 * bandnoise(0.12, 800, 4000) * np.exp(-t * 60)


def radio(d=1.2):
    t = tt(d)
    return (np.sin(2 * np.pi * (900 + 300 * np.sin(2 * np.pi * 3 * t)) * t) * 0.4 + bandnoise(d, 2500, 9000) * 0.25) * np.sin(np.pi * t / d) ** 2


def pulse():
    return sweep(300, 1400, 0.5) * 0.6


def packet():
    t = tt(0.07)
    return np.sin(2 * np.pi * (1800 + 600 * (RNG.random() > 0.5)) * t) * env(len(t), 0.002, 0.03)


def rise(d=1.0):
    return sweep(240, 960, d) * 0.5 + bandnoise(d, 1500, 6000) * np.linspace(0, 0.35, int(d * SR)) * env(int(d * SR), 0.3, 0.1)


def mlo():
    return np.concatenate([beep(660, 0.1), beep(880, 0.1), beep(1100, 0.12)])


def chime():
    t = tt(1.4)
    return (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 3) * 0.6


def build_sfx():
    bus = np.zeros((N, 2))

    def add(sig, at, gain=1.0, pan=0.0):
        i = max(0, int(at * SR))
        if i >= N:
            return
        sig = sig[:N - i] * gain
        bus[i:i + len(sig), 0] += sig * np.sqrt((1 - pan) / 2)
        bus[i:i + len(sig), 1] += sig * np.sqrt((1 + pan) / 2)

    kinds = {"whoosh": (lambda: whoosh(0.7), 0.6, -0.3), "beep": (lambda: beep(300, 0.16) * 0.7, 0.5, 0.0), "click": (click, 0.8, 0.0),
             "lock": (lock, 0.9, 0.0), "tap": (tap, 0.9, 0.0), "radio": (radio, 0.45, 0.0), "pulse": (pulse, 0.5, 0.0),
             "packet": (packet, 0.35, 0.0), "rise": (rise, 0.5, 0.0), "mlo": (mlo, 0.5, 0.0), "chime": (chime, 0.6, 0.0)}
    for kind, at in T["sfx"]:
        if kind not in kinds:
            continue   # son naturel : gere par sounds.py
        make, gain, offset = kinds[kind]
        add(make(), at + offset, gain)
    for a, b in T["hum"]:
        add(hum(b - a), a, 0.2)
    return bus / (np.abs(bus).max() + 1e-9)


# ---------- audio ----------
def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode:
        raise SystemExit(f"Échec : {' '.join(map(str, cmd))}\n{r.stderr.decode(errors='replace')[-2000:]}")
    return r


def read_voice():
    raw = run(["ffmpeg", "-v", "error", "-i", str(ROOT / "assets/voice.mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(float)
    return np.pad(v, (0, max(0, N - len(v))))[:N]


def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def block_rms(x, size):
    pad = (-len(x)) % size
    return np.sqrt((np.pad(x, (0, pad)).reshape(-1, size) ** 2).mean(axis=1))


def mix():
    voice = read_voice()
    sfx, beds = build_sfx(), None
    try:
        import sounds   # bruitages naturels et ambiances (sounds.py)
        sfx, beds = sounds.merge(sfx, T, N)
    except ImportError:
        pass
    size = int(0.02 * SR)
    v = block_rms(voice, size)
    speaking = v > max(10 ** (-42 / 20), 0.08 * v.max())
    voice_level = np.sqrt((v[speaking] ** 2).mean())
    s = block_rms(sfx.mean(axis=1), size)
    active = s[s > 0.02 * s.max()]
    loud = np.percentile(active, 90) if len(active) else 1.0  # niveau des événements
    sfx *= voice_level * 10 ** (-SFX_BELOW_VOICE_DB / 20) / loud
    # ducking : -4 dB pendant la parole (attaque/relâche lissées)
    gain = np.where(speaking, 10 ** (-DUCK_DB / 20), 1.0)
    gain = np.convolve(np.pad(gain, 6, mode="edge"), np.ones(13) / 13, mode="valid")
    gain = np.interp(np.arange(N), np.arange(len(gain)) * size + size / 2, gain)
    sfx *= gain[:, None]
    if beds is not None:   # ambiances continues (oiseaux, vent, pluie…) : sous la voix, en dessous des bruitages
        sfx += beds * voice_level * 10 ** (-sounds.BED_DB / 20) * gain[:, None]
    out = sfx + voice[:, None]
    peak = np.abs(out).max()
    if peak > 0.98:
        out *= 0.98 / peak
        sfx *= 0.98 / peak
    OUT.mkdir(exist_ok=True)
    write_wav(OUT / "sfx.wav", sfx)
    write_wav(OUT / "mix.wav", out)
    print(f"SFX : {SFX_BELOW_VOICE_DB:.0f} dB sous la voix, ducking {DUCK_DB:.0f} dB")


def measure(path, extra=""):
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11{extra}:print_format=json", "-f", "null", "-"])
    txt = r.stderr.decode(errors="replace")
    return json.loads(re.findall(r"\{[^{}]+\}", txt)[-1])


def loudnorm_filter():
    m = measure(OUT / "mix.wav")
    return ("loudnorm=I=-12:TP=-1.0:LRA=11:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}"
            ":measured_thresh={input_thresh}:offset={target_offset}:linear=true").format(**m) + f",alimiter=limit=0.84:level=disabled,aresample={SR},apad"


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate:format=duration",
             "-of", "json", str(path)])
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sfx-only", action="store_true")
    ap.add_argument("--video", default=str(OUT / "video_silent.mp4"))
    args = ap.parse_args()

    mix()
    if args.sfx_only:
        return
    video = Path(args.video)
    if not video.exists():
        raise SystemExit("Vidéo absente : lancer d'abord  python render_frames.py")
    vinfo = probe(video)
    vdur = float(vinfo["format"]["duration"])
    if abs(vdur - DUR) > 0.1:
        raise SystemExit(f"Durée vidéo {vdur:.3f} s ≠ voix {DUR:.3f} s (rendu partiel ?). Relancer render_frames.py.")
    final = OUT / "kit_final.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(OUT / "mix.wav"), "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-preset", "faster", "-crf", "22", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-af", loudnorm_filter(), "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
         "-t", f"{DUR:.6f}", "-movflags", "+faststart", str(final)])

    # ---------- contrôles ----------
    info = probe(final)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur = float(info["format"]["duration"])
    loud = measure(final)
    checks = {
        f"résolution {v['width']}x{v['height']}": (v["width"], v["height"]) == (1920, 1080),
        f"images/s {v['r_frame_rate']}": v["r_frame_rate"] == f"{T['fps']}/1",
        f"vidéo {v['codec_name']} {v['pix_fmt']}": v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p",
        f"audio {a['codec_name']} {a['sample_rate']} Hz": a["codec_name"] == "aac" and a["sample_rate"] == str(SR),
        f"durée {dur:.3f} s (voix {DUR:.3f} s)": abs(dur - DUR) <= 1.0 / T["fps"],
        f"loudness {loud['input_i']} LUFS": abs(float(loud["input_i"]) + 12) <= 1.0,
        f"crête vraie {loud['input_tp']} dBTP": float(loud["input_tp"]) <= -0.9,
    }
    for name, at in (("debut", min(3.0, DUR / 3)), ("milieu", DUR / 2), ("fin", max(0.0, DUR - 2.0))):
        png = OUT / f"capture_{name}.png"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at}", "-i", str(final), "-frames:v", "1", str(png)])
        raw = run(["ffmpeg", "-v", "error", "-i", str(png), "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"]).stdout
        checks[f"capture {png.name} non noire"] = np.frombuffer(raw, np.uint8).mean() > 6
    for name, ok in checks.items():
        print(("  OK  " if ok else " !!   ") + name)
    print(f"\n{final}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
