=====================================================================================
  YTCOPIE PIPELINE  -  LISEZ-MOI  (English version further down / version anglaise plus bas)
=====================================================================================

=== FRANCAIS ===


COMMENT CA MARCHE (en bref)
---------------------------
Tu donnes soit un lien YouTube, soit un simple sujet. Le programme fabrique une video
animee en 3D, doublee en francais. Il fait tout seul ce qui peut etre automatique
(telechargement, sous-titres, rendu 3D, assemblage), et il S'ARRETE pour te dire
exactement ce que TOI tu dois faire :

    1. il prepare un texte (un "prompt") que tu colles dans une IA (Claude, ChatGPT...)
    2. tu enregistres la reponse de l'IA dans le fichier qu'il t'indique
    3. tu reviens dans la meme fenetre et tu appuies sur ENTREE : il continue tout seul
       (pas besoin de fermer ni de relancer le programme)

Quand il a tout ce qu'il faut, il calcule la video sur ton PC et te donne le fichier final.
Rien n'est jamais refait pour rien : tu peux fermer et reprendre quand tu veux.


DEMARRER
--------
Sous Windows : double-clique sur   Lancer-YTCOPIE.exe
  - il verifie que tout est installe (Python, ffmpeg, bibliotheques, navigateur 3D) ;
  - s'il manque quelque chose, il te dit QUOI, POURQUOI, et l'installe avec ton accord ;
  - puis il lance le programme.
  (Si Windows ou ton antivirus avertit : voir "Problemes" plus bas.)

Sans l'exe (Windows, macOS, Linux) : ouvre un terminal DANS CE DOSSIER et lance
    pip install -r requirements.txt
    playwright install chromium
    python pipeline.py
  (il faut aussi ffmpeg : Windows "winget install ffmpeg", macOS "brew install ffmpeg",
   Linux "sudo apt install ffmpeg")

Pour tout verifier sans rien lancer :   python pipeline.py --check


CE QUE TU FERAS A LA MAIN
-------------------------
  - coller des prompts (fichiers A_*.txt) dans une IA et enregistrer ses reponses
  - generer une voix off par chapitre (voice.txt -> voice.mp3) avec un outil de synthese vocale
    (ElevenLabs, ou autre)
  - donner le packet (.zip) de chaque chapitre a une IA qui sait programmer, pour qu'elle
    cree l'animation 3D (elle te rend un chNN_kit.zip). Elle ne doit PAS faire le rendu :
    c'est ton PC qui le fait. Le paquet du DERNIER chapitre contient aussi MINIATURE.md : l'IA
    y dessine 3 miniatures differentes, que ton PC rend avant la video finale.


LES 6 ETAPES
------------
  Au demarrage, le programme demande :  A = lien YouTube   B = sujet   C = reprendre un projet

  Etape 1  Mode A : telechargement de la video + transcription          (automatique)
           Mode B : recherche vraie sur le sujet, avec une IA connectee au web   (toi + IA)
  Etape 2  Mode A : traduction en francais, sans sponsors ni nom de chaine      (toi + IA)
           Mode B : scenario + storyboard ecrits par l'IA                       (toi + IA)
  Etape 3  Voix off : un fichier voice.mp3 par chapitre                         (toi)
  Etape 4  Sous-titres, storyboard cale sur la vraie voix, un packet par chapitre (automatique)
  Etape 5  Kit d'animation 3D : l'IA cree chNN_kit.zip a partir du packet       (toi + IA)
  Etape 6  Rendu de chaque chapitre, des 3 miniatures, puis assemblage de VIDEO_FINALE.mp4 (automatique)

  A chaque arret, un encadre ">>> A TOI DE JOUER <<<" affiche la liste numerotee de ce qu'il
  reste a faire, avec les chemins exacts.


DETAIL DES ACTIONS MANUELLES
----------------------------
  Mode A (lien YouTube)
    - il cree A_traduire.txt : copie TOUT son contenu dans une IA ; elle te rend un
      fichier traduction.txt, a mettre dans le dossier du projet. Relis la traduction avant de continuer.
  Mode B (sujet)
    - le programme te propose de DECRIRE ce que tu veux dans la video (ce que tu veux montrer, comment
      elle commence et se termine, prix ou dimensionnements a inclure) : un fichier brief.txt s'ouvre.
      Tu choisis aussi le TYPE de video : explication (comment ca marche) ou installation pas a pas (un chantier
      suivi de bout en bout, sans histoires ni explication du fonctionnement interne).
      Pour un projet deja cree, cree toi-meme brief.txt dans son dossier : l'IA en tient compte en priorite.
    - il cree A_rechercher.txt : copie TOUT dans une IA AVEC RECHERCHE WEB ACTIVEE ; l'IA te
      rend un fichier recherche.md, a mettre dans le dossier du projet.
    - puis il cree A_ecrire.txt : copie TOUT dans une IA (la plus puissante) ; elle te rend
      un fichier scenario.txt, a mettre dans le dossier du projet. Si la reponse est coupee,
      ecris-lui "continue" et mets les morceaux bout a bout.
  Les deux modes
    - voix : pour chaque chapitre, genere l'audio de chapters/chNN/voice.txt et enregistre-le
      sous chapters/chNN/voice.mp3 (debit ideal : environ 3 mots par seconde).
    - kits : donne chapters/chNN/chNN_packet.zip a une IA avec le mode code/fichiers active.
      Si elle ne l'ouvre pas : "Lis d'abord 00_LIRE_EN_PREMIER.md et execute-le".
      Mets le chNN_kit.zip qu'elle te rend dans chapters/chNN/ puis appuie sur ENTREE.


OU SONT LES FICHIERS
--------------------
  Tes projets sont dans le dossier  projects/  (change-le avec la variable YTCP_PROJECTS).

  YTCP_<nom>/
    A_*.txt                  les prompts a coller dans une IA
    traduction.txt / recherche.md / scenario.txt     les reponses de l'IA (tu les enregistres)
    chapters/chNN/           voice.txt, voice.mp3, subtitles.srt, storyboard.md,
                             chNN_packet.zip (pour l'IA) et chNN_kit.zip (ce que l'IA te rend)
    finals/                  chNN_final.mp4, VIDEO_FINALE.mp4 (le resultat),
                             PUBLICATION.txt (titre, description, tags a copier sur YouTube),
                             MINIATURE_1.png, _2, _3 (les 3 miniatures au choix)
    source/  _work/          video d'origine et reglages / fichiers temporaires (supprimables)


OPTIONS
-------
  python pipeline.py --res 2k --fps 60              qualite : --res 720 | 1080 (1K) | 1440 (2K), --fps 30 | 60
                                                    (sinon le programme te pose la question, une fois par projet ;
                                                     2K et 60 i/s = calcul environ 2 fois plus long chacun)
  python pipeline.py --workers 6 --encoder nvenc    rendu plus rapide avec une carte NVIDIA
  python pipeline.py --help                         aide


STYLE VISUEL
------------
  style/STYLE.md decrit le look 3D impose a chaque chapitre : modifie-le librement.
  Tu peux deposer dans style/ref/ quelques images de TES propres videos : elles sont ajoutees
  a chaque packet.


PROBLEMES FREQUENTS
-------------------
  - "ffmpeg introuvable"        : installe-le, FERME puis rouvre le terminal (ou relance l'exe).
  - Le telechargement echoue    : pip install -U "yt-dlp[default]"   (YouTube change souvent)
  - "kit compose en 16:9"       : pour une video verticale, demande a l'IA de refaire le kit
                                  en 1080x1920 natif.
  - Sous-titres peu fiables     : verifie que voice.mp3 correspond bien a voice.txt.
  - Un chapitre echoue au rendu : les autres continuent. Corrige son kit et appuie sur ENTREE : seuls
                                  les chapitres manquants sont refaits.
  - Avertissement Windows / antivirus sur l'exe : c'est frequent pour un petit programme non
    signe. Le code est dans launcher.py (lisible) ; tu peux aussi ne pas utiliser l'exe et
    lancer "python launcher.py" ou "python pipeline.py".
  - Verification complete :     python pipeline.py --check

  Ne refais que des contenus que tu as le droit de reutiliser (droits du createur d'origine et
  conditions de YouTube). Licence MIT. Composants tiers : THIRD_PARTY.md.


=====================================================================================

=== ENGLISH ===


HOW IT WORKS (in short)
-----------------------
You give either a YouTube link or just a topic. The program makes a 3D-animated video dubbed
in French. It does everything that can be automated by itself (download, subtitles, 3D
rendering, final assembly) and it STOPS to tell you exactly what YOU have to do:

    1. it prepares a text (a "prompt") that you paste into an AI (Claude, ChatGPT...)
    2. you save the AI's answer in the file it points to
    3. you come back to the same window and press ENTER: it continues by itself
       (no need to close or relaunch the program)

When it has everything it needs, it renders the video on your PC and gives you the final file.
Nothing is ever redone needlessly: you can close it and resume whenever you want.


GETTING STARTED
---------------
On Windows: double-click   Lancer-YTCOPIE.exe
  - it checks that everything is installed (Python, ffmpeg, libraries, 3D browser);
  - if something is missing, it tells you WHAT, WHY, and installs it with your consent;
  - then it starts the program.
  (If Windows or your antivirus warns you: see "Problems" below.)

Without the exe (Windows, macOS, Linux): open a terminal IN THIS FOLDER and run
    pip install -r requirements.txt
    playwright install chromium
    python pipeline.py
  (you also need ffmpeg: Windows "winget install ffmpeg", macOS "brew install ffmpeg",
   Linux "sudo apt install ffmpeg")

To check everything without running anything:   python pipeline.py --check


WHAT YOU WILL DO BY HAND
------------------------
  - paste prompts (A_*.txt files) into an AI and save its answers
  - make one voice-over per chapter (voice.txt -> voice.mp3) with a text-to-speech tool
    (ElevenLabs, or any other)
  - give each chapter's packet (.zip) to an AI that can code, so it builds the 3D animation
    (it gives you back a chNN_kit.zip). It must NOT do the rendering: your PC does it. The LAST
    chapter's packet also contains MINIATURE.md: the AI draws 3 different thumbnails in it,
    which your PC renders before the final video.


THE 6 STEPS
-----------
  At start, the program asks:  A = YouTube link   B = topic   C = resume a project

  Step 1  Mode A: download the video + transcript                          (automatic)
          Mode B: real research on the topic, with a web-connected AI      (you + AI)
  Step 2  Mode A: translation to French, without sponsors or channel name  (you + AI)
          Mode B: script + storyboard written by the AI                    (you + AI)
  Step 3  Voice-over: one voice.mp3 per chapter                            (you)
  Step 4  Subtitles, storyboard timed on the real voice, one packet per chapter (automatic)
  Step 5  3D animation kit: the AI builds chNN_kit.zip from the packet     (you + AI)
  Step 6  Render each chapter and the 3 thumbnails, then join into VIDEO_FINALE.mp4 (automatic)

  Each time it stops, a ">>> A TOI DE JOUER <<<" box shows the numbered list of what is left
  to do, with the exact paths. (The on-screen messages are in French.)


DETAIL OF THE MANUAL ACTIONS
----------------------------
  Mode A (YouTube link)
    - it creates A_traduire.txt: copy ALL its content into an AI; it gives you a file
      traduction.txt, to put in the project folder. Re-read the translation before going on.
  Mode B (topic)
    - the program offers to DESCRIBE what you want in the video (what to show, how it starts and ends,
      prices or sizing to include): a brief.txt file opens. For an existing project, create brief.txt
      in its folder yourself: the AI follows it first.
    - it creates A_rechercher.txt: copy ALL of it into an AI WITH WEB SEARCH ON; the AI gives
      you a file recherche.md, to put in the project folder.
    - then it creates A_ecrire.txt: copy ALL of it into an AI (the most powerful one); it gives
      you a file scenario.txt, to put in the project folder. If the answer is cut off, tell it
      "continue" and join the pieces.
  Both modes
    - voices: for each chapter, generate the audio of chapters/chNN/voice.txt and save it as
      chapters/chNN/voice.mp3 (ideal pace: about 3 words per second).
    - kits: give chapters/chNN/chNN_packet.zip to an AI with code/files mode on. If it does
      not open it: "Read 00_LIRE_EN_PREMIER.md first and run it". Put the chNN_kit.zip it
      gives you in chapters/chNN/ and press ENTER.


WHERE THE FILES ARE
-------------------
  Your projects are in the  projects/  folder (change it with the YTCP_PROJECTS variable).

  YTCP_<name>/
    A_*.txt                  the prompts to paste into an AI
    traduction.txt / recherche.md / scenario.txt     the AI's answers (you save them)
    chapters/chNN/           voice.txt, voice.mp3, subtitles.srt, storyboard.md,
                             chNN_packet.zip (for the AI) and chNN_kit.zip (what the AI returns)
    finals/                  chNN_final.mp4, VIDEO_FINALE.mp4 (the result),
                             PUBLICATION.txt (title, description, tags to copy to YouTube),
                             MINIATURE_1.png, _2, _3 (the 3 thumbnails to choose from)
    source/  _work/          original video and settings / temporary files (can be deleted)


OPTIONS
-------
  python pipeline.py --res 2k --fps 60              quality: --res 720 | 1080 (1K) | 1440 (2K), --fps 30 | 60
                                                    (otherwise it asks once per project;
                                                     2K and 60 fps = rendering about twice as long each)
  python pipeline.py --workers 6 --encoder nvenc    faster rendering with an NVIDIA card
  python pipeline.py --help                         help


VISUAL STYLE
------------
  style/STYLE.md describes the 3D look imposed on every chapter: edit it freely.
  You can drop a few images from YOUR OWN videos in style/ref/: they are added to each packet.


COMMON PROBLEMS
---------------
  - "ffmpeg not found"          : install it, CLOSE and reopen the terminal (or run the exe again).
  - Download fails              : pip install -U "yt-dlp[default]"   (YouTube changes often)
  - "kit composed in 16:9"      : for a vertical video, ask the AI to rebuild the kit natively
                                  in 1080x1920.
  - Unreliable subtitles        : check that voice.mp3 matches voice.txt.
  - A chapter fails to render   : the others continue. Fix its kit and press ENTER: only the
                                  missing chapters are redone.
  - Windows / antivirus warning on the exe: common for a small unsigned program. The code is
    in launcher.py (readable); you can also skip the exe and run "python launcher.py" or
    "python pipeline.py".
  - Full check:                 python pipeline.py --check

  Only redo content you have the right to reuse (original creator's rights and YouTube's
  terms). MIT license. Third-party components: THIRD_PARTY.md.
