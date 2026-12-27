#!/usr/bin/env python3
"""YTCOPIE pipeline : YouTube video or topic  ->  3D-animated video dubbed in French.
Pipeline YouTube ou sujet  ->  video animee en 3D, doublee en francais.

  python pipeline.py               start (asks for a video URL or a topic) / resume a project
  python pipeline.py --check       check that everything is installed
  python pipeline.py --help        show this help
  python pipeline.py --res 2k --fps 60
                                   video quality: --res 720 | 1080 (1K) | 1440 (2K), --fps 30 | 60
                                   (otherwise it asks once per project)
  python pipeline.py --workers 6 --encoder nvenc
                                   (any other option is passed to the renderer)

Run it as many times as needed: it skips what is already done, does the next
step, and stops telling you exactly what you have to do.

Two modes, chosen at launch / Deux modes, choisis au lancement :
  - a YouTube URL  -> redo the video in French (translation + reference images)
  - a TOPIC (text) -> create a video from scratch: verified research sheet, then script +
                      storyboard + visual bible. No reference images: each chapter gets a
                      storyboard timed on the real voice.

Project folder (kept minimal), inside  projects/  (or the folder set in YTCP_PROJECTS):
  YTCP_<name>/
    A_traduire.txt / A_rechercher.txt / A_ecrire.txt   prompts to paste into an AI
    traduction.txt / recherche.md / scenario.txt       the AI's answers (you save them here)
    chapters/chNN/    voice.txt, voice.mp3, subtitles.srt, visual_guide.md, storyboard.md,
                      chNN_packet.zip (give it to an AI)  +  you drop  chNN_kit.zip  here
    finals/           chNN_final.mp4, VIDEO_FINALE.mp4, PUBLICATION.txt (title, description, tags)
    source/           original video / project settings
    _work/            unpacked kits and temp files (disposable)
"""
import difflib, filecmp, importlib.util, io, json, os, re, shutil, subprocess, sys, time, unicodedata, warnings, zipfile
from pathlib import Path

warnings.filterwarnings("ignore")                       # pas d'avertissements techniques a l'ecran
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("YTCP_PROJECTS") or HERE / "projects")   # where the YTCP_* projects live
PROMPT_FILE = HERE / "PROMPT_TRADUCTION.md"
REALISATION_FILE = HERE / "PROMPT_REALISATION_THREEJS.md"
KIT_BASE = HERE / "kit_base"
STYLE_DIR = HERE / "style"   # STYLE.md + ref/*.jpg : le look 3D imposé à tous les chapitres
PROMPT_RECHERCHE = HERE / "PROMPT_RECHERCHE.md"   # mode « sujet » : fiche de recherche vérifiée
PROMPT_SCENARIO = HERE / "PROMPT_SCENARIO.md"     # mode « sujet » : voix off + storyboard + bible + META
PROMPT_META = HERE / "PROMPT_META.md"             # règles titre/description/tags, communes aux deux modes
WORDS_PER_SEC_LONG = 2.8   # vidéo horizontale longue : débit plus lent, le spectateur apprend (références : 2,7 à 2,85)
WORDS_PER_SEC = 3.2   # débit moyen d'une voix off française de synthèse (3,2 à 3,5 mots/s)
HARNESS_VERSION = "3"  # à incrémenter quand les correctifs du harnais changent les vidéos produites
WHISPER_MODEL = "base"
MAX_CHARS = 90                  # longueur maximale d'un bloc de sous-titre
FORMAT = "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]"
FORMAT_VERTICAL = "bestvideo[width<=720][ext=mp4]+bestaudio[ext=m4a]/best[width<=720][ext=mp4]/best[width<=720]"

def bar(done, total, label="", width=30):
    """Barre de progression sur une seule ligne."""
    frac = min(1.0, done / total) if total else 1.0
    n = int(frac * width)
    print(f"\r  [{'#' * n}{'-' * (width - n)}] {frac:4.0%} {label}".ljust(78), end="", flush=True)
    if frac >= 1:
        print()


LINE = "=" * 64


def banner(n, total, text, who=""):
    tag = f"   ({who})" if who else ""
    print(f"\n\n{LINE}\n  ETAPE {n} sur {total}  -  {text}{tag}\n{LINE}\n", flush=True)


class Pause(Exception):
    """Le programme attend que l'utilisateur fasse son etape, puis reprend tout seul."""


def todo(title, steps, then="python pipeline.py", note=None, wait=True):
    """Encadré « à toi de jouer » : ce qu'il reste à faire. Le programme ATTEND (Entrée) puis reprend tout seul,
    sans fermer la fenêtre. wait=False : il faut relancer (ex. un outil à installer puis rouvrir le terminal)."""
    print(f"\n\n{LINE}\n  >>>  A TOI DE JOUER  <<<\n  {title}\n{LINE}\n")
    for i, step in enumerate(steps, 1):
        text, path = step if isinstance(step, tuple) else (step, None)
        print(f"  {i}.  {text}")
        if path:
            print(f"        {path}")
        print()
    if note:
        print(f"  Astuce : {note}\n")
    if wait:
        print("  Quand c'est fait, reviens dans CETTE fenetre et appuie sur ENTREE :")
        print("  le programme reprend tout seul, pas besoin de le fermer ni de le relancer.")
        print(f"  (Tu peux aussi le fermer et le relancer plus tard : il reprendra ou il en est.)\n{LINE}\n")
        raise Pause()
    print(f"  Quand c'est fait, relance :     {then}\n{LINE}\n")
    raise SystemExit(0)


def wait_for_user():
    """True = on reprend, False = l'utilisateur quitte (ou pas de clavier)."""
    try:
        answer = input("  >>> Appuie sur ENTREE quand c'est fait  (ou tape Q puis ENTREE pour quitter)  > ").strip().lower()
    except EOFError:
        return False
    return answer not in ("q", "quit", "quitter", "exit")


def show_status(project):
    """Tableau d'état au démarrage : ce qui est fait, ce qui reste, et où tu en es."""
    chapters_dir = project / "chapters"
    dirs = sorted(d for d in chapters_dir.glob("ch*") if d.is_dir()) if chapters_dir.exists() else []
    n = len(dirs)
    count = lambda name: sum(1 for d in dirs if (d / name).exists())
    kits = sum(1 for d in dirs if find_kit(project, d.name))
    finals = len(list((project / "finals").glob("ch*_final.mp4"))) if (project / "finals").exists() else 0
    src = project / "source"
    if project_mode(project) == "sujet":
        rows = [("1", "Fiche de recherche (recherche.md)", answer_file(project, "recherche").exists(), ""),
                ("2", "Scenario et storyboard (scenario.txt)", (project / "chapters.json").exists(), "")]
    else:
        rows = [("1", "Video telechargee et transcrite", (src / "transcript_en.txt").exists(), ""),
                ("2", "Traduction en francais (traduction.txt)", (project / "chapters.json").exists(), "")]
    rows += [("3", "Voix off (voice.mp3 de chaque chapitre)", bool(n) and count("voice.mp3") == n, f"{count('voice.mp3')}/{n}"),
             ("4", "Sous-titres et packets", bool(n) and count("subtitles.srt") == n, f"{count('subtitles.srt')}/{n}"),
             ("5", "Kits d'animation (chNN_kit.zip)", bool(n) and kits == n, f"{kits}/{n}"),
             ("6", "Chapitres rendus en video", bool(n) and finals == n, f"{finals}/{n}"),
             ("", "Video finale (VIDEO_FINALE.mp4)", (project / "finals" / "VIDEO_FINALE.mp4").exists(), "")]
    here = next((i for i, r in enumerate(rows) if not r[2]), None)
    print(f"\n  PROJET : {project.name}\n  {'-' * 60}")
    for i, (num, label, done, detail) in enumerate(rows):
        print(f"   [{'x' if done else ' '}]  {num:>1}  {label:<42}{detail:<8}{'<-- tu en es la' if i == here else ''}")
    print(f"  {'-' * 60}")


VERTICAL_SPEC = """# FORMAT VERTICAL 9:16 (Short) — OBLIGATOIRE

La vidéo d'origine est un Short. TOUT le kit doit être pensé nativement en 9:16 vertical, dès la conception :
rien ne doit être recadré, coupé ou rogné.

- Résolution : 1080x1920 à 30 fps. Dans le code de la scène : `const W = 1080, H = 1920` (jamais 1920x1080).
- Caméra : aspect = 9/16. Ajuste le FOV / la distance pour que TOUT ce qui compte tienne dans la LARGEUR
  (en vertical, la largeur visible est ~3 fois plus petite qu'en 16:9 : un décor 3D composé en 16:9 sera coupé).
- Composition : empile verticalement (sujet principal au centre, texte/HUD en haut et en bas, schémas en colonne)
  au lieu de les étaler horizontalement. Aucun élément important ne touche les bords.
- Zone sûre : garde ~120 px de marge à gauche/droite et ~250 px en haut et en bas (interface de l'appli Shorts).
- Texte : plus gros qu'en horizontal (>= 48 px pour les labels), peu de mots par écran, rien de coupé.
- Harnais à régler pour le vertical : render_frames.py (taille de sortie 1080x1920, brouillon 540x960,
  viewport du navigateur 720x1280), index.html (canvas aspect-ratio 9/16), assemble.py (contrôle 1080x1920).
- Auto-vérification : sors des images fixes (--stills) à plusieurs moments et vérifie qu'aucun plan, objet ou
  texte n'est coupé sur les côtés.
"""


def stop(msg):
    print(f"\n>>> {msg}")
    raise SystemExit(0)


FFMPEG_HINT = "Windows : winget install ffmpeg   |   macOS : brew install ffmpeg   |   Linux : sudo apt install ffmpeg"
MODULES = [("yt_dlp", "yt-dlp", "telechargement YouTube"), ("faster_whisper", "faster-whisper", "sous-titres"),
           ("numpy", "numpy", "rendu"), ("playwright", "playwright", "rendu 3D"), ("PIL", "pillow", "planches d'images")]


def require(*modules):
    missing = [m for m in modules if importlib.util.find_spec(m) is None]
    if missing:
        todo("Il manque des outils Python : " + ", ".join(missing), wait=False, steps=
             [("Installe-les avec cette commande (dans le dossier du script) :", "pip install -r requirements.txt"),
              ("Puis installe le navigateur utilise pour le rendu 3D :", "playwright install chromium")],
             note="verifie toute l'installation d'un coup avec :  python pipeline.py --check")


def doctor():
    """python pipeline.py --check : vérifie l'installation et dit quoi faire pour chaque manque."""
    print(f"\n{LINE}\n  VERIFICATION DE L'INSTALLATION\n{LINE}\n")
    problems = []

    def line(ok, label, fix=""):
        print(f"   [{'OK' if ok else 'MANQUE'}]  {label}")
        if not ok:
            problems.append(label)
            if fix:
                print(f"            -> {fix}")

    line(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]} (3.9 ou plus requis)", "installe Python 3.9+ : https://www.python.org")
    for tool in ("ffmpeg", "ffprobe"):
        line(bool(shutil.which(tool)), f"{tool} (dans le PATH)", FFMPEG_HINT)
    for mod, pip_name, role in MODULES:
        line(importlib.util.find_spec(mod) is not None, f"{pip_name} ({role})", "pip install -r requirements.txt")
    if importlib.util.find_spec("playwright"):
        r = subprocess.run([sys.executable, "-c", "from playwright.sync_api import sync_playwright\n"
                            "import os\nwith sync_playwright() as p:\n    print(os.path.exists(p.chromium.executable_path))"],
                           capture_output=True, text=True)
        line(r.stdout.strip().endswith("True"), "navigateur Chromium de Playwright", "playwright install chromium")
    for f in (KIT_BASE / "render_frames.py", KIT_BASE / "assemble.py", KIT_BASE / "vendor" / "three" / "three.module.js", KIT_BASE / "js" / "kitlib.js", KIT_BASE / "js" / "parts.js", KIT_BASE / "sounds.py",
              PROMPT_FILE, PROMPT_RECHERCHE, PROMPT_SCENARIO, PROMPT_META, REALISATION_FILE, STYLE_DIR / "STYLE.md"):
        line(f.exists(), f"fichier {f.relative_to(HERE).as_posix()}", "re-telecharge le projet complet")
    print(f"\n  Tes projets seront dans :  {BASE}\n  (change-le avec la variable d'environnement YTCP_PROJECTS)\n")
    if problems:
        print(f"  {len(problems)} probleme(s) : corrige-les avec les commandes ci-dessus, puis relance --check.\n{LINE}\n")
    else:
        print(f"  Tout est pret. Lance :   python pipeline.py\n{LINE}\n")
    raise SystemExit(1 if problems else 0)


USAGE = """
  python pipeline.py            demarre : demande un lien YouTube ou un sujet, ou reprend un projet
  python pipeline.py --check    verifie que tout est installe
  python pipeline.py <URL>      nouveau projet a partir d'un lien YouTube
  python pipeline.py --res 2k --fps 60
                                qualite : --res 720 | 1080 (1K) | 1440 (2K), --fps 30 | 60
                                (sinon le programme te pose la question, une fois par projet)
  python pipeline.py --workers 6 --encoder nvenc
                                options de rendu (plus rapide avec une carte NVIDIA)

  Relance la meme commande apres chaque etape manuelle : le script reprend la ou il s'est arrete.
  Mode d'emploi complet : README.md
"""


# ───────────────────────── projets ─────────────────────────

def clean_title(title):
    """Nom de dossier sûr : lettres/chiffres ASCII et _ seulement (pas de #, espaces, accents, parenthèses…
    qui font échouer ffmpeg ou d'autres outils)."""
    title = re.sub(r"#\S+", "", title)   # hashtags
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    title = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")
    return title[:60].rstrip("_") or "video"


def choose_project():
    """Retourne (projet, None) pour reprendre un projet, ou (None, texte) : URL YouTube ou sujet libre."""
    projects = sorted(p for p in BASE.glob("YTCP_*") if p.is_dir())
    print(f"\n{LINE}\n  QUE VEUX-TU FAIRE ?\n{LINE}\n")
    print("   A.  Refaire une video YouTube en francais")
    print("         -> colle son lien (https://...)\n")
    print("   B.  Creer une video a partir d'un sujet")
    print("         -> ecris le sujet, par exemple :  comment fonctionne un moteur electrique\n")
    if projects:
        print("   C.  Reprendre un projet : tape son numero\n")
        for i, p in enumerate(projects, 1):
            print(f"         {i}.  {p.name}")
        print()
    while True:
        choice = input("  Ta reponse  > ").strip().strip("\"'").strip()
        if choice.lower().startswith(("http://", "https://")):
            return None, choice
        if choice.isdigit() and 1 <= int(choice) <= len(projects):
            return projects[int(choice) - 1], None
        if len(choice) >= 4 and not choice.isdigit():
            return None, choice
        print("\n  Je n'ai pas compris. Tape un lien (https://...), un sujet (4 lettres au moins)"
              + (" ou le numero d'un projet.\n" if projects else ".\n"))


def video_info(project):
    path = project / "source" / "video_info.txt"
    info = dict(l.split("=", 1) for l in path.read_text(encoding="utf-8").splitlines() if "=" in l) if path.exists() else {}
    return info


def project_mode(project):
    """« video » (refaire une vidéo YouTube) ou « sujet » (créer une vidéo à partir d'un sujet)."""
    return video_info(project).get("MODE", "video")


def vertical_of(project):
    if project_mode(project) == "sujet":
        return video_info(project).get("VERTICAL") == "1"
    return is_vertical(project / "source" / "source_video.mp4")


BRIEF_TEMPLATE = """# DESCRIPTION DE TA VIDEO  (les lignes qui commencent par # sont ignorees)
#
# Ecris ici, avec tes mots, ce que tu veux dans CETTE video. Plus c'est precis, plus le resultat te ressemble.
# Tu peux parler de :
#   - ce que tu veux montrer ou expliquer, et dans quel ordre
#   - a qui tu t'adresses (debutants, bricoleurs, professionnels...)
#   - comment la video COMMENCE et comment elle SE TERMINE
#   - ce qu'il faut absolument inclure (dimensionnements, prix, cas particulier...) ou eviter
#   - le ton voulu (serieux, leger...)
#
# Exemple :
#   Je veux montrer comment on rend une maison isolee autonome en electricite, en la construisant
#   piece par piece : la cabane, les panneaux sur le toit, le regulateur, les batteries, l'onduleur,
#   les cables et les protections. On montre comment dimensionner (combien de panneaux et de batteries
#   selon la consommation), l'hiver et le budget. La video commence par la cabane allumee en pleine nuit,
#   et se termine en revenant sur cette image.
#
# Autre exemple (type installation) :
#   Notre maison est trop loin de la ville, mais on veut de l'electricite comme en ville. Le soleil est notre
#   meilleure source : on monte 3 panneaux de 455 W sur le toit, d'abord les fixations. Maintenant qu'on produit,
#   il faut stocker : on construit la petite cabane des batteries... On ne veut aucune explication de l'interieur
#   des panneaux ou des batteries, aucune histoire : juste le chantier.
#
# Ecris ta description sous cette ligne, puis ENREGISTRE le fichier (Ctrl+S) :

"""


def read_brief(project):
    """Description libre de la video (brief.txt, lignes # ignorees). Chaine vide s'il n'y en a pas."""
    f = project / "brief.txt"
    if not f.exists():
        return ""
    lines = [l.rstrip() for l in f.read_text(encoding="utf-8-sig", errors="replace").splitlines() if not l.lstrip().startswith("#")]
    return "\n".join(lines).strip()


def ask_brief(project):
    """Question 4 : l'utilisateur decrit ce qu'il veut dans la video (facultatif)."""
    print("\n  Question 5 sur 5  -  Ce que tu veux dans cette video (facultatif, tres utile)\n"
          "       Decris en quelques phrases ce que tu veux montrer, a qui tu t'adresses, comment la video\n"
          "       commence et comment elle se termine, ce qu'il faut absolument inclure (prix, dimensionnement...).\n"
          "       Plus c'est precis, plus la video te ressemble.\n"
          "       1 = Je l'ecris maintenant (un fichier texte s'ouvre)\n"
          "       2 = Pas de description, l'IA choisit l'angle   <- par defaut\n")
    if input("  Ton choix [2]  > ").strip() != "1":
        return
    f = project / "brief.txt"
    if not f.exists():
        f.write_text(BRIEF_TEMPLATE, encoding="utf-8")
    try:
        if os.name == "nt":
            os.startfile(str(f))
        else:
            raise OSError
        print("\n  Le fichier s'est ouvert : ecris ta description, ENREGISTRE (Ctrl+S) et reviens ici.")
    except OSError:
        print(f"\n  Ouvre ce fichier, ecris ta description et enregistre-le :\n      {f}")
    input("  Quand c'est enregistre, appuie sur ENTREE  > ")
    brief = read_brief(project)
    print(f"  >> Description notee ({len(brief.split())} mots)." if brief else "  >> Fichier vide : l'IA choisira l'angle.")
    if len(brief) > 4000:
        print("  ! Elle est tres longue : les points les plus importants doivent venir en premier.")


def step_subject(subject):
    """Crée (ou reprend) le projet d'un sujet : demande le format et la durée visée une seule fois."""
    project = BASE / f"YTCP_{clean_title(subject)}"
    info_file = project / "source" / "video_info.txt"
    if info_file.exists() and project_mode(project) != "sujet":
        raise SystemExit(f"Le dossier {project.name} existe deja pour une video YouTube : reformule le sujet.")
    for sub in ("source", "chapters", "finals", "_work"):
        (project / sub).mkdir(parents=True, exist_ok=True)
    if not info_file.exists():
        print(f"\n{LINE}\n  NOUVEAU PROJET : {subject}\n{LINE}")
        print("\n  Question 1 sur 5  -  Format de la video\n"
              "       1 = Short vertical 9:16 (YouTube Shorts, TikTok)   <- par defaut\n"
              "       2 = Video horizontale 16:9\n")
        vertical = input("  Ton choix [1]  > ").strip() != "2"
        default = 120 if vertical else 480
        print("\n  Question 2 sur 5  -  Duree visee, en secondes\n"
              f"       conseil : 60 a 120 pour un Short, 300 a 900 pour une video horizontale\n")
        raw = input(f"  Ta duree [{default}]  > ").strip()
        duration = int(raw) if raw.isdigit() and 15 <= int(raw) <= 1800 else default
        print("\n  Question 3 sur 5  -  Niveau de detail du storyboard\n"
              "       1 = Normal   : economique, conseille pour un premier essai   <- par defaut\n"
              "       2 = Maximum  : le plus precis, plus long a ecrire et a animer (consomme plus de jetons)\n")
        detail = "max" if input("  Ton choix [1]  > ").strip() == "2" else "normal"
        print("\n  Question 4 sur 5  -  Type de video\n"
              "       1 = Explication : on montre comment ca marche, avec des histoires et des idees recues   <- par defaut\n"
              "       2 = Installation pas a pas : on suit un chantier de bout en bout (materiel, ordre, branchements),\n"
              "           sans expliquer le fonctionnement interne ni raconter d'histoires\n")
        kind = "installation" if input("  Ton choix [1]  > ").strip() == "2" else "explication"
        info_file.write_text(f"TITLE={subject}\nCHANNEL=\nURL=\nVERTICAL={int(vertical)}\nMODE=sujet\nDUREE={duration}\n"
                             f"DETAIL={detail}\nTYPE={kind}\n", encoding="utf-8")
        ask_brief(project)
        print("\n  C'est note. (Tu pourras changer le niveau de detail avant l'etape scenario :\n"
              "   ligne DETAIL= du fichier source/video_info.txt du projet, puis relance.)")
    print(f"\n  Dossier du projet :  {project}")
    return project


def check_tools():
    missing = [tool for tool in ("ffmpeg", "ffprobe") if not shutil.which(tool)]
    if missing:
        todo(f"{' et '.join(missing)} n'est pas installe (ou pas dans le PATH)",
             [("Installe ffmpeg (il contient ffprobe) :", FFMPEG_HINT),
              "Ferme puis rouvre ton terminal, pour que le PATH soit pris en compte."],
             wait=False, note="verifie toute l'installation d'un coup avec :  python pipeline.py --check")


# ───────────────────── étape 1 : téléchargement ─────────────────────

def silence_crash_dialogs():
    """Windows : un programme qui plante (ex. un Deno casse, code 0xC0000005) ouvre une fenetre
    d'erreur qui BLOQUE tout. On la desactive pour ce programme et ses enfants (yt-dlp, ffmpeg...) :
    le programme fautif s'arrete en silence et on passe a l'alternative."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)  # critical errors, crash box, open-file box
        except Exception:
            pass


_JS = None   # (arguments yt-dlp, environnement) calcules une fois


def js_setup():
    """yt-dlp utilise un moteur JavaScript (Node, Deno, Bun) pour lire YouTube. On prend le premier qui
    FONCTIONNE (Node d'abord) ; un moteur casse est simplement retire du PATH de yt-dlp (rien n'est
    desinstalle, rien n'est demande). Aucun moteur : yt-dlp continue sans (suffisant pour nos formats)."""
    global _JS
    if _JS is None:
        args, broken = [], []
        for name in ("node", "bun", "deno"):
            if not shutil.which(name):
                continue
            try:
                r = subprocess.run([name, "--version"], capture_output=True, text=True, timeout=15)
                version = re.search(r"(\d+)\.", r.stdout or "")
                good = r.returncode == 0 and bool(version) and not (name == "node" and int(version.group(1)) < 20)
            except (OSError, subprocess.SubprocessError):
                good = False
            if good:
                args = ["--js-runtimes", name]
                break
            broken.append(name)
        env = dict(os.environ)
        if broken:
            exts = [e.lower() for e in os.environ.get("PATHEXT", ".EXE").split(os.pathsep)] + [""]
            keep = [d for d in env.get("PATH", "").split(os.pathsep)
                    if not any((Path(d) / f"{b}{e}").exists() for b in broken for e in exts)]
            env["PATH"] = os.pathsep.join(keep)
        _JS = (args, env)
    return _JS


def yt_dlp(*args, capture=False):
    """Lance yt-dlp. Si la 1re tentative echoue, une 2e est faite sans moteur JavaScript : on ne
    s'arrete que si les deux echouent."""
    js_args, env = js_setup()
    # --quiet : on ne garde que la ligne de progression ; les avertissements inoffensifs sont filtres
    base = [sys.executable, "-W", "ignore", "-m", "yt_dlp", "--no-playlist", "--quiet", "--no-warnings", "--color", "never",
            "--progress", "--progress-template",
            "download:  Telechargement : %(progress._percent_str)s   %(progress._speed_str)s   reste %(progress._eta_str)s",
            "--encoding", "utf-8"]
    errors = ""
    plans = [js_args, []] if js_args else [[]]
    blocked_wait = 0
    i = 0
    while i < len(plans):
        r = subprocess.run([*base, *plans[i], *args], stdout=subprocess.PIPE if capture else None,
                           stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=env)
        if r.returncode == 0:
            print()
            return r.stdout
        errors = "\n".join(l for l in (r.stderr or "").splitlines()
                           if l.strip() and not l.startswith(("Deprecated Feature", "WARNING")))
        i += 1
        if i < len(plans):
            print("\n  Premiere tentative echouee : nouvel essai avec une autre configuration...")
        elif blocked_wait < 2 and re.search(r"HTTP Error (403|429)|Too Many Requests|rate", errors, re.I):
            blocked_wait += 1   # YouTube limite temporairement : on patiente, puis on reessaie tout seul
            print(f"\n  YouTube ralentit les telechargements pour le moment. Pause de 25 secondes, puis nouvel essai ({blocked_wait}/2)...")
            time.sleep(25)
            plans += [js_args, []] if js_args else [[]]
    if errors:
        print("\n  Message de yt-dlp :\n    " + errors.replace("\n", "\n    ")[:1500])
    blocked = bool(re.search(r"HTTP Error (403|429)|Too Many Requests", errors, re.I))
    todo("Le telechargement YouTube a echoue" + (" : YouTube bloque temporairement" if blocked else " (meme apres plusieurs essais)"),
         (["Attends quelques minutes (YouTube limite les telechargements trop rapproches), puis appuie sur ENTREE."] if blocked else [])
         + [("Mets yt-dlp a jour (YouTube change souvent) :", 'pip install -U "yt-dlp[default]"'),
            "Verifie que le lien est correct et que la video est publique (pas privee, pas bloquee dans ton pays)."],
         note="si le probleme continue, installe Node.js (https://nodejs.org) : yt-dlp s'en sert pour lire YouTube.")


def stamp(s):
    return f"{int(s // 60):02d}:{s % 60:05.2f}"


def transcribe_en(wav, target):
    from faster_whisper import WhisperModel
    print(f"Chargement du modèle Whisper « {WHISPER_MODEL} »…", flush=True)
    model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(wav), language="en", vad_filter=True)
    print(f"Transcription ({info.duration / 60:.1f} min d'audio)…", flush=True)
    part = target.with_suffix(".part")
    with open(part, "w", encoding="utf-8") as f:
        for s in segments:
            f.write(f"[{stamp(s.start)} -> {stamp(s.end)}] ({s.start:.2f}-{s.end:.2f}) {s.text.strip()}\n")
            f.flush()
            bar(s.end, info.duration, f"{stamp(s.end)} / {stamp(info.duration)}")
        bar(1, 1, "termine")
    part.replace(target)   # le fichier final n'existe que s'il est complet


def step_download(url):
    """Crée (ou reprend) le projet de cette URL et télécharge/transcrit ce qui manque."""
    require("yt_dlp")
    print("\n  Lecture des informations de la video...")
    info = (yt_dlp("--print", "%(title)s|||%(channel)s|||%(width)s|||%(height)s", url, capture=True)
            .strip().splitlines()[0].split("|||"))
    title, channel = info[0].strip(), (info[1].strip() if len(info) > 1 else "")
    w, h = (info + ["", ""])[2:4]
    vertical = "/shorts/" in url or (w.isdigit() and h.isdigit() and int(h) > int(w))
    project = BASE / f"YTCP_{clean_title(title)}"
    for sub in ("source", "chapters", "finals", "_work"):
        (project / sub).mkdir(parents=True, exist_ok=True)
    print(f"\n  Projet :  {project.name}")
    (project / "source" / "video_info.txt").write_text(
        f"TITLE={title}\nCHANNEL={channel}\nURL={url}\nVERTICAL={int(vertical)}\n", encoding="utf-8")
    ensure_source(project)
    return project


def tidy(project):
    """Supprime les anciens dossiers vides des versions précédentes du pipeline."""
    for name in ("model", "chapters_zips", "kits_zips", "kits_extracted", "finals_mp4", "packets_zips"):
        d = project / name
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    for sub in ("source", "chapters", "finals", "_work"):
        (project / sub).mkdir(exist_ok=True)


def ensure_source(project):
    """Vidéo + audio + transcription EN : ne refait que ce qui manque."""
    if project_mode(project) == "sujet":
        return
    if not (project / "source" / "transcript_en.txt").exists():
        banner(1, 6, "Telechargement de la video et transcription", "automatique, quelques minutes")
        print("  Tu peux laisser tourner : le script s'arrete tout seul quand c'est a toi de jouer.")
    source = project / "source"
    video, wav, transcript = source / "source_video.mp4", source / "source_audio.wav", source / "transcript_en.txt"
    if not video.exists():
        url = video_info(project).get("URL")
        if not url:
            raise SystemExit("source_video.mp4 absente et aucune URL connue : relancer avec l'URL en argument.")
        vertical = video_info(project).get("VERTICAL") == "1"
        if vertical:
            print("Video verticale (Short) detectee : format 9:16")
        yt_dlp("-f", FORMAT_VERTICAL if vertical else FORMAT, "--merge-output-format", "mp4", "--remux-video", "mp4",
               "-o", str(source / "source_video.%(ext)s"), url.strip())
    if not wav.exists():
        print("Extraction de l'audio (ffmpeg)…", flush=True)
        part = source / "source_audio.part.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(part)],
                       check=True)
        part.replace(wav)
    if not transcript.exists():
        transcribe_en(wav, transcript)


# ───────────────────── étape 2 : traduction (manuelle) ─────────────────────

MARK = re.compile(r"^\[\[\s*(ch\d+[\w-]*)\s*\|\s*(.*?)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\]\]\s*$", re.I | re.M)


def meta_field(block, name, stop):
    m = re.search(rf"^\s*{name}\s*:\s*(.*?)(?=^\s*(?:{stop})\s*:|\Z)", block, re.M | re.S | re.I)
    return m.group(1).strip() if m else ""


def write_publication(project, block):
    names = "TITRE|TITRES_ALTERNATIFS|MINIATURE|DESCRIPTION|TAGS"
    f = {n: meta_field(block, n, names) for n in names.split("|")}
    out = project / "finals" / "PUBLICATION.txt"
    out.parent.mkdir(exist_ok=True)
    parts = [("TITRE", f["TITRE"] or "(manquant)")]
    if f["TITRES_ALTERNATIFS"]:
        parts.append(("TITRES ALTERNATIFS (a tester)", f["TITRES_ALTERNATIFS"]))
    if f["MINIATURE"]:
        parts.append(("MINIATURE", f["MINIATURE"]))
    parts += [("DESCRIPTION", f["DESCRIPTION"] or "(manquante)"), ("TAGS (a coller tels quels)", f["TAGS"] or "(manquants)")]
    text = "\n\n".join(f"{k}\n{v}" for k, v in parts) + "\n"
    if not out.exists() or out.read_text(encoding="utf-8") != text:
        out.write_text(text, encoding="utf-8")
    print(f"  titre/description/tags : {out}")


def cut_meta(project, raw, name):
    """Retire le bloc [[META]] de la réponse de l'IA et l'écrit dans finals/PUBLICATION.txt."""
    meta = re.search(r"\[\[META\]\](.*?)(?:\[\[/META\]\]|\Z)", raw, re.S | re.I)
    if meta:   # titre / description / tags : hors des chapitres
        raw = raw[:meta.start()] + raw[meta.end():]
        write_publication(project, meta.group(1))
    else:
        print(f"  ! {name} : pas de bloc [[META]] (titre/description/tags) : demande-le a l'IA.")
    return raw


def sync_translation(project):
    """traduction.txt (réponse de l'IA) -> chapters.json + chapters/<id>/voice.txt."""
    src = answer_file(project, "traduction")
    if not src.exists():
        return
    raw = cut_meta(project, src.read_text(encoding="utf-8-sig").replace("```", ""), "traduction.txt")
    marks = list(MARK.finditer(raw))
    if not marks:
        raise SystemExit("traduction.txt : aucun marqueur [[ch01 | titre | début | fin]] trouvé.")
    chapters = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
        text = raw[m.end():end].strip()
        if not text:
            raise SystemExit(f"traduction.txt : le chapitre {m.group(1)} est vide.")
        cid = m.group(1).lower()
        chapters.append({"id": cid, "title": m.group(2), "start": float(m.group(3)), "end": float(m.group(4))})
        voice = project / "chapters" / cid / "voice.txt"
        voice.parent.mkdir(parents=True, exist_ok=True)
        if not voice.exists() or voice.read_text(encoding="utf-8") != text + "\n":
            voice.write_text(text + "\n", encoding="utf-8")
    new = json.dumps(chapters, ensure_ascii=False, indent=2)
    path = project / "chapters.json"
    if not path.exists() or path.read_text(encoding="utf-8-sig") != new:
        path.write_text(new, encoding="utf-8")
    print(f"traduction.txt : {len(chapters)} chapitres")


def load_chapters(project):
    path = project / "chapters.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    seen = set()
    for c in data:
        if not re.fullmatch(r"ch\d+[\w-]*", c["id"], re.I) or c["id"] in seen:
            raise SystemExit(f"id invalide ou en double : {c['id']}")
        if not float(c["end"]) > float(c["start"]) >= 0:
            raise SystemExit(f"{c['id']} : start/end incohérents")
        seen.add(c["id"])
    return data


def pick_mode(text, mode):
    """Garde les blocs {{#VIDEO}}…{{/VIDEO}} ou {{#SUJET}}…{{/SUJET}} du mode demandé, retire les autres."""
    keep, drop = ("VIDEO", "SUJET") if mode == "video" else ("SUJET", "VIDEO")
    text = re.sub(r"\{\{#%s\}\}\n?.*?\{\{/%s\}\}\n?" % (drop, drop), "", text, flags=re.S)
    return re.sub(r"\{\{[#/]%s\}\}\n?" % keep, "", text)


def pick_block(text, name, keep):
    """Garde (ou retire) le bloc {{#NOM}}…{{/NOM}}."""
    if keep:
        return re.sub(r"\{\{[#/]%s\}\}\n?" % name, "", text)
    return re.sub(r"\{\{#%s\}\}\n?.*?\{\{/%s\}\}\n?" % (name, name), "", text, flags=re.S)


def rate_for(project):
    """Débit de voix visé (mots/s) : plus lent pour une vidéo horizontale (longue) que pour un Short."""
    return WORDS_PER_SEC if video_info(project).get("VERTICAL") == "1" else WORDS_PER_SEC_LONG


def install_of(project):
    """Vidéo d'installation pas à pas (TYPE=installation) plutôt que d'explication du fonctionnement."""
    return video_info(project).get("TYPE") == "installation"


def read_prompt(path, vertical=None, rate=None, install=None):
    """Lit un prompt et y insère les règles META communes, le débit de la voix et les blocs propres au format
    ({{#SHORT}} pour un Short vertical, {{#LONG}} pour une vidéo horizontale)."""
    if not path.exists():
        raise SystemExit(f"Prompt introuvable : {path}")
    text = path.read_text(encoding="utf-8")
    if "{{META}}" in text:
        text = text.replace("{{META}}", PROMPT_META.read_text(encoding="utf-8").strip())
    if vertical is not None:
        text = pick_block(pick_block(text, "SHORT", vertical), "LONG", not vertical)
    if install is not None:
        text = pick_block(pick_block(text, "INSTALL", install), "EXPLIC", not install)
    text = text.replace("{{RATE}}", f"{rate or WORDS_PER_SEC:g}".replace(".", ","))
    return text


def brief_block(project):
    brief = read_brief(project)
    if not brief:
        return ""
    return ("\nCONSIGNES DE L'AUTEUR (ce que je veux dans CETTE vidéo : à suivre en priorité, voir la section « Consignes de l'auteur » plus haut) :\n"
            + brief + "\n")


def params_block(project):
    info = video_info(project)
    vertical = info.get("VERTICAL") == "1"
    dur = int(info.get("DUREE", "120"))
    wps = rate_for(project)
    rate = f"{wps:g}".replace(".", ",")
    return (f"SUJET : {info.get('TITLE', '?')}\n"
            f"FORMAT : {'SHORT vertical 9:16' if vertical else 'vidéo horizontale 16:9'}\n"
            f"DURÉE VISÉE : {dur} secondes ({dur // 60} min {dur % 60:02d} s)\n"
            f"NOMBRE TOTAL DE MOTS DE VOIX OFF VISÉ : environ {round(dur * wps)} "
            f"(débit {rate} mots par seconde)\n"
            f"TYPE DE VIDÉO : {'INSTALLATION pas à pas (un chantier du début à la fin, sans explication du fonctionnement interne)' if install_of(project) else 'EXPLICATION de comment ça marche'}\n"
            f"NIVEAU DE DÉTAIL DU STORYBOARD : {'MAXIMUM' if info.get('DETAIL', 'max') == 'max' else 'NORMAL (économique)'}\n"
            + brief_block(project))


def answer_file(project, stem):
    """Fichier rendu par l'IA : tolère .md, .txt, .markdown (et un nom du genre « recherche (1).md »)."""
    for ext in ("md", "txt", "markdown"):
        f = project / f"{stem}.{ext}"
        if f.exists():
            return f
    others = sorted((f for f in project.glob(f"{stem}*") if f.suffix.lower() in (".md", ".txt", ".markdown")),
                    key=lambda f: f.stat().st_mtime, reverse=True)
    return others[0] if others else project / f"{stem}.{'md' if stem == 'recherche' else 'txt'}"


def need_research(project):
    out = project / "A_rechercher.txt"
    text = read_prompt(PROMPT_RECHERCHE, vertical=vertical_of(project), install=install_of(project)) + "\n\n---\nSUJET À RECHERCHER\n\n" + params_block(project)
    if not out.exists() or out.read_text(encoding="utf-8") != text:
        out.write_text(text, encoding="utf-8")
    todo("Etape 2a - La recherche (avec une IA connectee au web)",
         [("Ouvre ce fichier et copie TOUT son contenu :", out),
          "Colle-le dans une IA AVEC LA RECHERCHE WEB ACTIVEE (Claude, ChatGPT, Gemini... mode recherche / Deep Research).",
          ("L'IA doit te rendre un FICHIER recherche.md : telecharge-le et mets-le dans ce dossier :", project)],
         note="si l'IA a repondu dans le chat, copie sa reponse dans un fichier recherche.md au meme endroit. "
              "Survole la fiche : c'est elle qui garantit que la video ne dit rien de faux.")


def need_scenario(project):
    research = answer_file(project, "recherche").read_text(encoding="utf-8-sig").strip()
    if len(research) < 500:
        raise SystemExit("\n  ! recherche.md est presque vide : enregistre-y la fiche COMPLETE donnee par l'IA, puis relance.\n")
    style = STYLE_DIR / "STYLE.md"
    out = project / "A_ecrire.txt"
    out.write_text(
        read_prompt(PROMPT_SCENARIO, vertical=vertical_of(project), rate=rate_for(project), install=install_of(project)) + "\n\n---\nPARAMÈTRES\n\n" + params_block(project) +
        "\n---\nFICHE DE RECHERCHE (vérifiée : c'est ta seule source de faits)\n\n" + research +
        "\n\n---\nSTYLE VISUEL IMPOSÉ (les images de référence citées dans ce texte ne te sont pas fournies : "
        "fie-toi à la description)\n\n" + (style.read_text(encoding="utf-8") if style.exists() else "(non fourni)") + "\n",
        encoding="utf-8")
    todo("Etape 2b - Le scenario et le storyboard",
         [("Ouvre ce fichier et copie TOUT son contenu :", out),
          "Colle-le dans une IA (prends la plus puissante : c'est ici que se joue la qualite de la video).",
          ("L'IA doit te rendre un FICHIER scenario.txt : telecharge-le et mets-le dans ce dossier :", project)],
         note="si la reponse est coupee, ecris « continue » et mets les morceaux bout a bout dans scenario.txt.")


MARK_S = re.compile(r"^\[\[\s*(ch\d+[\w-]*)\s*\|\s*(.*?)\s*\|\s*([\d.,]+)\s*\]\]\s*$", re.I | re.M)
BEAT = re.compile(r'^#{2,4}\s*B(\d+)\s*[—–:\-]+\s*[«"“]\s*(.+?)\s*[»"”]\s*$', re.M)


def sync_scenario(project):
    """scenario.txt (réponse de l'IA) -> bible.md + chapters.json + chapters/<id>/voice.txt + storyboard_ia.md."""
    src = answer_file(project, "scenario")
    if not src.exists():
        return
    raw = src.read_text(encoding="utf-8-sig").replace("```", "")
    raw = re.sub(r"^\s*\[\[SUITE\]\]\s*$", "", raw, flags=re.M | re.I)
    raw = cut_meta(project, raw, "scenario.txt")
    bible = re.search(r"\[\[BIBLE\]\](.*?)(?:\[\[/BIBLE\]\]|(?=^\[\[ch\d))", raw, re.S | re.I | re.M)
    if not bible or len(bible.group(1).strip()) < 100:
        raise SystemExit("scenario.txt : bloc [[BIBLE]] … [[/BIBLE]] manquant ou vide : demande-le a l'IA.")
    raw = raw[:bible.start()] + raw[bible.end():]
    bible_text = bible.group(1).strip() + "\n"
    if not (project / "bible.md").exists() or (project / "bible.md").read_text(encoding="utf-8") != bible_text:
        (project / "bible.md").write_text(bible_text, encoding="utf-8")
    marks = list(MARK_S.finditer(raw))
    if not marks:
        raise SystemExit("scenario.txt : aucun marqueur [[ch01 | titre | duree]] trouve.")
    chapters, t0, total_words = [], 0.0, 0
    print(f"\n  scenario.txt : {len(marks)} chapitres")
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
        body = raw[m.end():end].strip()
        cid, title = m.group(1).lower(), m.group(2)
        target = float(m.group(3).replace(",", "."))
        parts = re.split(r"^\s*\**\s*STORYBOARD\s*\**\s*:\s*\**\s*$", body, maxsplit=1, flags=re.M | re.I)
        if len(parts) < 2 or not parts[1].strip():
            raise SystemExit(f"scenario.txt : chapitre {cid} sans STORYBOARD: (voix et storyboard attendus).")
        voice = " ".join(re.sub(r"^\s*\**\s*VOIX\s*\**\s*:\s*\**\s*", "", parts[0], flags=re.I).split())
        storyboard = parts[1].strip()
        if not voice:
            raise SystemExit(f"scenario.txt : chapitre {cid} sans texte de voix (VOIX:).")
        beats = BEAT.findall(storyboard)
        if not beats:
            raise SystemExit(f"scenario.txt : chapitre {cid} : aucun beat « ### B1 — « premiers mots » » trouve.")
        words = len(voice.split())
        total_words += words
        est = words / rate_for(project)
        flag = "" if abs(est - target) <= 0.2 * target else "   <-- loin de la duree visee"
        print(f"    {cid} : {words:3d} mots ~{est:4.0f} s (vise {target:.0f} s), {len(beats)} beats{flag}")
        if "|" in voice or "[[" in voice:
            print(f"    ! {cid} : la voix contient « | » ou « [[ » : a retirer.")
        chapters.append({"id": cid, "title": title, "start": round(t0, 2), "end": round(t0 + max(target, 1.0), 2)})
        t0 += max(target, 1.0)
        folder = project / "chapters" / cid
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in (("voice.txt", voice + "\n"), ("storyboard_ia.md", storyboard + "\n")):
            f = folder / name
            if not f.exists() or f.read_text(encoding="utf-8") != content:
                f.write_text(content, encoding="utf-8")
    want = int(video_info(project).get("DUREE", "0") or 0)
    print(f"    total : {total_words} mots ~{total_words / WORDS_PER_SEC:.0f} s" + (f" (vise {want} s)" if want else ""))
    new = json.dumps(chapters, ensure_ascii=False, indent=2)
    path = project / "chapters.json"
    if not path.exists() or path.read_text(encoding="utf-8-sig") != new:
        path.write_text(new, encoding="utf-8")


def need_translation(project):
    if not PROMPT_FILE.exists():
        raise SystemExit(f"Prompt introuvable : {PROMPT_FILE}")
    info = video_info(project)
    transcript = (project / "source" / "transcript_en.txt").read_text(encoding="utf-8")
    header = (f"Vidéo d'origine : « {info.get('TITLE', '?')} » (à titre d'information : ne reprends NI ce titre NI son angle pour ton propre titre, "
              f"pars de ton script)\n"
              f"Nom de la chaîne d'origine à effacer de partout : « {info.get('CHANNEL') or '(inconnu)'} »\n"
              + ("Format : SHORT vertical (moins d'une minute) : 1 à 3 chapitres courts.\n" if info.get("VERTICAL") == "1" else "")
              + "\n")
    out = project / "A_traduire.txt"
    out.write_text(read_prompt(PROMPT_FILE) + "\n\n---\n" + header +
                   "TRANSCRIPTION ANGLAISE (horodatage = secondes de la vidéo source) :\n\n" + transcript,
                   encoding="utf-8")
    todo("Etape 2 - La traduction en francais",
         [("Ouvre ce fichier et copie TOUT son contenu :", out),
          "Colle-le dans une IA (Claude, ChatGPT, Gemini...).",
          ("L'IA doit te rendre un FICHIER traduction.txt : telecharge-le et mets-le dans ce dossier :", project)],
         note="si l'IA a repondu dans le chat, copie sa reponse dans un fichier traduction.txt au meme endroit. "
              "Relis la traduction avant de continuer : le prompt demande de retirer sponsors, nom de chaine et appels a s'abonner.")


# ───────────────────── étape 4 : préparation des chapitres ─────────────────────

def newer(source, target):
    return source.exists() and target.exists() and source.stat().st_mtime > target.stat().st_mtime


def is_vertical(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    except ValueError:
        return False
    return h > w


def extract_frames(video, frames, start, end):
    size = ("scale=720:-2" if is_vertical(video) else "scale=1280:-1") + ",format=yuvj420p"  # JPEG exige du full-range
    if any(frames.glob("*.jpg")):
        print("  [SKIP] frames/")
        return
    tmp = frames.with_name("frames.tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    base = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(end - start), "-i", str(video)]
    subprocess.run([*base, "-vf", f"select='gt(scene,0.25)',{size}", "-fps_mode", "vfr", "-q:v", "2",
                    str(tmp / "ref_%03d.jpg")], check=True)
    if not any(tmp.glob("*.jpg")):   # pas de changement de plan : ~1 image / 3 s (au moins 8 images)
        fps = max(0.33, 8 / max(1.0, end - start))
        subprocess.run([*base, "-vf", f"fps={fps:.3f},{size}", "-q:v", "2", str(tmp / "sup_%03d.jpg")], check=True)
    if not any(tmp.glob("*.jpg")):   # chapitre très court : une image au milieu
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str((start + end) / 2), "-i", str(video),
                        "-frames:v", "1", "-vf", size, str(tmp / "sup_001.jpg")], check=True)
    shutil.rmtree(frames, ignore_errors=True)
    tmp.rename(frames)
    print(f"  frames/ : {len(list(frames.glob('*.jpg')))} images")


def sheet_layout(n):
    """n images -> (nombre de planches, images par planche) : 3 à 6 images par planche."""
    sheets = max(1, -(-n // 6))
    return sheets, -(-n // sheets)


def make_sheets(folder, vertical):
    """Regroupe frames/*.jpg en planches numérotées planche_NN.jpg (l'IA lit 1 image au lieu de N)."""
    frames = sorted((folder / "frames").glob("*.jpg"))
    old = sorted(folder.glob("planche_*.jpg"))
    if not frames:
        return []
    if old and not any(newer(f, old[0]) for f in frames) and not any(newer(f, o) for f in frames for o in old):
        return old
    for o in old:
        o.unlink()
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("  ! Pillow absent (pip install pillow) : pas de planches, l'IA lira les images une par une.")
        return []
    sheets, per = sheet_layout(len(frames))
    cols = 3 if vertical else 2
    tw = 440 if vertical else 700
    try:
        font = ImageFont.truetype("arialbd.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    made = []
    for k in range(sheets):
        group = frames[k * per:(k + 1) * per]
        tiles = []
        for j, f in enumerate(group):
            im = Image.open(f).convert("RGB")
            im = im.resize((tw, round(im.height * tw / im.width)))
            d = ImageDraw.Draw(im)
            label = f"{k * per + j + 1}"
            d.rectangle([0, 0, 24 + 22 * len(label), 46], fill=(0, 0, 0))
            d.text((10, 4), label, fill=(255, 220, 60), font=font)
            tiles.append(im)
        th = max(t.height for t in tiles)
        rows = -(-len(tiles) // cols)
        sheet = Image.new("RGB", (cols * tw + (cols - 1) * 6, rows * th + (rows - 1) * 6), (20, 20, 20))
        for j, t in enumerate(tiles):
            sheet.paste(t, ((j % cols) * (tw + 6), (j // cols) * (th + 6)))
        target = folder / f"planche_{k + 1:02d}.jpg"
        sheet.save(target, quality=88)
        made.append(target)
    print(f"  planches : {len(made)} ({len(frames)} images)")
    return made


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def norm(word):
    return re.sub(r"\W", "", word.lower())


def align(text, heard):
    """Le texte affiché est celui de voice.txt ; Whisper ne fournit que les temps."""
    words = text.split()
    times = [None] * len(words)
    sm = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(h[0]) for h in heard], autojunk=False)
    matched = 0
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (heard[b + k][1], heard[b + k][2])
            matched += 1
    ratio = matched / max(1, len(words))
    i = 0
    while i < len(words):   # mots non reconnus : répartis entre les voisins connus
        if times[i] is None:
            j = i
            while j < len(words) and times[j] is None:
                j += 1
            left = times[i - 1][1] if i else heard[0][1]
            right = times[j][0] if j < len(words) else heard[-1][2]
            step = max(0.0, right - left) / (j - i)
            for k in range(i, j):
                times[k] = (left + step * (k - i), left + step * (k - i + 1))
            i = j
        else:
            i += 1
    return [(w, s, e) for w, (s, e) in zip(words, times)], ratio


def blocks(words):
    out, cur = [], []
    for w in words:
        if cur and len(" ".join(x[0] for x in cur + [w])) > MAX_CHARS:
            out.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.!?…]$", w[0]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [(b[0][1], b[-1][2], " ".join(x[0] for x in b)) for b in out]


def spread(text, start, end):
    """Plan B : répartit les mots du texte sur [start, end] au prorata de leur longueur."""
    words = text.split()
    total = sum(len(w) + 1 for w in words)
    out, t = [], start
    for w in words:
        d = (end - start) * (len(w) + 1) / total
        out.append((w, t, t + d))
        t += d
    return out


def make_srt(model, mp3, text, target):
    print("  sous-titres : alignement Whisper FR…", flush=True)
    # PAS d'initial_prompt : lui donner le texte complet fait sauter ou inventer des mots à Whisper
    segments, info = model.transcribe(str(mp3), language="fr", vad_filter=True, word_timestamps=True)
    heard = []
    for s in segments:
        heard += [(w.word.strip(), w.start, w.end) for w in s.words]
        bar(s.end, info.duration, f"{s.end:.0f}s / {info.duration:.0f}s")
    bar(1, 1, "alignement termine")
    if not heard:
        raise SystemExit(f"Aucune parole détectée dans {mp3}")
    words, ratio = align(text, heard)
    spans = [e - b for _, b, e in words]
    if ratio < 0.6 or sum(1 for d in spans if d < 0.02) > len(words) * 0.2:
        print(f"  ! Alignement peu fiable ({ratio:.0%} des mots reconnus) : repartition proportionnelle sur la voix."
              " Verifie que voice.mp3 correspond a voice.txt.")
        words = spread(text, heard[0][1], heard[-1][2])
    # temps mot à mot : sert à caler les beats du storyboard (mode sujet) sur la voix réelle
    target.with_name("words.json").write_text(
        json.dumps([[w, round(a, 3), round(b, 3)] for w, a, b in words], ensure_ascii=False), encoding="utf-8")
    part = target.with_suffix(".part")
    part.write_text("".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n"
                            for i, (a, b, t) in enumerate(blocks(words), 1)), encoding="utf-8")
    part.replace(target)


def find_anchor(toks, anchor, start):
    """Position du premier mot d'une phrase d'ancrage dans la voix (on tolère une fin différente)."""
    for n in range(min(8, len(anchor)), 0, -1):
        pat = anchor[:n]
        for i in range(start, len(toks) - n + 1):
            if toks[i:i + n] == pat:
                return i
    return None


def tc(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def time_storyboard(folder, dur):
    """storyboard_ia.md + words.json -> storyboard.md : chaque beat reçoit son intervalle réel dans la voix."""
    raw = (folder / "storyboard_ia.md").read_text(encoding="utf-8")
    words = json.loads((folder / "words.json").read_text(encoding="utf-8"))
    toks = [norm(w[0]) for w in words]
    beats = list(BEAT.finditer(raw))
    starts, pos, missed = [], 0, []
    for m in beats:
        anchor = [norm(x) for x in m.group(2).split() if norm(x)]
        i = find_anchor(toks, anchor, pos) if anchor else None
        if i is None:
            starts.append(None)
            missed.append(f"B{m.group(1)}")
        else:
            starts.append(words[i][1])
            pos = i + 1
    starts[0] = 0.0
    k = 0
    while k < len(starts):   # beats non retrouvés : répartis entre leurs voisins connus
        if starts[k] is None:
            j = k
            while j < len(starts) and starts[j] is None:
                j += 1
            a, b = starts[k - 1], (starts[j] if j < len(starts) else dur)
            for q in range(k, j):
                starts[q] = a + (b - a) * (q - k + 1) / (j - k + 1)
            k = j
        else:
            k += 1
    for q in range(1, len(starts)):
        starts[q] = max(starts[q], starts[q - 1])
    ends = starts[1:] + [dur]
    spans = {m.group(1): (s, e) for m, s, e in zip(beats, starts, ends)}
    if missed:
        print(f"  ! storyboard : ancres introuvables dans la voix ({', '.join(missed)}) : temps estimes.")
    short = [f"B{n}" for n, (s, e) in spans.items() if e - s < 0.8]
    if short:
        print(f"  ! storyboard : beats tres courts (< 0,8 s) : {', '.join(short)}")

    def head(m):
        s, e = spans[m.group(1)]
        return f"### B{m.group(1)} · {tc(s)} → {tc(e)} ({e - s:.1f} s) — « {m.group(2)} »"

    table = ["| Beat | Début | Fin | Durée | La voix dit |", "|---|---|---|---|---|"]
    table += [f"| B{m.group(1)} | {tc(spans[m.group(1)][0])} | {tc(spans[m.group(1)][1])} | "
              f"{spans[m.group(1)][1] - spans[m.group(1)][0]:.1f} s | {m.group(2)} |" for m in beats]
    text = (f"# Storyboard {folder.name} — {dur:.1f} s — {len(beats)} beats\n\n"
            "Les temps sont calculés sur la voix réelle (`voice.mp3`) : un beat commence quand la voix prononce "
            "les mots de sa ligne d'ancrage et dure jusqu'au beat suivant. Ce qui est décrit dans DÉROULEMENT doit "
            "tenir dans cet intervalle.\n\n" + "\n".join(table) + "\n\n---\n\n" + BEAT.sub(head, raw))
    (folder / "storyboard.md").write_text(text, encoding="utf-8")
    print(f"  storyboard.md : {len(beats)} beats cales sur la voix")


def audio_duration(mp3):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def subtitle_rows(folder):
    srt = (folder / "subtitles.srt").read_text(encoding="utf-8-sig").replace("\r", "")
    rows = []
    for block in srt.strip().split("\n\n"):
        n, times, *text = block.split("\n")
        rows.append(f"| {n} | {times} | {' '.join(text).replace('|', '/')} |")
    return rows


def write_guide_sujet(folder, chapter, vertical=False):
    dur = audio_duration(folder / "voice.mp3")
    lines = [f"# {chapter['id']} — {chapter.get('title', '')}", "",
             f"**Durée de la vidéo à produire = durée de voice.mp3 = {dur:.2f} s**" if dur else "Durée = celle de voice.mp3.", "",
             "Aucune vidéo de référence : la source est `storyboard.md` (beats cales sur la voix), avec `bible.md` (projet entier)",
             "et `style/STYLE.md` (style imposé).", "",
             *(["**FORMAT : VERTICAL 9:16 (Short) — rendre en 1080x1920, cadrage et HUD pensés pour un écran de téléphone.**", ""]
               if vertical else []),
             "## Sous-titres", "", "| Bloc | Temps | Texte |", "|---|---|---|", *subtitle_rows(folder)]
    (folder / "visual_guide.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_guide(folder, chapter, frames, vertical=False):
    dur = audio_duration(folder / "voice.mp3")
    lines = [f"# {chapter['id']} — {chapter.get('title', '')}", "",
             f"Source d'origine : {chapter['start']} s → {chapter['end']} s (repère pour les images seulement).",
             f"**Durée de la vidéo à produire = durée de voice.mp3 = {dur:.2f} s**" if dur else "Durée = celle de voice.mp3.", "",
             "Si aucune image n'est classée REF (plan unique sans coupe), toutes les images SUPPORT servent de référence.", "",
             "> Les images REF viennent d'une vidéo tierce : ne reproduire NI logo, NI nom de chaîne, NI filigrane,",
             "> NI sponsor. S'en servir uniquement pour le cadrage, les couleurs et la composition.", "",
             *(["**FORMAT : VERTICAL 9:16 (Short) — rendre en 1080x1920, cadrage et HUD pensés pour un écran de téléphone.**", ""]
               if vertical else []),
             "## Images", "",
             "Regarde d'abord les planches `planche_NN.jpg` (images numérotées dans l'ordre, 3 à 6 par planche) ;",
             "n'ouvre une image seule dans `frames/` que pour lire un détail précis (texte, composant).", "",
             "| N° | Planche | Image | Classe | Description |", "|---|---|---|---|---|"]
    per = sheet_layout(len(frames))[1] if frames else 1
    lines += [f"| {i} | planche_{(i - 1) // per + 1:02d} | frames/{f.name} | "
              f"{'REF' if f.name.startswith('ref_') else 'SUPPORT'} | |" for i, f in enumerate(frames, 1)]
    lines += ["", "## Sous-titres", "", "| Bloc | Temps | Texte |", "|---|---|---|"]
    srt = (folder / "subtitles.srt").read_text(encoding="utf-8-sig").replace("\r", "")
    for block in srt.strip().split("\n\n"):
        n, times, *text = block.split("\n")
        lines.append(f"| {n} | {times} | {' '.join(text).replace('|', '/')} |")
    (folder / "visual_guide.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_zip(folder, target, vertical=False, project_name="", project=None):
    spec = folder / "FORMAT_VERTICAL.md"
    if vertical:
        if not spec.exists() or spec.read_text(encoding="utf-8") != VERTICAL_SPEC:
            spec.write_text(VERTICAL_SPEC, encoding="utf-8")
    elif spec.exists():
        spec.unlink()
    mode = project_mode(project) if project else "video"
    last = bool(project) and folder.name == last_chapter_id(project)
    brief, script_all = folder / "MINIATURE.md", folder / "script_complet.txt"
    for f, text in ((brief, miniature_brief(project) if last else None), (script_all, full_script(project) if last else None)):
        if text is None:
            f.unlink(missing_ok=True)
        elif not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
    entries = [(folder / n, n) for n in ("voice.mp3", "voice.txt", "subtitles.srt", "visual_guide.md")]
    entries += [(brief, brief.name), (script_all, script_all.name)] if last else []
    entries += [(spec, spec.name)] if vertical else []
    if mode == "sujet":   # pas d'images de référence : storyboard calé sur la voix + bible du projet
        entries += [(folder / "storyboard.md", "storyboard.md"), (project / "bible.md", "bible.md")]
    else:
        entries += [(f, f.name) for f in sorted(folder.glob("planche_*.jpg"))]
        entries += [(f, f.relative_to(folder).as_posix()) for f in sorted((folder / "frames").glob("*.jpg"))]
    if STYLE_DIR.exists():   # style 3D de l'utilisateur : STYLE.md + images de référence
        entries += [(f, "style/" + f.relative_to(STYLE_DIR).as_posix()) for f in sorted(STYLE_DIR.rglob("*")) if f.is_file() and f.name != "LISEZMOI.txt"]
    if KIT_BASE.exists():
        entries += [(f, "kit_base/" + f.relative_to(KIT_BASE).as_posix()) for f in sorted(KIT_BASE.rglob("*")) if f.is_file()]
    deps = [f for f, _ in entries] + ([REALISATION_FILE] if REALISATION_FILE.exists() else [])
    if target.exists() and not any(newer(f, target) for f in deps):
        print(f"  [SKIP] {target.name}")
        return
    part = target.with_suffix(".part")
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
        if REALISATION_FILE.exists():   # l'IA lit ce fichier en premier : rien d'autre à lui écrire
            z.writestr("00_LIRE_EN_PREMIER.md", pick_block(pick_mode(REALISATION_FILE.read_text(encoding="utf-8"), mode),
                                                          "MINIATURE", last).replace("{cid}", folder.name).replace("{projet}", project_name))
        for f, arc in entries:
            z.write(f, arc)
    part.replace(target)
    print(f"  -> {target.name}")


def step_prep(project, chapters):
    """Retourne la liste des chapitres encore en attente de voice.txt / voice.mp3."""
    video = project / "source" / "source_video.mp4"
    model, waiting = None, []
    sujet = project_mode(project) == "sujet"
    vertical = vertical_of(project)
    if vertical:
        print("Format vertical 9:16 (Short)")
    for i, chapter in enumerate(chapters, 1):
        cid = chapter["id"]
        folder = project / "chapters" / cid
        folder.mkdir(parents=True, exist_ok=True)
        print(f"\n--- [{i}/{len(chapters)}] {cid} : {chapter.get('title', '')}")
        if not sujet:
            extract_frames(video, folder / "frames", float(chapter["start"]), float(chapter["end"]))
            make_sheets(folder, vertical)
        mp3, txt, srt = folder / "voice.mp3", folder / "voice.txt", folder / "subtitles.srt"
        words = folder / "words.json"
        missing = [p.name for p in (txt, mp3) if not p.exists()]
        if missing:
            print(f"  [ATTENTE] {' et '.join(missing)} manquant dans {folder}")
            waiting.append(f"{cid} ({', '.join(missing)})")
            continue
        if srt.exists() and not (newer(mp3, srt) or newer(txt, srt)) and (not sujet or words.exists()):
            print("  [SKIP] subtitles.srt")
        else:
            if model is None:
                from faster_whisper import WhisperModel
                model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
            make_srt(model, mp3, txt.read_text(encoding="utf-8-sig").strip(), srt)
        if sujet:   # le storyboard reçoit les temps réels de la voix
            sb, sb_ia = folder / "storyboard.md", folder / "storyboard_ia.md"
            if not sb.exists() or newer(srt, sb) or newer(sb_ia, sb) or newer(words, sb):
                time_storyboard(folder, audio_duration(mp3))
            else:
                print("  [SKIP] storyboard.md")
        guide = folder / "visual_guide.md"
        # un guide enrichi à la main est conservé tant que les sous-titres ne changent pas
        if not guide.exists() or newer(srt, guide):
            if sujet:
                write_guide_sujet(folder, chapter, vertical)
            else:
                write_guide(folder, chapter, sorted((folder / "frames").glob("*.jpg")), vertical)
        make_zip(folder, folder / f"{cid}_packet.zip", vertical, project.name.replace("YTCP_", ""), project)
    return waiting


# ───────────────────── étape 6 : rendu ─────────────────────

def find_kit(project, cid):
    """Cherche chNN*kit*.zip n'importe où dans chapters/ (dossier du chapitre ou dépôt en vrac)."""
    prefix = cid.split("_")[0].lower()
    found = [k for k in (project / "chapters").rglob("*.zip")
             if "kit" in k.name.lower() and k.name.lower().startswith((cid.lower(), prefix))]
    return max(found, key=lambda k: k.stat().st_mtime) if found else None


def fill_harness(root):
    """Complète le kit avec le harnais de rendu rapide (kit_base/) pour tout fichier absent ou périmé."""
    if not KIT_BASE.exists():
        return
    for src in KIT_BASE.rglob("*"):
        if not src.is_file():
            continue
        dst = root / src.relative_to(KIT_BASE)
        if dst.exists() and dst.name in ("kitlib.js", "parts.js", "sounds.py"):   # la bibliotheque fournie fait foi : on la remet a jour
            if dst.read_bytes() != src.read_bytes():
                shutil.copy2(src, dst)
            continue
        if dst.exists() and dst.name != "render_frames.py":
            continue
        if dst.exists() and '"--res"' in dst.read_text(encoding="utf-8", errors="ignore"):
            continue
        if dst.exists():
            print("  render_frames.py mis a jour (choix de la qualite, rendu rapide)")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


COMMON_FIXES = {
    "assemble.py": [
        # les captures de contrôle étaient prises à des instants fixes (45 s) : échec si la vidéo est plus courte
        ('(("debut", 3.0), ("milieu", 45.0), ("fin", DUR - 2.0))',
         '(("debut", min(3.0, DUR / 3)), ("milieu", DUR / 2), ("fin", max(0.0, DUR - 2.0)))'),
        # « non noire » : seuil 20/255 trop strict pour une scène spatiale volontairement sombre
        ('np.frombuffer(raw, np.uint8).mean() > 20', 'np.frombuffer(raw, np.uint8).mean() > 6'),
        # la vidéo était recopiée telle quelle (crf 18, ~25 Mb/s) : recompression raisonnable pour la diffusion
        ('"-c:v", "copy", "-af", loudnorm_filter()', '"-c:v", "libx264", "-preset", "faster", "-crf", "22", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-af", loudnorm_filter()'),
        # volume +25 % (≈ +2 dB) : -12 LUFS au lieu de -14, avec limiteur pour éviter la saturation
        ('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}', 'loudnorm=I=-12:TP=-1.0:LRA=11:measured_I={input_i}'),
        ('":measured_thresh={input_thresh}:offset={target_offset}:linear=true").format(**m) + f",aresample={SR},apad"',
         '":measured_thresh={input_thresh}:offset={target_offset}:linear=true").format(**m) + f",alimiter=limit=0.84:level=disabled,aresample={SR},apad"'),
        ('abs(float(loud["input_i"]) + 14) <= 1.0', 'abs(float(loud["input_i"]) + 12) <= 1.0'),
        ('    for kind, at in T["sfx"]:\n        make, gain, offset = kinds[kind]\n',
         '    for kind, at in T["sfx"]:\n        if kind not in kinds:\n            continue   # son naturel : gere par sounds.py\n        make, gain, offset = kinds[kind]\n'),
        ('    sfx = build_sfx()\n',
         '    sfx, beds = build_sfx(), None\n    try:\n        import sounds   # bruitages naturels et ambiances (sounds.py)\n        sfx, beds = sounds.merge(sfx, T, N)\n    except ImportError:\n        pass\n'),
        ('    loud = np.percentile(active, 90)  # niveau des événements\n',
         '    loud = np.percentile(active, 90) if len(active) else 1.0  # niveau des événements\n'),
        ('    sfx *= gain[:, None]\n    out = sfx + voice[:, None]\n',
         '    sfx *= gain[:, None]\n    if beds is not None:   # ambiances continues (oiseaux, vent, pluie…) : sous la voix, en dessous des bruitages\n        sfx += beds * voice_level * 10 ** (-sounds.BED_DB / 20) * gain[:, None]\n    out = sfx + voice[:, None]\n'),
    ],
}


def patch_common(root):
    for name, pairs in COMMON_FIXES.items():
        f = root / name
        if not f.exists():
            continue
        text = new = f.read_text(encoding="utf-8")
        for old, repl in pairs:
            new = new.replace(old, repl)
        if new != text:
            f.write_text(new, encoding="utf-8")
            print(f"  {name} : correctif applique (captures de controle)")


def patch_vertical(root):
    """Règle le harnais du kit pour le 9:16 (idempotent). Retourne la liste des fichiers modifiés."""
    edits = {
        "render_frames.py": [("(960, 540)", "(540, 960)"), ("(1920, 1080)", "(1080, 1920)"),
                             ('{"width": 1280, "height": 720}', '{"width": 720, "height": 1280}')],
        "assemble.py": [("(1920, 1080)", "(1080, 1920)")],
        "index.html": [("aspect-ratio:16/9", "aspect-ratio:9/16"), ("max-width:1280px", "max-width:480px")],
    }
    changed = []
    for name, pairs in edits.items():
        f = root / name
        if not f.exists():
            continue
        text = new = f.read_text(encoding="utf-8")
        for old, repl in pairs:
            new = new.replace(old, repl)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed.append(name)
    return changed


def check_vertical_scene(root):
    """La scène doit être COMPOSÉE en 9:16 ; changer la taille d'un kit 16:9 couperait les plans."""
    js = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in (root / "js").glob("*.js"))
    # les noms varient d'un kit à l'autre (W/H, W/HH, WIDTH/HEIGHT…) : on cherche une largeur de 1080 ET une hauteur de 1920
    if (re.search(r"\b\w*(?:W|Width|WIDTH)\w*\s*=\s*1080\b", js)
            and re.search(r"\b\w*(?:H|Height|HEIGHT)\w*\s*=\s*1920\b", js)):
        return
    raise RuntimeError("la vidéo source est un Short (9:16) mais ce kit est composé en 16:9 (1920x1080) : "
                       "des plans seraient coupés. Refais le kit en vertical (packet.zip contient FORMAT_VERTICAL.md).")


# ───────────────────── qualite de la video (resolution, images par seconde) ─────────────────────

RES_CHOICES = {"720": 720, "720p": 720, "hd": 720, "1080": 1080, "1080p": 1080, "1k": 1080, "fhd": 1080,
               "1440": 1440, "1440p": 1440, "2k": 1440, "qhd": 1440}
DEFAULT_QUALITY = (1080, 30)


def split_quality(options):
    """Sort --res / --fps des options (ex. --res 2k --fps 60). Retourne (res, fps, autres_options)."""
    res = fps = None
    rest, i = [], 0
    while i < len(options):
        a = options[i]
        nxt = options[i + 1].lower() if i + 1 < len(options) else ""
        if a == "--res" and nxt in RES_CHOICES:
            res, i = RES_CHOICES[nxt], i + 2
        elif a == "--fps" and nxt in ("30", "60"):
            fps, i = int(nxt), i + 2
        else:
            rest.append(a)
            i += 1
    return res, fps, rest


def quality_size(project, res):
    """(largeur, hauteur) de la video : 1080 -> 1920x1080, ou 1080x1920 pour un Short."""
    long = round(res * 16 / 9)
    return (res, long) if vertical_of(project) else (long, res)


def quality_label(project, q):
    w, h = quality_size(project, q[0])
    names = {720: "720p (HD)", 1080: "1080p (Full HD, 1K)", 1440: "1440p (2K)"}
    return f"{names[q[0]]}, {q[1]} images/s  ({w}x{h})"


def load_quality(project):
    f = project / "qualite.txt"
    try:
        r, s = f.read_text(encoding="utf-8").split()[:2]
        if int(r) in (720, 1080, 1440) and int(s) in (30, 60):
            return int(r), int(s)
    except (OSError, ValueError):
        pass
    return None


def timed_key(seconds):
    """Une touche appuyee dans les N secondes (Windows, console) ; sinon None."""
    if os.name != "nt" or not sys.stdin.isatty():
        return None
    import msvcrt
    end = time.time() + seconds
    while time.time() < end:
        if msvcrt.kbhit():
            return msvcrt.getwch()
        time.sleep(0.05)
    return None


def ask_choice(title, items, default):
    """items = [(texte, valeur)] ; ENTREE = valeur par defaut."""
    print(f"\n  {title}")
    for i, (text, _) in enumerate(items, 1):
        mark = "   <-- recommande" if items[i - 1][1] == default else ""
        print(f"     {i}.  {text}{mark}")
    while True:
        a = input("\n  Ton choix (ENTREE = recommande) : ").strip()
        if not a:
            return default
        if a.isdigit() and 1 <= int(a) <= len(items):
            return items[int(a) - 1][1]
        print("  Tape juste le numero d'une des lignes, ou ENTREE.")


def ask_quality(project, current=None):
    w, h = quality_size(project, 1080)
    cur = current or DEFAULT_QUALITY
    print(f"\n{LINE}\n  QUALITE DE LA VIDEO\n{LINE}")
    print("  Plus c'est net et fluide, plus le calcul sur ton PC est long (la qualite ne change pas le scenario ni les voix).")
    res = ask_choice("Resolution (nettete de l'image) :", [
        (f"720p   ({quality_size(project, 720)[0]}x{quality_size(project, 720)[1]})   HD, fichier leger", 720),
        (f"1080p  ({w}x{h})   Full HD, \"1K\" : le bon choix pour YouTube", 1080),
        (f"1440p  ({quality_size(project, 1440)[0]}x{quality_size(project, 1440)[1]})   2K, plus net, calcul environ 2 fois plus long", 1440)], cur[0])
    fps = ask_choice("Images par seconde (fluidite) :", [
        ("30 images/s   fluide, calcul normal", 30),
        ("60 images/s   tres fluide, calcul 2 fois plus long", 60)], cur[1])
    return res, fps


def settle_quality(project, flag_res, flag_fps):
    """Choisit la qualite : options de la ligne de commande > choix memorise > question (une seule fois par projet)."""
    saved = load_quality(project)
    if flag_res or flag_fps:
        q = (flag_res or (saved or DEFAULT_QUALITY)[0], flag_fps or (saved or DEFAULT_QUALITY)[1])
    elif saved:
        q = saved
        print(f"\n  Qualite de la video : {quality_label(project, q)}")
        print("  (pour la changer : tape C dans les 4 secondes ; sinon on continue)", end="", flush=True)
        key = timed_key(4)
        print()
        if key and key.lower() == "c":
            q = ask_quality(project, saved)
    elif sys.stdin.isatty():
        q = ask_quality(project)
    else:
        q = DEFAULT_QUALITY
    if q != saved:
        (project / "qualite.txt").write_text(f"{q[0]} {q[1]}\n", encoding="utf-8")
    print(f"\n  >> Qualite retenue : {quality_label(project, q)}")
    return q


def probe_video(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    f = r.stdout.strip().split(",")
    return (int(f[0]), int(f[1]), f[2]) if len(f) == 3 and f[0].isdigit() and f[1].isdigit() else None


def matches_quality(path, project, q):
    return probe_video(path) == (*quality_size(project, q[0]), f"{q[1]}/1")


def patch_quality(root, project, q):
    """Adapte les controles et le debit de assemble.py du kit a la qualite choisie (idempotent)."""
    f = root / "assemble.py"
    if not f.exists():
        return
    w, h = quality_size(project, q[0])
    text = new = f.read_text(encoding="utf-8")
    new = re.sub(r'\(v\["width"\], v\["height"\]\) == \(\d+, \d+\)', f'(v["width"], v["height"]) == ({w}, {h})', new)
    new = re.sub(r'v\["r_frame_rate"\] == f?"[^"\n]*"', f'v["r_frame_rate"] == "{q[1]}/1"', new)
    mb = max(4, round(8 * (w * h) / (1080 * 1920) * (q[1] / 30) ** 0.75))     # debit max (Mb/s) selon la taille et la fluidite
    new = re.sub(r'"-maxrate", "\d+M", "-bufsize", "\d+M"', f'"-maxrate", "{mb}M", "-bufsize", "{2 * mb}M"', new)
    if new != text:
        f.write_text(new, encoding="utf-8")


# lignes des kits qui n'ont pas d'interet pour l'utilisateur (le pipeline fait lui-meme l'etape suivante)
NOISE = ("Étape suivante", "Etape suivante", "SFX :", "Deprecated Feature")


def run_filtered(cmd, cwd):
    """Lance un script de kit en direct (la progression reste visible) mais sans les lignes inutiles."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    stream = io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace", newline="")
    buf = ""
    while True:
        ch = stream.read(1)
        if ch:
            buf += ch
        if (ch in ("\r", "\n") and buf) or (not ch and buf):
            if not any(n in buf for n in NOISE):
                sys.stdout.write(buf)
                sys.stdout.flush()
            buf = ""
        if not ch:
            break
    code = proc.wait()
    if code:
        raise subprocess.CalledProcessError(code, cmd)


def render(project, cid, kit, final, options, q=DEFAULT_QUALITY):
    work = project / "_work" / cid
    stamp_file = work / ".kit"
    mark = f"{kit.stat().st_size}-{kit.stat().st_mtime_ns}"
    if not stamp_file.exists() or stamp_file.read_text() != mark:
        shutil.rmtree(work, ignore_errors=True)
        with zipfile.ZipFile(kit) as z:
            z.extractall(work)
        stamp_file.write_text(mark)
    markers = sorted([*work.rglob("timing.json"), *work.rglob("render_frames.py")], key=lambda p: len(p.parts))
    if not markers:
        raise RuntimeError("kit invalide : ni timing.json ni render_frames.py")
    root = markers[0].parent
    fill_harness(root)
    patch_common(root)
    if vertical_of(project):
        check_vertical_scene(root)
        changed = patch_vertical(root)
        if changed:
            print(f"  format 9:16 : harnais du kit ajuste ({', '.join(changed)})")
    patch_quality(root, project, q)
    voice, used = project / "chapters" / cid / "voice.mp3", root / "assets" / "voice.mp3"
    if voice.exists() and used.exists() and not filecmp.cmp(voice, used, shallow=False):
        raise RuntimeError("la voix du kit diffère de chapters/.../voice.mp3 (kit périmé ?)")
    outputs = list((root / "out").glob("*_final.mp4"))
    sources = [f for f in root.rglob("*") if f.is_file() and f.name[0] not in ".\\_" and "vendor" not in f.parts
               and "out" not in f.relative_to(root).parts]
    same_quality = bool(outputs) and matches_quality(max(outputs, key=lambda p: p.stat().st_mtime), project, q)
    if outputs and sources and same_quality and max(o.stat().st_mtime for o in outputs) >= max(f.stat().st_mtime for f in sources):
        print("  kit deja rendu et assemble (rien n'a change) : on reutilise sa video")
    else:
        if outputs and not same_quality:
            print("  qualite changee : ce chapitre est recalcule")
            shutil.rmtree(root / "out" / "segments", ignore_errors=True)
        for old in outputs:
            old.unlink()
        # le kit réutilise ses segments déjà calculés (--fresh pour tout refaire)
        print("  Calcul des images de l'animation (c'est l'etape la plus longue)...", flush=True)
        run_filtered([sys.executable, "render_frames.py", *options], root)
        print("\n  Assemblage de la voix, des sons et de la video...", flush=True)
        run_filtered([sys.executable, "assemble.py"], root)
        outputs = list((root / "out").glob("*_final.mp4"))
    if not outputs:
        raise RuntimeError("aucun *_final.mp4 produit")
    newest = max(outputs, key=lambda p: p.stat().st_mtime)
    want = "x".join(map(str, quality_size(project, q[0])))
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", str(newest)], capture_output=True, text=True).stdout
    got = "x".join(re.findall(r"\d+", got)[:2])
    if got != want:
        raise RuntimeError(f"résolution {got} au lieu de {want}")
    part = final.with_suffix(".part")
    shutil.copy2(newest, part)
    part.replace(final)


def signature(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.dumps(json.loads(r.stdout)["streams"], sort_keys=True)


def step_render(project, chapters, options, q=DEFAULT_QUALITY):
    ids = [c["id"] for c in chapters]
    finals = project / "finals"
    finals.mkdir(exist_ok=True)
    failed, missing = [], []
    t_all = time.time()
    # les vidéos produites avec un ancien réglage (trop lourdes) sont refaites une fois
    marker = project / "_work" / ".harness_version"
    outdated = not marker.exists() or marker.read_text() != HARNESS_VERSION
    if outdated and any(finals.glob("ch*_final.mp4")):
        print("Reglages de rendu mis a jour : les videos existantes sont reassemblees (une seule fois).")
    for i, cid in enumerate(ids, 1):
        kit, final = find_kit(project, cid), finals / f"{cid}_final.mp4"
        print(f"\n--- [{i}/{len(ids)}] {cid} ---", flush=True)
        if final.exists() and not outdated and matches_quality(final, project, q) \
                and not (kit and kit.stat().st_mtime > final.stat().st_mtime):
            print("[SKIP]", final.name)
        elif not kit:
            print("[ATTENTE] kit absent (chNN_kit.zip)")
            missing.append(cid)
        else:
            try:
                t0 = time.time()
                render(project, cid, kit, final, options, q)
                print(f"OK -> {final.name}  ({time.time() - t0:.0f} s, total {time.time() - t_all:.0f} s)")
            except Exception as e:
                print(f"ÉCHEC : {e}")
                failed.append(cid)
    if failed or missing:
        steps = []
        if missing:
            steps += [f"Fais creer les kits manquants : {', '.join(missing)}. Donne a l'IA le fichier  chapters/<chapitre>/<chapitre>_packet.zip "
                      "(il contient deja toutes ses instructions). Si elle ne l'ouvre pas : « Lis d'abord 00_LIRE_EN_PREMIER.md et execute-le ».",
                      "Mets le  chNN_kit.zip  qu'elle te rend dans  chapters/<chapitre>/  (ou en vrac dans  chapters/)."]
        if failed:
            steps.append(f"Chapitres en echec : {', '.join(failed)}. Lis le message ECHEC plus haut, puis corrige ou refais leur kit "
                         "(le chapitre sera re-rendu automatiquement des que son kit est remplace).")
        todo("La video finale n'est pas encore prete", steps,
             note="les chapitres deja rendus sont gardes : seuls ceux qui manquent seront refaits.")
    marker.write_text(HARNESS_VERSION)
    render_thumbnails(project, chapters)   # miniatures dessinees par l'IA, juste avant la video finale
    files = [finals / f"{cid}_final.mp4" for cid in ids]
    signatures = {f.name: signature(f) for f in files}
    different = [n for n, s in signatures.items() if s != signatures[files[0].name]]
    if different:
        raise SystemExit(f"Formats différents de {files[0].name} : {', '.join(different)}. Concaténation annulée.")
    (project / "_work" / "concat_list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in files), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(project / "_work" / "concat_list.txt"),
                    "-c", "copy", "-movflags", "+faststart", str(finals / "VIDEO_FINALE.part.mp4")], check=True)
    (finals / "VIDEO_FINALE.part.mp4").replace(finals / "VIDEO_FINALE.mp4")
    make_thumbnail(project)
    print(f"\n\n{LINE}\n  TERMINE !  Ta video est prete.\n{LINE}\n")
    print(f"   Video finale :   {finals / 'VIDEO_FINALE.mp4'}")
    if (finals / "PUBLICATION.txt").exists():
        print(f"   Titre, description, tags a copier sur YouTube :   {finals / 'PUBLICATION.txt'}")
    if (finals / "MINIATURE_1.png").exists():
        print(f"   Miniatures (3 choix : MINIATURE_1, _2, _3) :     {finals}")
    print(f"\n{LINE}\n")


# ───────────────────── miniature ─────────────────────

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(size):
    from PIL import ImageFont
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def thumbnail_text(project):
    """(texte de miniature, bloc complet) ecrits par l'IA dans PUBLICATION.txt. Le texte = les mots avant '(image : ...)'."""
    pub = project / "finals" / "PUBLICATION.txt"
    if not pub.exists():
        return "", ""
    text = pub.read_text(encoding="utf-8")
    m = re.search(r"^MINIATURE\s*\n(.*?)(?=\n\s*\n|\Z)", text, re.S | re.M)
    block = m.group(1).strip() if m else ""
    words = re.split(r"\s*[\(\[]", block, maxsplit=1)[0].strip(" \"'«»:-") if block else ""
    if not words:
        title = re.search(r"^TITRE\s*\n(.+)", text, re.M)
        words = " ".join(title.group(1).split()[:4]) if title else ""
    return words, block


def last_chapter_id(project):
    try:
        return load_chapters(project)[-1]["id"]
    except Exception:
        return None


def full_script(project):
    """Le texte de voix de tous les chapitres, dans l'ordre : l'IA du dernier kit s'en sert pour choisir sa miniature."""
    parts = []
    for c in load_chapters(project):
        f = project / "chapters" / c["id"] / "voice.txt"
        if f.exists():
            parts.append(f"=== {c['id']} : {c.get('title', '')} ===\n{f.read_text(encoding='utf-8').strip()}\n")
    return "\n".join(parts)


def miniature_brief(project):
    """MINIATURE.md : consignes pour que l'IA du dernier kit dessine les 3 miniatures (sujet, format, propositions de depart)."""
    words, block = thumbnail_text(project)
    pub = project / "finals" / "PUBLICATION.txt"
    title = ""
    if pub.exists():
        m = re.search(r"^TITRE\s*\n(.+)", pub.read_text(encoding="utf-8"), re.M)
        title = m.group(1).strip() if m else ""
    idea = re.search(r"[\(\[]\s*(?:image\s*:)?\s*(.*?)[\)\]]?\s*$", block, re.S | re.I)
    size = "1080x1920 (vertical 9:16)" if vertical_of(project) else "1920x1080 (16:9)"
    start = ""
    if title or words:
        start = ("\n## Propositions de depart (tu peux les ignorer si tu as mieux)\n\n"
                 f"- Titre prevu de la video : {title or '(aucun)'}\n"
                 f"- Texte de miniature prevu : {('« ' + words + ' »') if words else '(aucun)'}\n"
                 f"- Idee d'image prevue : {idea.group(1).strip() if idea and idea.group(1).strip() else '(aucune)'}\n"
                 "\nCe sont des suggestions faites avant la realisation, pas des obligations.\n")
    return (
        "# MINIATURES : a faire dans CE kit (dernier chapitre)\n\n"
        "Lis `script_complet.txt` (le script de TOUTE la video) puis choisis toi-meme les 3 meilleures miniatures possibles pour ce sujet : "
        "concept, composition, objets et texte (2 a 4 mots qui completent le titre, sans le repeter ni le contredire). "
        "Tu n'as pas a reprendre une image de la video : une miniature est une affiche pensee pour donner envie de cliquer.\n\n"
        f"- Format : {size}, meme resolution que la video\n"
        "- 3 miniatures DIFFERENTES (3 idees, pas 3 variantes) via `api.renderThumbnail(n)`, n = 1, 2, 3 "
        "(voir 00_LIRE_EN_PREMIER.md, section MINIATURES)\n"
        + start
    )


def kit_root(project, cid):
    work = project / "_work" / cid
    markers = sorted([*work.rglob("timing.json"), *work.rglob("render_frames.py")], key=lambda p: len(p.parts))
    return markers[0].parent if markers else None


def render_thumbnails(project, chapters):
    """Rend les 3 miniatures dessinees par l'IA dans le kit du dernier chapitre -> finals/MINIATURE_1..3.png.
    Retourne True si elles existent. Ne bloque jamais : sans miniatures dans le kit, le secours automatique prend le relais."""
    cid = chapters[-1]["id"]
    kit = find_kit(project, cid)
    outs = [project / "finals" / f"MINIATURE_{n}.png" for n in (1, 2, 3)]
    auto = project / "finals" / ".miniature_auto"
    if kit and all(o.exists() for o in outs) and not auto.exists() and min(o.stat().st_mtime for o in outs) >= kit.stat().st_mtime:
        return True
    try:
        root = kit_root(project, cid)
        if not kit or not root:
            return False
        print("\n--- Miniatures (dessinees par l'IA dans le kit du dernier chapitre) ---", flush=True)
        page = (root / "index.html").read_text(encoding="utf-8")
        if "window.thumb" not in page:
            m = re.search(r"^.*window\.still\s*=.*$", page, re.M)
            if not m:
                print("  (kit sans mode rendu : miniatures automatiques)")
                return False
            page = page[:m.end()] + ("\n    window.thumb = async (n) => { if (typeof api.renderThumbnail !== 'function') return null; "
                                     "await api.renderThumbnail(n); return canvas.toDataURL('image/png'); };") + page[m.end():]
        (root / "_thumb.html").write_text(page, encoding="utf-8")
        shutil.copy2(KIT_BASE / "render_frames.py", root / "_thumbs_render.py")
        for n in (1, 2, 3):
            (root / "out" / f"thumb_{n}.png").unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "_thumbs_render.py", "--thumbs"], cwd=root, timeout=900)
        made = [root / "out" / f"thumb_{n}.png" for n in (1, 2, 3) if (root / "out" / f"thumb_{n}.png").exists()]
        if r.returncode or not made:
            print("  Ce kit ne propose pas de miniatures : on utilise la methode automatique.")
            return False
        for n, src in enumerate(made, 1):
            shutil.copy2(src, project / "finals" / f"MINIATURE_{n}.png")
        auto.unlink(missing_ok=True)
        print(f"  {len(made)} miniature(s) creee(s) dans {project / 'finals'}")
        return True
    except Exception as e:  # noqa: BLE001 - jamais bloquant
        print(f"  (miniatures du kit non creees : {e})")
        return False


def split_lines(words):
    """Coupe le texte en 2 lignes equilibrees (ou 1 si c'est tres court)."""
    w = words.split()
    if len(w) <= 1 or len(words) <= 9:
        return [words]
    best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return [" ".join(w[:best]), " ".join(w[best:])]


def compose_thumbnail(img, words, vertical):
    from PIL import ImageDraw
    img = img.convert("RGB")
    if not vertical:
        img = img.resize((1280, 720))
    W, H = img.size
    d = ImageDraw.Draw(img)
    lines = split_lines(words.upper() if not vertical else words) if words else []
    if not lines:
        return img
    max_w = W * (0.88 if vertical else 0.56)
    size = int(H * (0.1 if vertical else 0.2))
    while size > 20:
        font = load_font(size)
        if all(d.textlength(l, font=font) <= max_w for l in lines):
            break
        size -= 4
    stroke = max(4, int(size * 0.13))
    y = int(H * (0.07 if vertical else 0.1))
    for i, line in enumerate(lines):
        w = d.textlength(line, font=font)
        x = (W - w) / 2 if vertical else W * 0.04
        color = (255, 255, 255) if i == 0 else (255, 205, 40)
        d.text((x, y), line, font=font, fill=color, stroke_width=stroke, stroke_fill=(14, 20, 40))
        y += int(size * 1.12)
    return img


def score_frames(folder):
    """Note chaque image : couleurs vives et nettes, sans gros texte blanc (sous-titres/titres) en haut ni en bas."""
    import numpy as np
    from PIL import Image
    scored = []
    for f in sorted(folder.glob("c_*.jpg")):
        img = Image.open(f).convert("RGB")
        a = np.asarray(img, dtype=np.float32)
        h = a.shape[0]
        sat = float(np.asarray(img.convert("HSV"))[..., 1].mean()) / 255
        value = float(a.max(axis=2).mean()) / 255
        edge = float(np.abs(np.diff(a.mean(axis=2), axis=1)).mean())
        white = (a.min(axis=2) > 238)
        overlay = float(white[: int(h * 0.22)].mean() + white[int(h * 0.7):].mean())
        score = 0.7 * sat + 0.3 * min(edge / 12, 1) - 6 * overlay - (0.6 if value < 0.3 else 0)
        scored.append((score, float(f.stem.split("_")[1]) / 1000))
    return sorted(scored, reverse=True)


def make_thumbnail(project):
    """finals/MINIATURE.png (+ _2, _3) : meilleures images de la video finale + texte de miniature.
    Ne bloque jamais le script : en cas de probleme, on passe."""
    try:
        from PIL import Image
        video = project / "finals" / "VIDEO_FINALE.mp4"
        out = project / "finals" / "MINIATURE_1.png"
        auto = project / "finals" / ".miniature_auto"
        if not video.exists() or (out.exists() and not auto.exists()) or (out.exists() and out.stat().st_mtime >= video.stat().st_mtime):
            return
        duration = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                         str(video)], capture_output=True, text=True, check=True).stdout)
        work = project / "_work" / "thumb"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        rate = min(1.0, 200 / duration)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"fps={rate:.4f},scale=360:-2",
                        "-q:v", "4", "-start_number", "0", str(work / "tmp_%05d.jpg")], check=True)
        for f in work.glob("tmp_*.jpg"):   # nom = instant en millisecondes
            f.rename(work / f"c_{int(int(f.stem.split('_')[1]) / rate * 1000):08d}.jpg")
        picks = []
        for score, t in score_frames(work):
            if 1.5 <= t <= duration - 1.5 and all(abs(t - u) >= 6 for u in picks):
                picks.append(t)
            if len(picks) == 3:
                break
        if not picks:
            return
        words, block = thumbnail_text(project)
        vertical = vertical_of(project)
        for i, t in enumerate(picks, 1):
            raw = work / f"best_{i}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(raw)], check=True)
            name = f"MINIATURE_{i}.png"
            compose_thumbnail(Image.open(raw), words, vertical).save(project / "finals" / name)
        idea = re.search(r"[\(\[]\s*(?:image\s*:)?\s*(.*?)[\)\]]?\s*$", block, re.S | re.I)
        size = "1080x1920 (9:16)" if vertical else "1280x720 (16:9)"
        (project / "finals" / "MINIATURE_IA.txt").write_text(
            f"PROMPT POUR UN GENERATEUR D'IMAGES (facultatif : pour une miniature plus travaillee)\n\n"
            f"Miniature YouTube {size}, illustration 3D cartoon tres soignee aux contours encres, couleurs vives et saturees, "
            f"objets detailles (vis, chanfreins, cables), grand contraste, un seul sujet bien lisible.\n"
            + (f"Texte en gros, lettres blanches et jaunes avec un epais contour sombre : \u00ab {words} \u00bb (orthographe exacte).\n" if words else "")
            + (f"Idee de l'image : {idea.group(1).strip()}\n" if idea and idea.group(1).strip() else "")
            + "Pas de logo, pas de filigrane, pas d'autre texte.\n", encoding="utf-8")
        auto.write_text("miniatures automatiques (le kit n'en proposait pas)", encoding="utf-8")
        print(f"\n  Miniatures automatiques : {project / 'finals'}  (MINIATURE_1 a {len(picks)}, et MINIATURE_IA.txt)")
    except Exception as e:  # noqa: BLE001 - la miniature est un bonus : jamais bloquante
        print(f"\n  (miniature non creee : {e})")


# ───────────────────── main ─────────────────────

def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    args = sys.argv[1:]
    if any(a in ("-h", "--help", "/?") for a in args):
        print(USAGE)
        return
    if "--check" in args or "--doctor" in args:
        doctor()
    silence_crash_dialogs()
    check_tools()
    require("faster_whisper", "numpy", "playwright")
    BASE.mkdir(parents=True, exist_ok=True)
    print(f"\n  Tes projets sont dans :  {BASE}")
    urls = [a.strip("\"'") for a in args if a.lower().startswith(("http://", "https://"))]
    options = [a for a in args if a not in urls]

    if urls:
        target = ("url", urls[0])
    else:
        project, text = choose_project()
        if project is not None:
            target = ("project", project)
        else:
            target = ("url" if text.lower().startswith(("http://", "https://")) else "sujet", text)

    # Boucle : quand c'est a l'utilisateur de jouer, on attend son ENTREE et on reprend tout seul.
    while True:
        try:
            if target[0] == "project":
                project = target[1]
                print(f"\n  Projet :  {project.name}")
                ensure_source(project)
            elif target[0] == "url":
                project = step_download(target[1])
            else:
                project = step_subject(target[1])
            run_project(project, options)
            break
        except Pause:
            if not wait_for_user():
                print("\n  A bientot ! Relance le programme quand tu veux : il reprend la ou il en est.\n")
                break
            print(f"\n{'.' * 64}\n  Reprise...\n{'.' * 64}")
        except SystemExit as e:
            if e.code in (None, 0):
                break
            print(f"\n  ! {e.code}" if isinstance(e.code, str) else f"\n  ! Erreur (code {e.code})")
            print("  Corrige le probleme indique ci-dessus, puis reviens ici.")
            if not wait_for_user():
                break
            print(f"\n{'.' * 64}\n  Nouvel essai...\n{'.' * 64}")


def run_project(project, options):
    tidy(project)
    show_status(project)
    flag_res, flag_fps, options = split_quality(options)
    quality = settle_quality(project, flag_res, flag_fps)
    options = [*options, "--res", str(quality[0]), "--fps", str(quality[1])]
    if project_mode(project) == "sujet":
        banner(2, 6, "Recherche, puis scenario et storyboard", "toi + une IA")
        if not answer_file(project, "recherche").exists():
            need_research(project)
        sync_scenario(project)
        if not (project / "chapters.json").exists():
            need_scenario(project)
    else:
        sync_translation(project)
        if not (project / "chapters.json").exists():
            need_translation(project)
    chapters = load_chapters(project)

    banner(4, 6, "Sous-titres, storyboard et packets", "automatique")
    waiting = step_prep(project, chapters)
    if waiting:
        todo("Etape 3 - Les voix off (une par chapitre)",
             ["Pour chaque chapitre ci-dessous : ouvre son  voice.txt , genere l'audio avec ta synthese vocale "
              "(ElevenLabs...), et enregistre-le sous le nom  voice.mp3  dans le MEME dossier.",
              *[f"{w}   ->   {project / 'chapters' / w.split()[0]}" for w in waiting]],
             note=("le debit ideal est d'environ 3 mots par seconde" if vertical_of(project) else "pour une video longue, un debit un peu plus lent est ideal (environ 2,8 a 3 mots par seconde)") + " ; une voix trop differente change la duree de la video.")
    print("\n  Tous les chapitres sont prets : chapters/<chapitre>/<chapitre>_packet.zip")
    print("  (a donner a une IA pour qu'elle cree le kit d'animation du chapitre)\n")

    banner(6, 6, "Rendu des chapitres puis video finale", "automatique, le plus long")
    step_render(project, chapters, options, quality)


if __name__ == "__main__":
    main()
