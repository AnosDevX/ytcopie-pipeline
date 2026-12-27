#!/usr/bin/env python3
"""RENDU RAPIDE : N navigateurs en parallèle -> images envoyées en mémoire à ffmpeg.

  python render_frames.py                 # 1080p30 -> out/video_silent.mp4
  python render_frames.py --res 1440 --fps 60   # 2K, 60 images/s (720, 1080 ou 1440)
  python render_frames.py --workers 6
  python render_frames.py --encoder nvenc # ou videotoolbox / qsv
  python render_frames.py --stills 1 24 38 58   # images de contrôle seulement
Relancer la commande reprend là où le rendu s'est arrêté (--fresh pour tout refaire).
"""
import argparse, asyncio, base64, hashlib, json, math, os, shutil, subprocess, sys, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
SEGDIR = OUT / "segments"
PIPES = {}   # segment -> processus ffmpeg
COUNT = [0]  # images reçues

ENCODERS = {
    "libx264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"],
    "nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"],
    "videotoolbox": ["-c:v", "h264_videotoolbox", "-q:v", "65"],
    "qsv": ["-c:v", "h264_qsv", "-global_quality", "19"],
}


class Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # fermeture normale du navigateur
            super().handle_error(request, client_address)


# Rendu plus fin que le kit (2K) : on demande à Three.js un canvas plus grand (pixel ratio) et, pour le calque 2D
# (textes, flèches...), on garde le même repère logique : le kit n'a rien à changer.
SS = [1.0]
THREE_PATCH = """
;try { const __S = Number(new URLSearchParams(location.search).get('ss') || 1);
if (__S !== 1) { const __R = WebGLRenderer;
  WebGLRenderer = class extends __R { constructor(p) { super(p); const so = this.setSize;
    this.setSize = function (w, h) { if (this.__in) return so.apply(this, arguments);
      this.__in = true; this.setPixelRatio(__S); this.__in = false; window.__ssApplied = true; return so.call(this, w, h, false); }; } }; } } catch (e) {}
"""
INIT_SCRIPT = """
(() => { const S = %S%; const dw = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, 'width'), dh = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, 'height');
  const big = (el) => el.isConnected;
  for (const [k, d] of [['width', dw], ['height', dh]])
    Object.defineProperty(HTMLCanvasElement.prototype, k, { configurable: true,
      get() { return this['__l' + k] ?? d.get.call(this); },
      set(v) { if (big(this)) { this['__l' + k] = v; d.set.call(this, Math.round(v * S)); if (this.__ctx) this.__ctx.setTransform(S, 0, 0, S, 0, 0); } else d.set.call(this, v); } });
  const gc = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, ...a) { const c = gc.call(this, type, ...a);
    if (c && type === '2d' && big(this) && !this.__ctx) { this.__ctx = c; c.setTransform(S, 0, 0, S, 0, 0);
      const od = c.drawImage; c.drawImage = function (img, ...r) {
        if (r.length === 2 && img instanceof HTMLCanvasElement && img.width === Math.round((c.canvas.__lwidth || 0) * S)) return od.call(this, img, r[0], r[1], img.width / S, img.height / S);
        return od.call(this, img, ...r); };
      }
    return c; };
  window.addEventListener('load', () => { const t = setInterval(() => { if (window.api && window.api.renderAtTime && !window.api.__w) { const o = window.api.renderAtTime, cv = document.querySelector('canvas');
    window.api.__w = true; window.api.renderAtTime = (x) => { if (cv && cv.__ctx) cv.__ctx.setTransform(S, 0, 0, S, 0, 0); return o(x); }; clearInterval(t); } }, 5); });
})();
"""


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".json": "application/json"}
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        if SS[0] != 1 and urlparse(self.path).path.endswith("three.module.js"):
            f = Path(self.translate_path(self.path))
            if f.is_file():
                body = f.read_bytes() + THREE_PATCH.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        super().do_GET()

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        seg = int(parse_qs(urlparse(self.path).query)["seg"][0])
        code = 200
        try:
            PIPES[seg].stdin.write(data)
            COUNT[0] += 1
        except (KeyError, OSError):
            code = 500
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()


def ffmpeg_segment(path, fps, encoder, size):
    vf = ("scale={}:{}:flags=lanczos:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,"
          "format=yuv420p").format(*size)
    return subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps), "-i", "-",
         "-vf", vf, *ENCODERS[encoder], "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-video_track_timescale", "30000", str(path)],
        stdin=subprocess.PIPE)


def gpu_args(headed):
    args = ["--ignore-gpu-blocklist", "--enable-gpu", "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"]
    if sys.platform == "win32":
        args.append("--use-angle=d3d11")
    elif sys.platform == "darwin":
        args.append("--use-angle=metal")
    else:
        args.append("--use-angle=gl" if os.environ.get("DISPLAY") or headed else "--use-angle=default")
    return args


async def open_page(pw, url, headed, ss=1.0):
    args = gpu_args(headed)
    try:  # nouveau mode headless : accès au GPU
        browser = await pw.chromium.launch(channel="chromium", headless=not headed, args=args)
    except Exception:
        browser = await pw.chromium.launch(headless=not headed, args=args)
    page = await browser.new_page(viewport={"width": 1280, "height": 720})
    errors = []
    if ss != 1:
        await page.add_init_script(INIT_SCRIPT.replace("%S%", repr(ss)))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    await page.goto(url)
    try:
        await page.wait_for_function("window.ready === true", timeout=180_000)
    except Exception:
        raise SystemExit("La scène ne démarre pas :\n" + "\n".join(errors[:5]))
    if ss != 1 and not await page.evaluate("window.__ssApplied === true"):
        print("  ! Ce kit ne permet pas le rendu plus fin : l'image sera simplement agrandie (moins nette).")
    return browser, page


def signature(args, size):
    h = hashlib.sha1(json.dumps([args.fps, args.encoder, args.quality, args.seg, size, SS[0]]).encode())
    for f in [ROOT / "timing.json", ROOT / "index.html", *sorted((ROOT / "js").glob("*.js"))]:
        h.update(f.read_bytes())
    return h.hexdigest()[:10]


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) // 2)))
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--encoder", choices=ENCODERS, default="libx264")
    ap.add_argument("--quality", type=float, default=0.95, help="qualité JPEG du transfert interne")
    ap.add_argument("--seg", type=int, default=120, help="images par segment")
    ap.add_argument("--res", type=int, choices=(720, 1080, 1440), default=1080, help="résolution (petit côté) : 720, 1080 ou 1440 (2K)")
    ap.add_argument("--draft", action="store_true", help="brouillon 960x540")
    ap.add_argument("--headed", action="store_true", help="fenêtre visible (si le GPU n'est pas pris en headless)")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--range", nargs=2, type=float, metavar=("DEBUT", "FIN"), help="extrait en secondes")
    ap.add_argument("--stills", nargs="+", type=float)
    ap.add_argument("--thumbs", action="store_true", help="les 3 miniatures (api.renderThumbnail) -> out/thumb_N.png")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg introuvable dans le PATH.")
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        raise SystemExit("Installer : pip install playwright && playwright install chromium")

    server = Server(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page_name = "_thumb.html" if args.thumbs and (ROOT / "_thumb.html").exists() else "index.html"
    url = f"http://127.0.0.1:{server.server_port}/{page_name}?render=1&q={args.quality}"
    duration = json.loads((ROOT / "timing.json").read_text())["duration"]
    native = (960, 540) if args.draft else (1920, 1080)
    f = 1.0 if args.draft else args.res / min(native)
    size = tuple(round(v * f) for v in native)         # taille de la vidéo
    SS[0] = 1.0 if (args.draft or args.thumbs) else max(1.0, f)   # rendu plus fin si > 1080p
    ss = SS[0]
    if ss != 1:
        url += f"&ss={ss:.6f}"
    OUT.mkdir(exist_ok=True)

    async with async_playwright() as pw:
        if args.thumbs:
            browser, page = await open_page(pw, url, args.headed)
            made = 0
            for n in (1, 2, 3):
                data = await page.evaluate("n => window.thumb ? window.thumb(n) : null", n)
                if not data:
                    break
                p = OUT / f"thumb_{n}.png"
                p.write_bytes(base64.b64decode(data.split(",", 1)[1]))
                print(p)
                made += 1
            await browser.close()
            if not made:
                raise SystemExit("Ce kit ne fournit pas renderThumbnail(n).")
            return

        if args.stills:
            browser, page = await open_page(pw, url, args.headed, ss)
            for t in args.stills:
                data = await page.evaluate("t => window.still(t)", t)
                p = OUT / f"still_{t:06.2f}.png"
                p.write_bytes(base64.b64decode(data.split(",", 1)[1]))
                print(p)
            await browser.close()
            return

        a, b = args.range or (0.0, duration)
        first, last = int(round(a * args.fps)), math.ceil(min(b, duration) * args.fps)
        if args.fresh:
            shutil.rmtree(SEGDIR, ignore_errors=True)
        SEGDIR.mkdir(parents=True, exist_ok=True)
        sig = signature(args, size)
        jobs = [(k, s, min(s + args.seg, last)) for k, s in enumerate(range(first, last, args.seg))]
        name = lambda k, s, e: SEGDIR / f"{sig}_{s:05d}_{e:05d}.mp4"
        queue = asyncio.Queue()
        for j in jobs:
            if not name(*j).exists():
                queue.put_nowait(j)
        todo = sum(e - s for _, s, e in list(queue._queue))
        workers = max(1, min(args.workers, queue.qsize() or 1))
        print(f"{last - first} images ({todo} à calculer) · {workers} navigateur(s) · {args.encoder} · {size[0]}x{size[1]}")
        t0 = time.time()
        warned = [False]

        async def worker():
            browser, page = await open_page(pw, url, args.headed, ss)
            if not warned[0]:
                warned[0] = True
                gpu = str(await page.evaluate("window.api.gpu"))
                print("Moteur graphique :", gpu)
                if any(w in gpu for w in ("SwiftShader", "llvmpipe", "Basic Render")):
                    print("  ! Rendu LOGICIEL (lent). Essayer --headed ou mettre à jour le pilote GPU.")
            while not queue.empty():
                k, s, e = queue.get_nowait()
                final = name(k, s, e)
                part = final.with_suffix(".part.mp4")
                PIPES[k] = ffmpeg_segment(part, args.fps, args.encoder, size)
                await page.evaluate("a => window.renderSegment(...a)", [k, s, e, args.fps])
                proc = PIPES.pop(k)
                proc.stdin.close()
                if proc.wait() != 0:
                    raise SystemExit(f"ffmpeg a échoué (encodeur {args.encoder}). Essayer --encoder libx264.")
                part.replace(final)
            await browser.close()

        async def progress():
            while True:
                await asyncio.sleep(3)
                if COUNT[0]:
                    speed = COUNT[0] / (time.time() - t0)
                    print(f"\r{COUNT[0]}/{todo} images · {speed:.1f} img/s · reste {max(0, todo - COUNT[0]) / speed:4.0f} s ", end="", flush=True)

        if todo:
            p = asyncio.create_task(progress())
            await asyncio.gather(*(worker() for _ in range(workers)))
            p.cancel()

        listing = SEGDIR / "list.txt"
        listing.write_text("".join(f"file '{name(*j).name}'\n" for j in jobs))
        target = OUT / "video_silent.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                        "-c", "copy", "-movflags", "+faststart", str(target)], check=True)
        print(f"\nTerminé en {time.time() - t0:.0f} s -> {target}\nÉtape suivante : python assemble.py")


if __name__ == "__main__":
    asyncio.run(main())
