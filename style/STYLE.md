# STYLE VISUEL À APPLIQUER (prioritaire sur le style des images de la vidéo d'origine)

Les images du packet (`planche_*.jpg`, `frames/`) te disent **QUOI montrer** (sujet, ordre, cadrage, composition). Si le packet contient `storyboard.md` à la place (création à partir d'un sujet, sans images d'origine), c'est lui qui dit QUOI montrer, beat par beat. **Ce fichier dit COMMENT le dessiner.** Si une image d'origine a un autre look (flat, réaliste, schéma…), tu gardes son contenu mais tu le refais dans le style ci-dessous.

Images de référence (**facultatives**) : si le dossier `style/ref/` contient des images (les tiennes, voir `style/ref/LISEZMOI.txt`), regarde-les avant d'écrire du code. Elles servent à juger la **précision de fabrication** des objets (vis, chanfreins, câbles, supports, plaques), les **éléments d'interface** (pastilles d'étiquette, barres de progression, cartes comparatives) et le **dynamisme** (contour vert qui s'allume, étiquette qui apparaît, coque qui devient transparente, flèche qui se dessine, pièce qui rougit). S'il n'y en a pas, tout est décrit dans ce fichier : suis-le à la lettre.

Ne reproduis **jamais** les marques, textes, logos ni le décor visibles sur des images de référence : invente des étiquettes et un décor neutres, liés au sujet du chapitre. Ce sont des références de **style**, pas de contenu.

**Ce qu'on retient** : la **précision de fabrication** des objets, leur **fini** et leurs matières, la **qualité des couleurs**, et le **dynamisme** des animations. Le décor de chaque vidéo est inventé pour son sujet (§5).

## 1. L'idée en une phrase
Une **maquette soignée posée dans un décor choisi pour le sujet** : objets 3D **cartoon très soignés**, aux contours encrés, aux couleurs franches et brillantes, assemblés comme de vraies pièces mécaniques (vis, rivets, supports, câbles, étiquettes). Ce n'est pas du photoréalisme : c'est la **précision de fabrication** et le **fini** des objets qui les rendent crédibles et agréables à regarder.

## 2. Comment les objets sont construits (le plus important)
1. **Aucun objet n'est une forme nue.** Chaque objet est un assemblage de 5 à 30 pièces : corps, couvercle, support, pied, vis, rondelle, câble, étiquette. Un moteur a un capot, des ailettes, un axe, une plaque signalétique. Une batterie a des bornes, des câbles rouge/noir, un afficheur.
2. **Tout a une épaisseur et un chanfrein.** Aucune surface infiniment fine, aucun angle vif : `ExtrudeGeometry` avec `bevelEnabled` (bevelSize/bevelThickness 0.01 à 0.03), `RoundedBox` fait maison, tôles avec une vraie épaisseur et un bord arrondi.
3. **Détails de fixation visibles** : têtes de vis/rivets en rangées régulières sur les bords (petits cylindres ou sphères aplaties gris clair), rondelles, écrous, charnières, équerres, pieds réglables, rails avec fentes.
4. **Câbles et tuyaux réels** : `TubeGeometry` le long d'une courbe qui part d'une vraie borne et arrive à une vraie borne, avec des boucles naturelles (jamais une ligne droite raide). Rouge = +, noir = −.
5. **Étiquettes et marquages** : textures Canvas2D nettes (plaque « 12 V », barres de charge vertes, flèches, numéros, petites inscriptions) collées sur les objets, en français ou neutres.
6. **Formes un peu irrégulières, dessinées à la main** : pales facettées en « cristal », ailettes légèrement différentes les unes des autres, silhouettes avec des plans francs plutôt que des courbes parfaites. Ça donne le côté illustré.
7. **Coupes et ouvertures** (petits objets et pièces seulement, jamais un bâtiment : voir §5) : pour expliquer l'intérieur, **ouvre l'objet en coupe** (une moitié de capot retirée, bord de coupe d'épaisseur visible) plutôt que de le rendre transparent. Les pièces mobiles apparaissent à l'intérieur.
8. **Échelle crédible** : objets posés sur la surface du décor avec une ombre de contact, de vraies proportions, et quelques petits éléments d'échelle propres au décor choisi.
9. **Zoom matière** : pour un détail clé, une caméra macro montre l'objet en très gros plan (une pale creuse avec ses canaux, une soudure, une vis), avec le même niveau de finition.

10. **Exemples de pièces de précision** (ils montrent le niveau de finition attendu pour n'importe quel sujet ; adapte-les à l'objet réel) : arbre argenté avec rainure et bout chanfreiné, palier en fonte bleu nuit boulonné sur un châssis à rails gradués ; bobines de cuivre enroulées en couches visibles ; aimants rouge/blanc avec lettres N/S ; circuit imprimé vert avec composants minuscules et pistes ; radiateur à ailettes en nid d'abeille ; roue avec pneu à sculptures et jante à branches ; boîtier alu à ailettes avec afficheur noir ; connecteurs avec cosses colorées (U/V/W). Chaque pièce a **sa matière propre** (cuivre, laiton, alu brossé, caoutchouc, fonte peinte, plastique).
11. **Même décor d'un plan à l'autre** : le décor défini dans la bible reste identique d'un chapitre à l'autre, pour la continuité ; seuls les objets et leur disposition changent.

## 3. Rendu (shading)
- Look **toon/illustré** : `MeshToonMaterial` avec un dégradé à 3 ou 4 paliers (`gradientMap`), ou `MeshStandardMaterial` peu métallique, très peu rugueux, avec un éclairage doux. Pas de PBR réaliste froid.
- **Contours encrés** noirs/bleu nuit fins (≈ 2–3 px en 1080 de large) sur tous les objets : technique « coque inversée » (copie du mesh en `BackSide`, agrandie légèrement, noire, `MeshBasicMaterial`) ou post-process d'arêtes. L'épaisseur du trait reste stable à l'écran.
- **Reflets « autocollants »** : petites taches blanches nettes (formes de brillance découpées) sur les surfaces lisses : pales, capot, roues, batterie. Ce sont des formes dessinées, pas des reflets flous.
- Ombres douces et peu contrastées, ombre de contact marquée sous chaque objet. Légère occlusion ambiante dans les creux.
- Matières translucides (pales bleu glace, vitres) : semi-transparentes avec contour, jamais invisibles.
- **Métaux** (alu, acier brossé, arbres) : dégradé doux du clair au sombre le long de la forme + un ou deux reflets nets en bande, pas de reflets d'environnement flous. Cuivre et laiton : orange/or chaud avec bord plus clair sur les arêtes.
- **Vue radiographique** : pour montrer l'intérieur, la coque passe progressivement à ~25 % d'opacité (contour conservé) pendant que les éléments internes apparaissent.
- Mise au point légère, jamais de flou lourd. Pas de bruit de pellicule, pas de bloom excessif.

## 4. Couleurs
Ce qu'il faut garder de la référence, c'est la **qualité** des couleurs, pas ses teintes :
- **Saturées, propres, franches** : jamais de gris terne ni de pastel délavé ; les objets « sortent » de l'image.
- **Chaque projet a sa propre palette**, fixée dans la bible : **une couleur dominante** liée au sujet, **une couleur d'accent complémentaire** (opposée sur le cercle chromatique) pour les points d'intérêt, des neutres (blanc cassé, charbon ou bleu nuit), la couleur de surbrillance de la pièce expliquée (vert néon par défaut), et **une couleur par notion** (flux, chaleur, force, signal…) réutilisée partout, y compris pour les mots-clés des sous-titres.
- **Le décor est plus calme que les objets** : moins saturé, moins contrasté, pour que l'objet expliqué ressorte toujours.
- Chaque matière a sa teinte de finition propre et son arête plus claire. Teintes données **à titre d'exemples** de finition (à adapter à tes objets) :

| Matière / rôle | Exemple de teinte |
|---|---|
| Pièce principale jaune moutarde | #EBA82C (ombre #B97A12) |
| Pièce translucide bleu glace | #BFD9F2 (contour #1B2A4A) |
| Pièce chaude orange brûlé | #D9622B, #B8431B |
| Boîtier crème / blanc cassé | #F4EFE3 |
| Métal sombre / supports | #2A3347, #1B2236 |
| Alu / acier brossé | #C9CED6 → #8E96A3 |
| Cuivre / bobines | #C8743A (arête claire #E8A06A) |
| Laiton / colliers | #D9B15A |
| Aimant | rouge #D93030 et blanc #F2F2F2, lettres N/S noires |
| Voyant, charge, OK, surbrillance de la pièce expliquée | vert vif #33D14A (néon) |
| Flammes | jaune #FFD23A → orange #FF8A1F → rouge #E8431A, en couches nettes |

## 5. Décor
Le décor est **à inventer pour chaque sujet et chaque projet**, et il doit être **différent de celui des vidéos de référence**. Il sert l'histoire : une cuisine pour un four, un garage, un toit ou un jardin, un laboratoire, un intérieur, un chantier, un studio sur fond uni en dégradé, un diorama miniature (seulement pour un objet seul, jamais pour un bâtiment ou un lieu réel : voir ci-dessous)…
- Défini **une seule fois** dans la bible (surface de pose, fond, éclairage, quelques éléments d'échelle), puis **identique dans tous les chapitres**.
- Simple et lisible : une **surface de pose** qui reçoit l'ombre de contact des objets et donne l'échelle, un fond plus calme que les objets, quelques éléments de vie discrets qui ne volent jamais la vedette à l'objet expliqué.
- Même finition que les objets (contours, matières, couleurs franches), pour que tout appartienne au même monde.
- **Interdit de recopier le décor d'une image de référence** (atelier, mur d'outils, tapis quadrillé, écran au fond…) : ces éléments appartiennent à un autre créateur. Invente le décor du sujet.
- Si le sujet n'a pas de lieu naturel (espace, océan, schéma abstrait), garde le même langage visuel : décor épuré, formes franches, mêmes contours, couleurs saturées.

### Sujets qui se passent dans un lieu réel (maison, jardin, cabane, rue, chantier, cour…)
Quand le sujet est une installation dans un vrai endroit, **le monde est réel et complet, pas une maquette flottante** :
- **Bâtiments entiers et fermés** : une maison, une cabane ou un abri a ses quatre murs, son toit, ses portes et ses fenêtres. **Ne coupe JAMAIS un bâtiment en deux ni ne lui retire une façade ou un pan de mur.** Pour montrer l'intérieur, la caméra entre par une porte ou une fenêtre ouverte et montre une vraie pièce complète, ou bien on montre l'intérieur dans une scène à part (une pièce entière).
- **Un vrai sol qui continue jusqu'à l'horizon** : herbe, terre, gravier, dalle, chemin, avec des textures et des variations. **Jamais un morceau de terrain, un socle, un plateau ou une île qui flotte** dans le vide ou dans le ciel, jamais de bord de terrain visible.
- **Une scène apaisante, agréable à regarder** : pour une maison isolée, on voit la maison, son jardin, des arbres, des **montagnes ou des collines au loin**, des champs ou des terrains vides, un chemin, une lumière douce (matin clair ou fin d'après-midi dorée), un ciel calme. Des couleurs naturelles et harmonieuses, sans rien de chargé ni d'agressif, et du calme autour de l'objet expliqué.
- **Une scène bien fournie et réaliste** : jamais de grandes surfaces vides près de la maison. Plusieurs sortes d'arbres de tailles différentes (et des buissons), de l'herbe avec des touffes, des fleurs et des zones de terre, un potager ou des plates-bandes, une clôture, un portail, un chemin de gravier, quelques objets de vie posés (arrosoir, brouette, outils, tas de bois, chaise), des détails d'animation légers (herbe et feuilles qui bougent, oiseaux, nuages qui avancent, fumée). Les proportions, les matières (tuiles, bois, pierre, crépi, métal) et les variations de couleur sont celles de la vraie vie : rien de répété à l'identique, rien de parfaitement lisse.
- **Un vrai ciel et un vrai paysage derrière** : horizon, nuages, soleil ou lumière du jour, arbres, haie ou clôture, une route ou un voisin au loin. La lumière vient du ciel, les ombres tombent sur le sol.
- **Les détails sous terre ou à l'intérieur d'un objet** (une cuve enterrée, un tuyau, l'intérieur d'un boîtier) se montrent par un zoom caméra sur l'objet, ou par une **tranchée ouverte dans le sol** qui reste entourée de vrai terrain. La coupe (§2, point 7) ne s'applique qu'aux **petits objets et aux pièces** (un filtre, une pompe, un boîtier), jamais à un bâtiment ou au paysage.
- **Échelle réelle** : une porte à taille d'homme, un arbre plus haut que la maison, de l'herbe, des pierres, des outils posés. La caméra se déplace dans ce monde (travelling, grue, passage d'un point de vue à l'autre) au lieu de tourner autour d'un objet posé.

## 6. Flux et effets (stylisés, jamais réalistes)
- Air, eau, courant, signal : **rubans blancs courbes** à bouts effilés (`TubeGeometry` aplati ou ruban en spirale), qui glissent et tournent autour de l'objet. Ils traversent et enroulent les pièces.
- Feu, étincelles, explosion : **formes dessinées en couches** (3 à 4 plans jaune/orange/rouge à contour), qui ondulent. Pas de particules floues.
- Électricité, charge : petits traits lumineux qui parcourent les câbles, voyants qui s'allument.
- Pièce mise en avant : **contour coloré lumineux** (vert, jaune ou bleu) tout autour + un petit titre au-dessus.

## 7. Caméra et mouvement
- Caméra **proche, légèrement plongeante, en 3/4** : l'objet remplit le cadre (en vertical, il occupe la hauteur). Jamais de plan large vide.
- Mouvements lents et fluides : travelling, orbite douce, rapprochement vers un détail. Ease-in/ease-out sur tout (jamais linéaire).
- Les pièces **arrivent en place** : elles glissent, pivotent ou se vissent dans leur logement, avec un petit rebond. Les rotors tournent en continu pendant qu'on en parle.
- Une idée par plan, un changement de plan à chaque nouvelle phrase importante de la voix. Rythme soutenu (un plan dure en général 1,5 à 4 s).
- Toujours une pure fonction du temps `t` (contrat du kit) : pas de simulation dépendante de l'état.

## 7 bis. Dynamisme des animations (ce qui fait la différence)
Rien n'est jamais statique plus d'une demi-seconde. Chaque phrase de la voix déclenche un **événement visuel précis** sur l'objet dont on parle. Catalogue à utiliser et à enchaîner :
1. **Surbrillance de focalisation** : quand la voix nomme une pièce, un **contour néon vert** (≈ 4 px) s'allume autour d'elle en 0,2 s, pulse légèrement tant qu'on en parle, puis s'éteint. Le reste de la scène baisse un peu en contraste.
2. **Étiquette-pastille** : petite pastille arrondie en verre dépoli (blanc translucide, ombre douce), avec un point de couleur à gauche et le nom en majuscules grasses, reliée à la pièce par un **fin trait vertical**. Elle apparaît avec un petit « pop » (échelle 0,6 → 1,05 → 1,0 en 0,25 s) et disparaît en fondu.
3. **Flèches** : flèches courbes épaisses qui se **dessinent** le long de leur trajectoire (tracé progressif) pour montrer un mouvement (rotation, demi-tour), petites flèches jaunes qui pulsent pour montrer des forces (attraction/répulsion), traits en pointillés pour une trajectoire.
4. **Loupe** : un cercle blanc à contour épais agrandit un détail (feuilles isolées, ailettes) avec le même niveau de finition, relié à la zone d'origine.
5. **Mouvement physique crédible** : les pièces mobiles tournent, pivotent ou glissent avec inertie (accélération progressive, léger dépassement), jamais à vitesse constante dès la première image. Rotors : tournent en continu.
6. **Flux d'énergie** : points ou traits lumineux (rouge, jaune, bleu selon la nature) qui **parcourent les câbles** de la source à la destination, voyants qui s'allument dans l'ordre. Lueur douce quand un composant « travaille » (bobine qui s'illumine en jaune).
7. **Changement d'état par la couleur** : une pièce qui chauffe passe du métal au orange puis au rouge ; une batterie se remplit (barre verte) ; une barre de progression monte avec le chiffre qui défile.
8. **Cartes comparatives** : carte blanche arrondie avec barres colorées et pourcentage, qui entre par le haut en glissant et en rebondissant légèrement.
9. **Apparition des objets** : chaque objet nouveau **tombe, glisse ou se pose** sur la surface de pose avec son ombre de contact (jamais un simple fondu), ou se construit pièce par pièce quand on explique son contenu.
10. **Caméra qui accompagne** : à chaque nouvelle phrase, un mouvement (rapprochement vers la pièce, orbite de 10 à 30°, recul pour montrer l'ensemble) avec ease-in-out. Jamais de caméra fixe pendant plus de 2 s. En vertical : l'objet reste centré dans la zone libre entre les titres en haut et les sous-titres en bas.
11. **Transitions entre plans** : le même décor reste en place ; la caméra glisse vers un autre objet posé sur la surface, ou l'objet courant se transforme (coque → radiographie → cellules). Pas de coupe sèche sans mouvement.
12. **Mots-clés synchronisés** : le mot-clé du sous-titre se colore au moment où il est prononcé, avec la même couleur que l'élément correspondant dans la scène (courant = cyan, chaleur = orange, pièce étudiée = jaune).
Chaque bloc du `subtitles.srt` doit donc avoir son événement visuel noté dans le storyboard (surbrillance, étiquette, flèche, mouvement…), et pas seulement un changement de cadrage.

## 8. Textes à l'écran
- **Sous-titres** : gros, gras, sans empattement, blancs avec contour noir épais, centrés en bas, un à quatre mots à la fois, les mots-clés du sujet colorés (ex. air = bleu, chaleur/carburant = orange, pièce principale = jaune).
- **Titres de plan** : mot ou expression courte en haut, gras blanc contour sombre, avec un **trait de soulignement coloré** (jaune, bleu ou orange selon le sujet) sous le mot.
- **Annotations** : petites étiquettes avec flèche épaisse colorée (ex. « air », « avance ») posées dans la scène.
- Texte français net, lisible à la résolution cible, zéro chevauchement avec les éléments importants.

## 9. Contrôle qualité avant de livrer (sur les `--stills`)
Pour chaque image de contrôle, vérifie :
- [ ] Les objets ont des contours encrés, des chanfreins, des vis/rivets/étiquettes visibles.
- [ ] Au moins un reflet blanc dessiné sur chaque surface lisse principale.
- [ ] La palette est saturée, avec une dominante, un accent complémentaire et un décor plus calme que les objets.
- [ ] Pour un lieu réel (maison, jardin, cabane…) : bâtiment entier et fermé, sol continu jusqu'à l'horizon, vrai ciel, aucun morceau de terrain ni bâtiment coupé qui flotte.
- [ ] Le décor est adapté au sujet, identique d'un chapitre à l'autre, et ne reprend PAS celui des références (mur perforé, tapis bleu quadrillé, outils au mur, écran au fond).
- [ ] Aucune forme nue (cube, cylindre, sphère sans détail) ni surface sans épaisseur.
- [ ] Aucune marque, aucun logo ni texte repris des références de style.
- [ ] Chaque bloc du SRT a un événement visuel précis (§7 bis), vérifié sur une suite de `--stills` rapprochés (ex. t, t+0,3 s, t+0,6 s) : l'image change réellement d'une capture à l'autre.
- [ ] Les étiquettes sont des pastilles reliées à leur pièce, la pièce citée a son contour vert, les flèches se dessinent.
