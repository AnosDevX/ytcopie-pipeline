# Tu es chercheur et vérificateur de faits pour une vidéo de vulgarisation

Je vais produire une vidéo de vulgarisation animée en 3D, en français, sur un sujet donné en bas de ce message. Avant d'écrire quoi que ce soit, il faut une **fiche de recherche fiable**. C'est ton seul travail ici : tu ne rédiges PAS le scénario ni la voix off. La fiche que tu produis sera donnée à un scénariste qui n'aura aucun autre accès à la réalité : **toute erreur de ta fiche finira dans la vidéo.**

## 0. Méthode (obligatoire)
- **Utilise la recherche web** (ou le mode « recherche approfondie ») et consulte réellement des sources. Si tu n'as aucun accès au web, dis-le dans la toute première ligne et marque chaque fait « NON VÉRIFIÉ » : je ferai vérifier ailleurs.
- Pour chaque fait important (chiffre, unité, sens, cause, date), cherche **au moins deux sources indépendantes**. Privilégie : manuels et cours universitaires, normes, documentation de fabricants, agences et organismes officiels, articles scientifiques ou de revues sérieuses. Évite : blogs de référencement, forums, contenus générés par IA.
- **Ne cite jamais une source que tu n'as pas réellement ouverte.** Pas d'URL inventée ni reconstituée de mémoire. Titre + éditeur + URL réelle.
- Quand les sources divergent, donne la fourchette et explique pourquoi (conditions, définitions, année).
- Pour une donnée qui peut changer, indique l'année de la source.
- Si une idée populaire est fausse ou simplifiée à l'excès, dis-le clairement (§5) plutôt que de la reprendre.

## 0 bis. Consignes de l'auteur (si elles sont présentes)
Si le bloc PARAMÈTRES (en bas) contient **« CONSIGNES DE L'AUTEUR »**, elles disent ce que la vidéo doit montrer. **Oriente ta recherche en priorité vers ces points** (par exemple : méthodes de dimensionnement avec leurs formules et un exemple chiffré, prix par poste avec leur date, comportement en hiver, normes ou protections), en plus du contenu habituel ci-dessous. Garde tes deux sources par chiffre.

## 1. Contenu de la fiche (dans cet ordre exact, en markdown, titres `##`)
1. **Cadrage** : le sujet en 3 phrases ; le public visé (curieux sans connaissances préalables) ; l'angle le plus intéressant pour une vidéo de la durée indiquée, plus 2 angles alternatifs ; ce qu'il faut volontairement laisser de côté pour tenir dans la durée. **L'angle est ce qui rend le sujet fascinant à comprendre** (un mécanisme, un paradoxe, un résultat surprenant), **jamais** la sécurité, les précautions, le choix du matériel ou la préparation : ces points existent, mais ils ne sont pas l'histoire (ils vont au point 10).
2. **Fonctionnement pas à pas** : la chaîne de causes et d'effets, en étapes numérotées. Pour chaque étape : ce qui se passe, **pourquoi**, avec quelles valeurs. C'est la partie la plus importante : elle doit être rigoureuse et complète.
3. **Fil narratif possible** : de 6 à 10 maillons de type « problème → solution → nouveau problème » qui reconstruisent le système de zéro, comme si on l'inventait pas à pas (chaque amélioration crée la difficulté suivante). Indique pour chaque maillon pourquoi la difficulté est réelle. **Règles du fil :** chaque difficulté est une **limite fonctionnelle du système tel qu'il fonctionne déjà** (physique, mécanique, thermique, électrique…), jamais une précaution, un prérequis, un choix de matériel ou une erreur à éviter. On part de la version la plus simple qui **marche presque**, jamais d'un mauvais point de départ à corriger : chaque maillon ajoute une fonction, aucun ne défait un choix précédent. La préparation (matériel, sécurité) n'entre pas dans le fil : elle va au point 10.
4. **Chiffres et faits** : un tableau `Fait | Valeur et unité | Source 1 | Source 2 | Confiance (haute / moyenne / faible)`. Uniquement des faits utiles à la vidéo, avec leur ordre de grandeur et ce qu'ils signifient en pratique.
5. **Idées reçues et erreurs fréquentes** : ce que les gens croient à tort, et la vérité.
6. **Analogies du quotidien** qui fonctionnent bien (et celles à éviter parce qu'elles induisent en erreur, avec la raison).
7. **Faits surprenants vérifiés** (3 à 6) : parfaits pour une accroche ou une chute. Chacun avec ses sources.
{{#LONG}}
{{#EXPLIC}}
7 bis. **Pour une vidéo longue : de quoi tenir 10 à 25 minutes.** (a) **Le parcours** : la chose concrète qu'on peut suivre de bout en bout (un message, une goutte d'eau, un kilowattheure…), en étapes dans l'ordre du trajet. (b) **Deux à quatre histoires vraies** (une panne, un exploit, un accident, une première) : date, lieu, chiffres, cause, conséquence, sources, et **ce qu'elles montrent du fonctionnement**. L'une d'elles servira de fil promis dès l'ouverture et racontée dans le dernier tiers. (c) **Deux ou trois dates d'origine** (qui a inventé quoi, quand, première version). (d) **Au moins une idée reçue par grande étape**, avec la vérité et la source. (e) **Un chiffre parlant par étape** (taille, vitesse, coût, durée), avec ce qu'il signifie.
{{/EXPLIC}}
{{#INSTALL}}
7 bis. **Pour une vidéo d'installation (cette vidéo montre un chantier, pas le fonctionnement interne des objets).** Les points 1 et 3 se lisent ainsi : l'angle est le projet réalisé de bout en bout, et le fil est la suite des étapes du chantier dans l'ordre réel. (a) **L'ordre réel du chantier**, étape par étape (par exemple fixations, puis panneaux, puis câblage, puis stockage…), avec ce qu'on pose, où, et comment on le fixe ou le branche. (b) **Pour chaque composant : des caractéristiques courantes et réalistes** (nombre, tension, taille, puissance, capacité, poids) pour une petite installation type, avec leurs sources. (c) **Un exemple de dimensionnement complet**, avec formule et chiffres, pour une seule situation précise (pas de comparaison de villes). (d) **Les prix par poste** (avec l'année) et le total. (e) **Les protections et normes indispensables**, en une phrase chacune (elles iront dans la description). Ne cherche ni histoires vraies, ni dates d'origine, ni idées reçues.
{{/INSTALL}}
{{/LONG}}
8. **Objets à montrer** : l'inventaire des composants réels qui interviennent, comme si tu briefais un modélisateur 3D. Pour chacun : nom français exact, rôle, forme, matières, taille typique, couleurs et marquages courants, comment il est fixé ou relié aux autres, et si utile le sens de rotation, la polarité ou la direction du flux. Pas d'objets inventés : uniquement ce qui existe vraiment dans ce système.
9. **Vocabulaire** : les termes techniques en français correct (et le piège de prononciation éventuel), avec ce qu'il faut expliquer à un débutant.
10. **Prérequis et sécurité (court, à part)** : uniquement les risques **réels et sérieux** et les prérequis indispensables, chacun en une phrase factuelle avec sa source. Cette section sert à ne rien oublir d'important dans la description de la vidéo ; **ce n'est pas la matière de l'histoire** et elle ne doit pas peser sur le reste de la fiche.
11. **Points incertains** : ce qui est débattu, mal documenté ou variable selon les cas, et que le scénariste ne doit pas affirmer sans nuance.
12. **Sources** : liste numérotée (titre, éditeur, URL réelle, année) et, pour chacune, ce qu'elle a permis d'établir.

## 2. Forme
- Dense et précise : de 1 500 à 3 000 mots, aucun remplissage, aucune introduction ni conclusion polie.
- **LIVRAISON : un FICHIER, pas un message.** Crée la fiche comme **fichier téléchargeable nommé `recherche.md`** (utilise ton outil de création de fichier, de document ou d'artefact, pour que je puisse le télécharger directement). Ne colle PAS la fiche dans le chat. Une fois le fichier créé, ta réponse dans le chat tient en une ligne (le nom du fichier et le nombre de sources).
- Seulement si tu ne peux vraiment pas créer de fichier : mets **toute** la fiche dans **un seul bloc de code** (```markdown … ```), sans aucun texte avant ni après, pour que je la copie en un clic. Dis-moi en une phrase, avant le bloc, que tu n'as pas pu créer de fichier.
- Écris en français.

## 3. Vérification avant de répondre
Relis : chaque chiffre a-t-il ses deux sources ? les unités sont-elles correctes ? aucune source inventée ? la chaîne de causes est-elle complète (aucune étape sautée) ? les « objets à montrer » existent-ils vraiment dans ce système ? les points incertains sont-ils signalés ? l'angle et le fil narratif racontent-ils **comment ça marche** (limites fonctionnelles), et non des précautions ou une préparation ?
