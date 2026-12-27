<!-- Texte brut ? Lis README.txt pour demarrer en 1 minute / Plain text? Read README.txt for a 1-minute start. -->
<p align="center"><img src="docs/social-preview.png" alt="YTCOPIE pipeline" width="100%"></p>

<p align="center">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-blue">
  <img alt="python" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="ffmpeg" src="https://img.shields.io/badge/ffmpeg-required-007808?logo=ffmpeg&logoColor=white">
  <img alt="three.js" src="https://img.shields.io/badge/Three.js-3D-black?logo=threedotjs">
  <img alt="shorts" src="https://img.shields.io/badge/9%3A16-Shorts-red">
</p>

<p align="center"><img src="docs/demo.gif" alt="Exemple / Example" width="270"></p>

<p align="center"><b><a href="#français">🇫🇷 Français</a></b> &nbsp;·&nbsp; <b><a href="#english">🇬🇧 English</a></b></p>

---

# Français

**Un seul script : une vidéo YouTube ou un simple sujet → une vidéo animée en 3D, doublée en français.**

_Exemple ci-dessus : fait entièrement avec ce pipeline (script par IA, voix off, animation 3D créée par une IA, rendue sur ton PC)._

### Pourquoi

- **Aucun montage** : téléchargement, sous-titres, rendu et assemblage sont automatiques.
- **Guidé** : le script s'arrête, te dit exactement quoi faire, puis reprend.
- **Deux modes** : refaire une vidéo YouTube, ou créer une vidéo à partir d'un sujet (recherche vérifiée, scénario, storyboard).

Transforme une vidéo YouTube, ou simplement un **sujet**, en **vidéo animée en 3D doublée en français** (Short vertical 9:16 ou horizontal 16:9), avec un seul script : `pipeline.py`.

Le script fait tout ce qui est automatique, puis **s'arrête et te dit exactement quoi faire** (coller un prompt dans une IA, enregistrer un fichier…). Tu reviens dans la même fenêtre et tu appuies sur **Entrée** : il reprend tout seul, sans rien fermer ni relancer. Tu peux aussi le fermer et le relancer plus tard : il reprend là où il en est. Rien n'est refait inutilement.

> **Note sur la langue.** Les vidéos sont écrites et doublées en **français**, et les messages du script ainsi que les prompts pour l'IA sont en français (ce sont de simples fichiers `.md` : traduis-les pour produire une autre langue).

## Ce qu'il te faut

- **Python 3.9+**
- **ffmpeg** (avec ffprobe), dans le PATH
- Un PC capable de faire du rendu 3D dans un Chromium sans fenêtre (tout PC récent ; une carte NVIDIA accélère)
- **Une IA de discussion** (Claude, ChatGPT, Gemini…) pour les étapes d'écriture : une avec **recherche web** pour la recherche, et une capable de **coder / produire un zip** pour créer les kits d'animation (ex. Claude avec exécution de code)
- Un **service de synthèse vocale** au choix (ex. ElevenLabs) pour transformer le `voice.txt` de chaque chapitre en `voice.mp3`

## Installation (une seule fois)

**Windows, le plus simple :** télécharge le projet et double-clique sur **`Lancer-YTCOPIE.exe`**. Il vérifie que tout est installé (Python, ffmpeg, bibliothèques, navigateur 3D) ; s'il manque quelque chose, il explique quoi et pourquoi, et l'installe **avec ton accord**, puis lance le programme. Windows ou ton antivirus peut avertir (petit programme non signé) : son code est lisible dans `launcher.py`, et tu peux aussi l'éviter avec les commandes ci-dessous.

**Sinon (Windows, macOS, Linux) :**

```bash
git clone https://github.com/AnosDevX/ytcopie-pipeline.git
cd ytcopie-pipeline
pip install -r requirements.txt
playwright install chromium
python pipeline.py --check
```

Installer ffmpeg : `winget install ffmpeg` (Windows) · `brew install ffmpeg` (macOS) · `sudo apt install ffmpeg` (Linux).
`--check` te dit ce qui manque et comment le corriger.

## Utilisation

```bash
python pipeline.py
```

Le script te demande ce que tu veux faire :

- **A. Refaire une vidéo YouTube en français** : colle son lien.
- **B. Créer une vidéo à partir d'un sujet** : écris le sujet (ex. `comment fonctionne un moteur électrique`), puis choisis format, durée, niveau de détail et **type de vidéo** (« explication » : comment ça marche ; ou « installation pas à pas » : un chantier suivi de bout en bout, sans explication du fonctionnement interne ni histoires). Tu peux aussi **décrire en quelques phrases ce que tu veux dans la vidéo** (ce que tu veux montrer, comment elle commence et se termine, les prix ou dimensionnements à inclure…) : un fichier `brief.txt` s'ouvre, et l'IA en tient compte en priorité. Pour un projet déjà créé, crée toi-même `brief.txt` dans son dossier.
- **C. Reprendre un projet** : tape son numéro.

Les projets sont créés dans le dossier `projects/` (modifiable avec la variable d'environnement `YTCP_PROJECTS`). Rendu plus rapide avec une carte NVIDIA : `python pipeline.py --workers 6 --encoder nvenc`.

**Qualité de la vidéo** : au début de chaque projet, le programme te demande la résolution (720p, 1080p = « 1K », 1440p = « 2K ») et la fluidité (30 ou 60 images/s). Le choix est mémorisé ; pour le changer, tape `C` quand il te le propose, ou lance par exemple `python pipeline.py --res 2k --fps 60`. La 2K est un vrai rendu plus fin (pas un agrandissement) ; elle et le 60 images/s demandent un calcul plus long (environ 2 fois chacun). Si tu changes la qualité d'un projet déjà rendu, les chapitres sont recalculés automatiquement.

## Les étapes

| # | Étape | Qui |
|---|-------|-----|
| 1 | Mode A : téléchargement + transcription anglaise. Mode B : **recherche** (IA avec web) | auto / **toi + IA** |
| 2 | Mode A : **traduction** en français. Mode B : **scénario + storyboard** | **toi + IA** |
| 3 | Voix off : un `voice.mp3` par chapitre | **toi** (synthèse vocale) |
| 4 | Sous-titres, storyboard calé sur la vraie voix, un `packet.zip` par chapitre | auto |
| 5 | **Kit d'animation** (`chNN_kit.zip`) : donne le packet à une IA qui crée une scène Three.js | **toi + IA** |
| 6 | Rendu de chaque chapitre puis assemblage en `VIDEO_FINALE.mp4` (volume −12 LUFS) | auto |

À chaque arrêt, le script affiche un encadré **« A TOI DE JOUER »** avec les actions numérotées et les chemins exacts. La boucle habituelle :

1. lance `python pipeline.py` → il écrit `A_rechercher.txt`, `A_ecrire.txt` ou `A_traduire.txt` et s'arrête
2. copie tout le contenu de ce fichier dans une IA, enregistre sa réponse dans le fichier demandé
3. reviens dans la fenêtre du programme et appuie sur **Entrée** : il reprend tout seul

**L'IA ne doit pas rendre la vidéo** : elle crée seulement le kit. Ton PC fait le rendu (étape 6). Tu trouves aussi `finals/PUBLICATION.txt` (titre, description et tags optimisés pour le clic) et **3 miniatures** (`finals/MINIATURE_1.png` à `MINIATURE_3.png`) : l'IA les dessine dans le kit du **dernier chapitre** (son paquet contient `MINIATURE.md` avec le texte et l'idée), et ton PC les rend juste avant `VIDEO_FINALE.mp4`. Si un kit ne propose pas de miniatures, le script en fabrique 3 automatiquement à partir de la vidéo finale.

## Ton propre style visuel

`style/STYLE.md` décrit le look 3D imposé à chaque chapitre (toon avec contours encrés, objets fabriqués avec précision, couleurs, caméra, dynamisme). Modifie-le librement. Tu peux déposer dans `style/ref/` quelques images de **tes propres** vidéos : elles sont ajoutées à chaque packet.

## Dossier d'un projet

```
YTCP_<nom>/
  A_*.txt                       prompts à coller dans une IA
  traduction.txt / recherche.md / scenario.txt     les réponses de l'IA (tu les enregistres)
  chapters/chNN/                voice.txt, voice.mp3, subtitles.srt, storyboard.md, chNN_packet.zip, chNN_kit.zip
  finals/                       chNN_final.mp4, VIDEO_FINALE.mp4, PUBLICATION.txt, MINIATURE_1..3.png
  source/  _work/               vidéo d'origine / réglages, fichiers temporaires (supprimables)
```

## Dépannage

| Problème | Solution |
|---|---|
| `ffmpeg introuvable` | installe-le, **rouvre** le terminal, lance `python pipeline.py --check` |
| Le téléchargement échoue | `pip install -U "yt-dlp[default]"` (YouTube change souvent) |
| Le rendu refuse un kit « composé en 16:9 » | pour une vidéo verticale, demande à l'IA de refaire le kit en 1080×1920 natif |
| Sous-titres peu fiables | le script prévient ; vérifie que `voice.mp3` correspond à `voice.txt` |

## Légal

Ne refais que des contenus que tu as le droit de réutiliser, et respecte les droits du créateur d'origine et les conditions de YouTube. Les composants tiers sont listés dans [THIRD_PARTY.md](THIRD_PARTY.md). Code sous licence MIT.

---

# English

**One script: a YouTube video or just a topic → a 3D-animated video, dubbed in French.**

_Example above: made entirely with this pipeline (AI script, voice-over, 3D animation built by an AI, rendered on your PC)._

### Why

- **Zero video editing**: download, subtitles, rendering and final assembly are automatic.
- **Guided**: the script stops, tells you exactly what to do next, then resumes.
- **Two modes**: redo a YouTube video, or create one from a topic (verified research, script, storyboard).

Turn a YouTube video, or just a **topic**, into a **3D-animated video dubbed in French** (vertical Shorts 9:16 or horizontal 16:9) with one script: `pipeline.py`.

The script does everything that can be automated, then **stops and tells you exactly what to do** (paste a prompt into an AI, save a file…). Come back to the same window and press **Enter**: it resumes by itself, nothing to close or relaunch. You can also close it and start it again later: it picks up where it was. Nothing is redone needlessly.


## What you need

- **Python 3.9+**
- **ffmpeg** (includes ffprobe), in your PATH
- A computer able to render 3D in a headless Chromium (any recent PC; an NVIDIA card makes it faster)
- **An AI chat** (Claude, ChatGPT, Gemini…) for the writing steps. One with **web search** for research, and one that can **write and run code / produce a zip** to build the animation kits (e.g. Claude with code execution)
- A **text-to-speech service** of your choice (e.g. ElevenLabs) to turn each chapter's `voice.txt` into `voice.mp3`

## Install (once)

**Windows, the easy way:** download the project and double-click **`Lancer-YTCOPIE.exe`**. It checks that everything is installed (Python, ffmpeg, libraries, 3D browser); if something is missing it explains what and why, and installs it **with your consent**, then starts the program. Windows or your antivirus may warn you (small unsigned program): its code is readable in `launcher.py`, and you can avoid it with the commands below.

**Otherwise (Windows, macOS, Linux):**

```bash
git clone https://github.com/AnosDevX/ytcopie-pipeline.git
cd ytcopie-pipeline
pip install -r requirements.txt
playwright install chromium
python pipeline.py --check
```

Install ffmpeg: `winget install ffmpeg` (Windows) · `brew install ffmpeg` (macOS) · `sudo apt install ffmpeg` (Linux).
`--check` tells you what is missing and how to fix it.

## Use
```bash
python pipeline.py
```

It asks what you want to do:

- **A. Redo a YouTube video in French**: paste its link.
- **B. Create a video from a topic**: type the topic (e.g. `how an electric motor works`), then choose format, duration, level of detail and **video type** ("explanation": how it works; or "step-by-step installation": one build followed from start to finish, no inner workings or side stories). You can also **describe in a few sentences what you want in the video** (what to show, how it starts and ends, prices or sizing to include…): a `brief.txt` file opens and the AI follows it first. For an existing project, just create `brief.txt` in its folder.
- **C. Resume a project**: type its number.

Projects are created in the `projects/` folder (change with the `YTCP_PROJECTS` environment variable). Faster rendering with an NVIDIA GPU: `python pipeline.py --workers 6 --encoder nvenc`.

**Video quality**: at the start of each project the program asks for the resolution (720p, 1080p = "1K", 1440p = "2K") and the smoothness (30 or 60 frames/s). The choice is remembered; to change it, press `C` when it offers, or run for instance `python pipeline.py --res 2k --fps 60`. 2K is a real finer render (not an upscale); 2K and 60 fps each make rendering about twice as long. If you change the quality of an already-rendered project, the chapters are recomputed automatically.

## The steps
| # | Step | Who |
|---|------|-----|
| 1 | Mode A: download + English transcript. Mode B: **research** (AI with web search) | auto / **you + AI** |
| 2 | Mode A: **translation** to French. Mode B: **script + storyboard** | **you + AI** |
| 3 | Voice-over: one `voice.mp3` per chapter | **you** (TTS) |
| 4 | Subtitles, storyboard timed on the real voice, one `packet.zip` per chapter | auto |
| 5 | **Animation kit** (`chNN_kit.zip`): give the packet to an AI that builds a Three.js scene | **you + AI** |
| 6 | Render every chapter and join them into `VIDEO_FINALE.mp4` (loudness −12 LUFS) | auto |

Each time the script stops it prints a boxed message **"A TOI DE JOUER"** with numbered actions and the exact file paths. Typical loop:

1. run `python pipeline.py` → it writes `A_rechercher.txt`, `A_ecrire.txt` or `A_traduire.txt` and stops
2. copy that file's whole content into an AI, save its answer as the file it asks for
3. come back to the program's window and press **Enter**: it resumes by itself

**The AI must not render the video**: it only builds the kit. Your PC renders it (step 6). The output also contains `finals/PUBLICATION.txt` (title, description, tags optimised for clicks) and **3 thumbnails** (`finals/MINIATURE_1.png` to `MINIATURE_3.png`): the AI draws them in the **last chapter's** kit (its packet includes `MINIATURE.md` with the text and the idea), and your PC renders them right before `VIDEO_FINALE.mp4`. If a kit has no thumbnails, the script makes 3 automatically from the final video.

## Your own visual style

`style/STYLE.md` describes the 3D look imposed on every chapter (toon shading with inked outlines, precisely built objects, colour rules, camera, animation dynamics). Edit it freely. Optionally drop a few reference images of **your own** videos into `style/ref/`: they are added to each packet.

## Project folder

```
YTCP_<name>/
  A_*.txt                       prompts to paste into an AI
  traduction.txt / recherche.md / scenario.txt     the AI's answers (you save them)
  chapters/chNN/                voice.txt, voice.mp3, subtitles.srt, storyboard.md, chNN_packet.zip, chNN_kit.zip
  finals/                       chNN_final.mp4, VIDEO_FINALE.mp4, PUBLICATION.txt, MINIATURE_1..3.png
  source/  _work/               original video / settings, temp files (safe to delete)
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `ffmpeg not found` | install it, **reopen** the terminal, run `python pipeline.py --check` |
| Download fails | `pip install -U "yt-dlp[default]"` (YouTube changes often) |
| Render refuses a kit "composed in 16:9" | for a vertical video, ask the AI to rebuild the kit natively in 1080×1920 |
| Subtitles look unreliable | the script warns you; re-check that `voice.mp3` matches `voice.txt` |

## Legal

Only redo content you have the right to reuse, and respect the original creator's rights and YouTube's terms. Third-party components are listed in [THIRD_PARTY.md](THIRD_PARTY.md). Code under the MIT license.

> **Language note.** The videos are written and dubbed in **French**, and the script's messages and AI prompts are in French (they are plain `.md` files: translate them to produce another language).
