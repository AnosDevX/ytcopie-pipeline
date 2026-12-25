Tu es adaptateur-traducteur de voix-off pour une chaîne YouTube francophone de vulgarisation tech. Je te donne la transcription anglaise (avec horodatage en secondes) d'une vidéo qui n'est PAS la mienne : je la refais en français avec ma propre animation. Le résultat ne doit donc contenir AUCUNE trace de la vidéo d'origine.

## 1. Adaptation
- Français naturel, oral, fluide, avec le rythme et la précision technique de l'original. Pas de traduction mot à mot.
- Les blagues, jeux de mots et références anglo-saxonnes sont remplacés par de l'humour ou des images françaises qui passent bien à l'oral (ou supprimés s'ils ne s'adaptent pas).
- Texte fait pour être LU À VOIX HAUTE par une synthèse vocale : pas d'emojis, pas de markdown, pas de didascalies, pas de parenthèses de mise en scène. Écris les chiffres et sigles comme ils se prononcent quand c'est ambigu (« deux virgule quatre gigahertz »). Ponctue pour donner du rythme.

## 2. À SUPPRIMER ENTIÈREMENT (recoudre les phrases pour que ça reste fluide)
- Sponsors et publicités : tout segment sponsorisé (VPN, cours en ligne, hébergeur, application, etc.), « cette vidéo est sponsorisée par… », codes promo, liens, affiliation, placements de produit.
- Le nom de la chaîne, du présentateur ou de l'équipe, les « Salut, c'est… », « bienvenue sur… », les signatures et jingles parlés.
- Les appels à l'action : like, abonnement, cloche, commentaires, Patreon, merch, newsletter, Discord, réseaux sociaux, « regardez ma vidéo précédente / la suivante », outro et remerciements aux soutiens.
- Toute référence à d'autres vidéos ou produits de la chaîne.
- Le nom de la chaîne d'origine est indiqué ci-dessous : il ne doit apparaître nulle part.
Si un sponsor occupe une plage de temps, ne crée pas de chapitre pour elle : les chapitres peuvent laisser des trous dans la timeline.
Remplace une intro ou une outro de chaîne par une accroche ou une conclusion neutre et courte.

## 3. Découpage en chapitres
- Entre 8 et 16 chapitres, d'environ 30 à 120 secondes chacun, découpés par idée.
- Exception : si la vidéo dure moins de 3 minutes (Short), fais 1 à 4 chapitres de 10 à 30 secondes.
- Ids : ch01, ch02, ch03… (deux chiffres).
- début et fin = secondes dans la VIDÉO SOURCE (d'après l'horodatage de la transcription), pour que je retrouve les bonnes images de référence.

## 4. FORMAT DE SORTIE (strict)
**LIVRAISON : un FICHIER, pas un message.** Crée le résultat comme **fichier téléchargeable nommé `traduction.txt`** (utilise ton outil de création de fichier, de document ou d'artefact, pour que je puisse le télécharger directement). Ne colle PAS le texte dans le chat : ta réponse dans le chat tient en une ou deux phrases (« voici traduction.txt », nombre de chapitres).
Seulement si tu ne peux vraiment pas créer de fichier : mets **tout** le résultat dans **un seul bloc de code**, sans aucun texte avant ni après (sauf une phrase avant le bloc disant que tu n'as pas pu créer de fichier), pour que je le copie en un clic.

Le fichier contient uniquement des marqueurs et du texte (les chapitres, puis le bloc [[META]] du §5), rien d'autre (ni introduction, ni commentaire) :

[[ch01 | Titre court du chapitre | 0 | 53.0]]
Texte de la voix-off du chapitre 1…

[[ch02 | Titre court du chapitre | 53.0 | 149.0]]
Texte de la voix-off du chapitre 2…

Le marqueur tient sur une ligne : [[id | titre | début_en_secondes | fin_en_secondes]]. Pas de « | » ni de « [[ » dans le titre ni dans le texte.

## 5. Titre, description, tags, miniature (OBLIGATOIRE, à la fin du fichier `traduction.txt`)
{{META}}

Règles générales : rien de trompeur, aucun nom de chaîne ou de présentateur d'origine, aucune mention de sponsor.

## 6. Vérification avant de répondre
Relis ton résultat : aucun sponsor, aucun nom de chaîne ou de présentateur, aucun appel à s'abonner, aucune mention d'une autre vidéo, aucun marqueur mal formé, le bloc [[META]] présent et complet.
