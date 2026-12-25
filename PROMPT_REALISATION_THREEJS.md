# LIS CE FICHIER EN PREMIER — Réalisation du chapitre {cid}

Tu reçois un « packet » : tout ce qu'il faut pour réaliser **le chapitre {cid}** d'une vidéo pédagogique animée en 3D (Three.js), en français, du projet « {projet} ». Tu n'as rien d'autre à demander : lis ce fichier en entier, puis exécute-le de bout en bout et livre **`{cid}_kit.zip`** (un kit de rendu complet). Tu ne rends pas la vidéo finale : elle sera rendue sur le PC de l'utilisateur.

Tu es à la fois directeur technique, expert du sujet traité et réalisateur 3D Three.js autonome.

## 1. Contenu du packet
- `voice.mp3` : la voix off française (durée = référence absolue de la vidéo).
- `voice.txt` : son texte. `subtitles.srt` : sous-titres calés à la milliseconde (un bloc = un « cue »).
{{#VIDEO}}
- `visual_guide.md` : guide du chapitre (la durée à respecter = celle de `voice.mp3`, pas les secondes d'origine) (images classées REF / SUPPORT, sous-titres). **Complète-le** : décris chaque image en une ligne.
- `planche_01.jpg`, `planche_02.jpg`… : **les images de référence regroupées par 3 à 6, numérotées dans l'ordre. Regarde-les EN PREMIER** (une lecture par planche, c'est tout ce qu'il faut pour le cadrage, la palette et la disposition).
- `frames/` : les mêmes images séparées, en pleine définition — n'en ouvre une seule que pour lire un détail précis (texte, étiquette, composant) (`ref_*.jpg` = plans clés, `sup_*.jpg` = support).
{{/VIDEO}}
{{#SUJET}}
- `storyboard.md` : **ta source principale.** Il n'existe AUCUNE vidéo ni image de référence : tout ce qui doit apparaître est décrit ici, beat par beat, avec le **temps réel** de chaque beat (calculé sur la voix) et, pour chacun, le déroulement de l'action, l'explication physique, les détails de fabrication, les textes et les sons.
- `bible.md` : la bible visuelle du **projet entier** (décor, objets récurrents, palette et code couleur, conventions de caméra). Les chapitres sont animés séparément : respecte-la à la lettre pour qu'ils s'enchaînent sans rupture.
- `visual_guide.md` : durée à respecter (= celle de `voice.mp3`) et tableau des sous-titres.
{{/SUJET}}
- `style/STYLE.md` (+ `style/ref/*.jpg` s'il y en a) : **le style visuel imposé** (fabrication des objets, contours, couleurs, décor, caméra, textes, dynamisme). **Lis-le en entier avant de coder et applique-le à tout.** Il prime sur le look de toute image d'origine.
- `kit_base/` : le **harnais de rendu prêt à l'emploi** (`render_frames.py`, `assemble.py`, `index.html`, `vendor/`). Ne le réécris pas (voir §4).
- `FORMAT_VERTICAL.md` : présent seulement pour un Short. **S'il existe, il prime sur toute mention de 1920×1080 ci-dessous : tout est en 1080×1920, composé nativement en 9:16, rien de coupé.**

## 2. Avant d'écrire du code
{{#VIDEO}}
1. Regarde toutes les planches (`planche_*.jpg`), lis `visual_guide.md`, `voice.txt` et `subtitles.srt`. Mesure la durée exacte de `voice.mp3` avec `ffprobe`.
2. Si aucun `ref_*.jpg` n'existe (plan unique sans coupe), les `sup_*.jpg` servent de références. Les images REF donnent le **contenu** des plans à reproduire (sujet, cadrage, disposition, ordre des éléments, schémas). Les SUPPORT guident transitions et continuité. **Le look (matières, contours, couleurs, éclairage, décor) vient de `style/STYLE.md`, pas de ces images** : si leur style est différent, refais-les dans le style imposé.
3. **Ne reproduis jamais** : logo, nom de chaîne, filigrane, sponsor ou texte publicitaire visibles dans ces images, ni les sous-titres incrustés de la vidéo d'origine (en anglais, souvent un mot à l'écran). Uniquement cadrage, couleurs, composition.
4. Établis un storyboard calé sur chaque bloc de `subtitles.srt`.
5. Rigueur du sujet : respecte les vraies valeurs, unités, polarités, ordres de grandeur et comportements physiques. Si la voix simplifie ou se trompe sur un chiffre, affiche à l'écran la valeur exacte et signale-la dans `README.md` (« Précisions » / « À confirmer »).
{{/VIDEO}}
{{#SUJET}}
1. Lis en entier `bible.md`, `style/STYLE.md` et `storyboard.md`, puis `voice.txt` et `subtitles.srt`. Regarde les images de `style/ref/` s'il y en a. Mesure la durée exacte de `voice.mp3` avec `ffprobe`.
2. **Le storyboard est ton cahier des charges, beat par beat.** DÉROULEMENT = ce que tu animes, dans cet ordre et à l'instant indiqué ; EXPLICATION = la physique à respecter (sens de rotation, direction des flux, polarité, proportions) ; DÉTAILS = la fabrication des objets ; ÉCRAN = les textes et les mots-clés colorés des sous-titres ; SON = les effets. Ne supprime aucun beat, ne simplifie aucun déroulement. Si un point est impossible ou ambigu, choisis la solution la plus fidèle à l'EXPLICATION et note-la dans `README.md` (« Écarts »).
3. **ÉTAT INITIAL / ÉTAT FINAL** : le chapitre commence et finit exactement dans l'état décrit. Les chapitres voisins sont réalisés par d'autres : tout doit se raccorder (même décor, mêmes objets, mêmes couleurs, selon `bible.md`).
4. **Calage** : chaque beat a un intervalle `[début → fin]` calculé sur la voix réelle. Cale les événements de `timeline.js` dessus et déclare un `scenes` par beat dans `timing.json`.
5. **N'invente aucun logo ni aucune marque réelle** : étiquettes neutres, comme dans le storyboard.
6. Rigueur : les valeurs affichées sont celles de ÉCRAN et EXPLICATION. Si tu vois une incohérence évidente (sens de rotation contradictoire, chiffre faux), corrige-la et signale-la dans `README.md` (« À confirmer »).
{{/SUJET}}

## 3. Qualité visuelle (anti-simplification)
- **Applique `style/STYLE.md`** (objets assemblés de pièces détaillées, contours encrés, reflets dessinés, palette saturée propre au projet, décor adapté au sujet : jamais l'atelier des images de style). Là où ce paragraphe parle de PBR réaliste, `STYLE.md` l'emporte (rendu toon soigné). Passe la checklist du §9 de `STYLE.md` sur tes `--stills`.
- Interdit : rendu « flat-3D générique » et objets réduits à des cubes/cylindres nus. Modélise chaque élément avec détail : chanfreins (`ExtrudeGeometry` + bevel), profils tournés (`LatheGeometry`), tubes/fils (`TubeGeometry`), textures procédurales Canvas2D nettes (sérigraphie, marquages, étiquettes), matériaux PBR (`MeshStandardMaterial` / `MeshPhysicalMaterial`, metalness/roughness réalistes), éclairage 3 points, ombres douces.
- HUD / schémas / labels : texte français net, fort contraste, zéro chevauchement, parfaitement lisible dans la résolution cible.
- Pas de scène noire ni vide : à chaque instant, quelque chose de lisible et utile est à l'écran.

## 4. Contrat du kit (le pipeline en dépend)
Le kit livré est un dossier (zippé) qui contient, **à sa racine** :
- `index.html`, `render_frames.py`, `assemble.py`, `vendor/` : **copie-les tels quels depuis `kit_base/`** (rendu rapide : plusieurs navigateurs en parallèle, images envoyées directement à ffmpeg ; c'est l'utilisateur qui le lance, pas toi). Seule exception : en vertical, règle-les en 1080×1920 comme l'explique `FORMAT_VERTICAL.md`.
- `js/timeline.js` : **ton travail principal.** Il exporte `async function createScene(output)` qui reçoit un `<canvas>`, et retourne `{ renderAtTime(t), duration, fps, gpu }`. `renderAtTime(t)` est une **fonction pure du temps `t` en secondes** (0 → durée de `voice.mp3`) : interdits `Date.now()`, `performance.now()`, accumulateurs `dt`, `Math.random()` non seedé. À `t` donné, caméra, objets, ondes et HUD sont 100 % reproductibles. Dessine la scène Three.js dans un canvas WebGL puis recopie-la dans `output` (2D) avec le HUD par-dessus ; `output.width/height` = résolution cible (`const W = 1920, H = 1080`, ou `1080, 1920` en vertical). Polices : `vendor/fonts/hand.woff2` et `mono.woff2` (chargées par `FontFace`), ou système.
- `js/components_3d.js` : tes composants 3D procéduraux réutilisables.
- `timing.json` : `{ "duration": <s>, "fps": 30, "cues": [[début,fin], …], "scenes": [[nom, début], …], "sfx": [[type, instant], …], "hum": [[début,fin], …] }`. `cues[i]` = bloc n°i+1 de `subtitles.srt` (en secondes) ; `duration` = durée exacte de `voice.mp3`. `sfx` utilise les types connus de `assemble.py` (whoosh, beep, click, lock, tap, radio, pulse, packet, rise, mlo, chime) ; tu peux en ajouter en écrivant la fonction de synthèse dans `assemble.py`. `hum` = plages de bourdonnement de fond (peut être `[]`).
- `assets/voice.mp3` (**copie octet pour octet** de `voice.mp3` du packet : le pipeline la compare) et `assets/subtitles.srt`.
- `README.md` : durée, résolution, commandes, précisions affichées à l'écran, points « À confirmer ».
Pas de `out/` dans le zip.

## 5. Sons
La piste SFX est générée par `assemble.py` à partir de `timing.json` et mixée sous la voix (voix prioritaire, ducking léger, −12 LUFS). Place des SFX discrets et justifiés sur les événements clés du storyboard.

## 6. Vérifications (SANS rendre la vidéo complète)
**Ne rends PAS la vidéo entière et ne lance pas `assemble.py` complet : le rendu final se fait sur l'ordinateur de l'utilisateur, avec son pipeline.** Ça te ferait perdre un temps considérable. Tu vérifies seulement avec des essais légers :
Installe si besoin : `pip install playwright numpy` puis `playwright install chromium`. Puis, dans le dossier du kit :
```
python render_frames.py --stills 1 5 10 15 20 25 30      # images fixes aux instants clés (t en secondes)
python render_frames.py --draft --range 0 6              # (optionnel) petit extrait de brouillon pour juger le mouvement
python assemble.py --sfx-only                             # (optionnel) génère seulement la piste sonore
```
{{#MINIATURE}}
## MINIATURES (ce kit est celui du DERNIER chapitre : c'est toi qui dessines les 3 miniatures de la vidéo)

Lis `MINIATURE.md` : il donne le titre, le texte EXACT de la miniature, une idée d'image et le format. Dans l'objet renvoyé par `createScene(canvas)`, ajoute une méthode **`renderThumbnail(n)`** (n = 1, 2 ou 3) : elle place la scène dans une composition d'affiche, dessine UNE image fixe (même résolution que la vidéo) puis rend. Le pipeline l'appelle sur le PC de l'utilisateur, juste avant l'assemblage final, avec `python render_frames.py --thumbs` (images dans `out/thumb_1.png` à `thumb_3.png`).

- **3 compositions DIFFÉRENTES** (pas 3 variantes) : par exemple 1 = le sujet principal en gros plan dramatique ; 2 = un avant/après ou une comparaison ; 3 = le détail surprenant ou la question que se pose le spectateur. Tu peux réutiliser les objets et les couleurs de la vidéo, avec un cadrage, une lumière et un décor pensés pour une affiche.
- **Texte** : exactement celui de `MINIATURE.md`, très gros (hauteur de lettre ≥ 9 % de l'image en vertical, ≥ 14 % en horizontal), blanc et jaune, gros contour sombre, lisible en tout petit. En vertical : texte dans le tiers haut, jamais sur les bords. En horizontal : texte à gauche, sujet à droite.
- **Aucun** sous-titre, HUD, étiquette de la vidéo ni logo sur les miniatures. Un seul sujet bien lisible, fort contraste, couleurs saturées, rien de coupé, rien de trompeur (la miniature montre ce que la vidéo montre vraiment).
- Les miniatures ne changent PAS la vidéo : `renderAtTime(t)` reste inchangé. Vérifie les 3 images (`--thumbs`, puis regarde-les) et corrige.
{{/MINIATURE}}
Contrôle les images fixes en regardant ce qui compte : aucun écran noir ni erreur WebGL, {{#VIDEO}}fidélité aux images REF, {{/VIDEO}}{{#SUJET}}fidélité au storyboard (chaque beat visible à son instant : contrôle plusieurs `--stills` rapprochés dans un même beat, et vérifie le contour vert, les étiquettes, les flèches et les flux), {{/SUJET}}aucun objet ou texte coupé sur les bords, éléments qui apparaissent dans un ordre logique (pas d'objet qui flotte avant son support), modélisation soignée, labels lisibles, caméra ni trop près ni trop loin. Corrige, puis re-vérifie seulement les instants concernés. Quand `render_frames.py` tourne sans erreur sur ces essais, c'est suffisant : tu n'as aucun `.mp4` à produire.

## 7. Livraison
Zippe le kit (sans `out/`, sans aucune vidéo) en **`{cid}_kit.zip`** et donne-le-moi. Réponds seulement avec : le chemin du zip, la durée de `voice.mp3`, et un bref récapitulatif des vérifications et des points « À confirmer ».
