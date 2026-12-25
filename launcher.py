"""Lanceur YTCOPIE (c'est le code de Lancer-YTCOPIE.exe).

Avant de lancer pipeline.py, il verifie que tout ce qu'il faut est installe :
  1. Python 3.9+            2. ffmpeg
  3. bibliotheques Python    4. navigateur Chromium (rendu 3D)
S'il manque quelque chose, il dit QUOI, POURQUOI, demande ton accord, puis l'installe.

Utilisation :  double-clic sur l'exe, ou  python launcher.py
Test sans rien installer ni lancer :  python launcher.py --check-only
"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
APP = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
LINE = "=" * 70

# (module importable, nom pip, ce qu'il fait)
PACKAGES = [
    ("yt_dlp", "yt-dlp", "telecharge les videos YouTube"),
    ("faster_whisper", "faster-whisper", "ecoute l'audio pour creer les sous-titres"),
    ("numpy", "numpy", "fait des calculs pour le rendu"),
    ("playwright", "playwright", "pilote le navigateur qui dessine l'animation 3D"),
    ("PIL", "pillow", "cree les planches d'images"),
]


def say(text=""):
    print(text, flush=True)


def title(n, total, text):
    say(f"\n{LINE}\n  Verification {n} sur {total}  :  {text}\n{LINE}")


def ask(question):
    """Oui par defaut (Entree)."""
    try:
        return input(f"\n  {question}  [O/n]  > ").strip().lower() in ("", "o", "oui", "y", "yes")
    except EOFError:
        return False


def wait_and_exit(code):
    if FROZEN or WINDOWS:
        try:
            input("\n  Appuie sur Entree pour fermer cette fenetre...")
        except EOFError:
            pass
    sys.exit(code)


def refresh_path():
    """Apres une installation, Windows met a jour le PATH, mais pas ce programme : on le relit."""
    if not WINDOWS:
        return
    import winreg
    parts = []
    for root, sub in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, sub) as key:
                parts.append(os.path.expandvars(winreg.QueryValueEx(key, "Path")[0]))
        except OSError:
            pass
    os.environ["PATH"] = os.pathsep.join(parts + [os.environ.get("PATH", "")])


def python_ok(cmd):
    try:
        r = subprocess.run([*cmd, "-c", "import sys; print(sys.version_info >= (3, 9))"],
                           capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and r.stdout.strip() == "True"
    except (OSError, subprocess.SubprocessError):
        return False


def find_python():
    candidates = [] if FROZEN else [[sys.executable]]
    for name in ("python", "python3"):
        path = shutil.which(name)
        if path:
            candidates.append([path])
    if shutil.which("py"):
        candidates.append(["py", "-3"])
    if WINDOWS:
        for pattern in (os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python3*\python.exe"),
                        r"C:\Program Files\Python3*\python.exe"):
            candidates += [[p] for p in sorted(glob.glob(pattern), reverse=True)]
    for cmd in candidates:
        if python_ok(cmd):
            return cmd
    return None


def winget_install(package_id):
    if not shutil.which("winget"):
        return False
    r = subprocess.run(["winget", "install", "-e", "--id", package_id,
                        "--accept-package-agreements", "--accept-source-agreements"])
    return r.returncode == 0


def manual_help(lines):
    say("\n  Je ne peux pas l'installer automatiquement ici. Fais-le toi-meme :")
    for l in lines:
        say(f"      {l}")
    say("  Puis relance ce programme.")
    wait_and_exit(1)


def ensure_python():
    title(1, 4, "Python 3.9 ou plus")
    say("  Pourquoi : c'est le langage dans lequel est ecrit le programme (pipeline.py).")
    py = find_python()
    if py:
        say("  -> OK, Python est installe.")
        return py
    say("  -> MANQUE : Python n'est pas installe (ou trop ancien).")
    if not (WINDOWS and shutil.which("winget")):
        manual_help(["Installe Python 3.9+ depuis https://www.python.org/downloads/",
                     "(coche 'Add python.exe to PATH' pendant l'installation)"])
    say("  Je vais le telecharger et l'installer avec winget (l'installateur officiel de Windows) :")
    say("      winget install Python.Python.3.12")
    if not ask("Installer Python maintenant ?"):
        say("\n  D'accord, rien n'est installe. Sans Python, le programme ne peut pas fonctionner.")
        wait_and_exit(1)
    winget_install("Python.Python.3.12")
    refresh_path()
    py = find_python()
    if not py:
        manual_help(["L'installation n'a pas abouti.",
                     "Installe Python 3.9+ depuis https://www.python.org/downloads/ (coche 'Add to PATH')"])
    say("  -> Python est installe.")
    return py


def ensure_ffmpeg():
    title(2, 4, "ffmpeg")
    say("  Pourquoi : c'est l'outil qui lit et ecrit les videos et les sons (decoupe, montage, assemblage).")
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        say("  -> OK, ffmpeg est installe.")
        return
    say("  -> MANQUE : ffmpeg n'est pas installe.")
    if not (WINDOWS and shutil.which("winget")):
        manual_help(["macOS : brew install ffmpeg", "Linux : sudo apt install ffmpeg",
                     "Windows : https://www.gyan.dev/ffmpeg/builds/ (puis ajoute-le au PATH)"])
    say("  Je vais le telecharger et l'installer avec winget :")
    say("      winget install Gyan.FFmpeg")
    if not ask("Installer ffmpeg maintenant ?"):
        say("\n  D'accord, rien n'est installe. Sans ffmpeg, le programme ne peut pas fonctionner.")
        wait_and_exit(1)
    winget_install("Gyan.FFmpeg")
    refresh_path()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        manual_help(["L'installation n'a pas abouti, ou il faut rouvrir Windows/le terminal.",
                     "Ferme cette fenetre, rouvre le programme ; sinon installe ffmpeg a la main."])
    say("  -> ffmpeg est installe.")


def missing_packages(py):
    code = ("import importlib.util as u\n"
            f"print(','.join(p for m,p,_ in {PACKAGES!r} if u.find_spec(m) is None))")
    r = subprocess.run([*py, "-c", code], capture_output=True, text=True)
    return [p for p in r.stdout.strip().split(",") if p]


def ensure_packages(py):
    title(3, 4, "Bibliotheques Python")
    for _, pip_name, role in PACKAGES:
        say(f"      {pip_name:<15} {role}")
    missing = missing_packages(py)
    if not missing:
        say("  -> OK, toutes les bibliotheques sont installees.")
        return
    say(f"  -> MANQUE : {', '.join(missing)}")
    say("  Je vais les telecharger depuis internet (pip, le gestionnaire officiel de Python) :")
    say("      pip install -r requirements.txt")
    say("  Cela peut prendre quelques minutes (faster-whisper et playwright sont assez gros).")
    if not ask("Installer les bibliotheques maintenant ?"):
        say("\n  D'accord, rien n'est installe. Sans elles, le programme ne peut pas fonctionner.")
        wait_and_exit(1)
    req = APP / "requirements.txt"
    cmd = [*py, "-m", "pip", "install", "-r", str(req)] if req.exists() else [*py, "-m", "pip", "install", *missing]
    if subprocess.run(cmd).returncode != 0 or missing_packages(py):
        manual_help([f"Dans un terminal : pip install -r requirements.txt", "puis relance ce programme."])
    say("  -> Bibliotheques installees.")


def chromium_ok(py):
    code = ("import os\nfrom playwright.sync_api import sync_playwright\n"
            "with sync_playwright() as p:\n    print(os.path.exists(p.chromium.executable_path))")
    r = subprocess.run([*py, "-c", code], capture_output=True, text=True)
    return r.stdout.strip().endswith("True")


def ensure_chromium(py):
    title(4, 4, "Navigateur Chromium (pour le rendu 3D)")
    say("  Pourquoi : l'animation 3D est dessinee par un navigateur invisible, image par image,")
    say("             puis ffmpeg en fait une video. Ce navigateur reste prive : il n'ouvre aucune fenetre.")
    if chromium_ok(py):
        say("  -> OK, Chromium est installe.")
        return
    say("  -> MANQUE : le navigateur Chromium de Playwright (environ 150 Mo).")
    say("      python -m playwright install chromium")
    if not ask("Telecharger Chromium maintenant ?"):
        say("\n  D'accord, rien n'est installe. Sans lui, impossible de calculer la video.")
        wait_and_exit(1)
    if subprocess.run([*py, "-m", "playwright", "install", "chromium"]).returncode != 0 or not chromium_ok(py):
        manual_help(["Dans un terminal : python -m playwright install chromium"])
    say("  -> Chromium est installe.")


def main():
    args = sys.argv[1:]
    check_only = "--check-only" in args
    args = [a for a in args if a != "--check-only"]
    say(f"\n{LINE}\n  YTCOPIE PIPELINE  -  preparation\n{LINE}")
    say("  Avant de commencer, je verifie que tout est installe sur ton PC.")
    say("  Si quelque chose manque, je te dis quoi, pourquoi, et je te demande ton accord avant d'installer.")

    pipeline = APP / "pipeline.py"
    if not pipeline.exists():
        say(f"\n  ERREUR : pipeline.py est introuvable a cote du lanceur ({APP}).")
        say("  Garde ce programme dans le meme dossier que pipeline.py (ne le deplace pas tout seul).")
        wait_and_exit(1)

    if check_only:  # test : on regarde, on n'installe rien
        py = find_python()
        ok = [bool(py), bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))]
        if py:
            ok += [not missing_packages(py), chromium_ok(py)]
        say(f"\n  Python / ffmpeg / bibliotheques / Chromium : {ok}")
        sys.exit(0 if all(ok) and len(ok) == 4 else 1)

    py = ensure_python()
    ensure_ffmpeg()
    ensure_packages(py)
    ensure_chromium(py)

    say(f"\n{LINE}\n  Tout est pret ! Lancement du programme...\n{LINE}\n")
    try:
        code = subprocess.run([*py, str(pipeline), *args], cwd=str(APP)).returncode
    except KeyboardInterrupt:
        code = 130
    say(f"\n{LINE}\n  Le programme est termine. Pour reprendre plus tard, relance ce lanceur : il reprend la ou il en etait.\n{LINE}")
    wait_and_exit(code)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("\n  Interrompu.")
        wait_and_exit(130)
