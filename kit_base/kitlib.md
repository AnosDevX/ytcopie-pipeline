# kitlib.js : la bibliothèque fournie (à utiliser, pas à réécrire)

`js/kitlib.js` est déjà écrite et testée. Elle donne le style de la chaîne (toon + contours encrés), un **monde complet** (sol jusqu'à l'horizon, collines, montagnes, arbres, ciel, nuages), des maisons, des éléments de jardin, des pièces techniques, la caméra, l'animation et les sous-titres. **Importe-la et assemble : n'écris que ce qui manque.** Si ton sujet a besoin d'un objet qu'elle n'a pas, code-le toi-même dans `js/components_3d.js` avec les mêmes briques (`box`, `cyl`, `ball`, `cone`, `tube`, `mesh`, `toon`, `label`, `screwRow`…) pour garder le même rendu.

```js
import * as L from './kitlib.js';
const { THREE, V, group, box, cyl, ball, k, win, pop } = L;
const W = 1920, H = 1080;                       // 1080, 1920 en vertical
export async function createScene(output) {
  const st = await L.createStage(output, { W, H, fov: 34, shadow: 22 });   // renderer, scène, caméra, lumières
  st.setSky('golden');                          // day morning golden dusk night overcast
  const world = L.makeWorld(st.scene);          // sol, collines, champs, montagnes, bois, nuages
  const house = L.makeHouse(world.group, { w: 8, d: 6, h: 3 });            // house.anchors : door, gutterEnd, gutterTop, roofTop…
  /* … tes objets … */
  return { duration: DUR, fps: 30, gpu: st.gpu,                            // st.gpu est une CHAÎNE (nom de la carte)
    renderAtTime(t) { st.camTrack(CAM, t); world.update(t); /* animations */ st.draw(); drawSubs… } };
}
```
`CAM = [[t, [x,y,z], [cibleX,cibleY,cibleZ]], …]` (position et cible interpolées en douceur). Tout est une **fonction pure de `t`**.

## Scène et ciel
- `createStage(output,{W,H,fov,shadow,ink})` → `{scene,cam,renderer,sun,hemi,gpu,setSky,setCam,camTrack,draw,present,ctx}`. `shadow` = demi-largeur (m) de la zone qui reçoit des ombres, autour de l'origine.
- `setSky('day'|'morning'|'golden'|'dusk'|'night'|'overcast')` ou `setSky(skyMix('day','dusk',u))` pour un changement progressif. `SKY` liste les préréglages.
- `setInk(W,H,px,couleur)` règle l'épaisseur des contours.

## Le monde
- `makeWorld(scene,{R0,grass,trees,rural})` → `{group,update(t),clouds,updaters}` : parcelle plate de rayon `R0` (42 m), puis collines, champs, bois, montagnes bleutées. **Mets tout ce qui est posé au sol dans `world.group`** (le sol est à y = 0). Appelle `world.update(t)` à chaque image (nuages, oiseaux, balancement).
- Arbres : `makeTree(parent,[x,0,z],{kind:'round'|'pine'|'birch'|'poplar'|'autumn',h,seed})`, `scatterTrees(parent,{count,rMin,rMax,avoid:[{x,z,r}]})`, `makeBush(parent,pos,{s,flowers})`, `makeFlowerPatch(parent,x,z,rayon,{count,colors})`, `makeGrassTufts(parent,{count,rMax,avoid})`, `makeRock(parent,pos,s)`.
- Vie : `makeBirds(world,{n})`, `sway(world,[arbres],amplitude)`, `makeRain(parent,{n,area,h})` → `.update(t,on)`.

## Bâtiments et jardin
- `makeHouse(parent,{w,d,h,pitch,wall,roof,door,wood,chimney,gutter,windows:{list:[[mur,x,y,largeur,hauteur]],doorX},pos,rotY})` : maison **entière et fermée** (murs, toit à tuiles, porte, fenêtres avec volets, cheminée, gouttière et descente). `wood:true` + petites dimensions = cabane. Face avant = +z. Renvoie `{g,anchors}`.
- `makeFence(parent,[[x,z],…])`, `makePath(parent,[[x,z],…],{width})`, `makeVegBed`, `makeWateringCan`, `makeWheelbarrow`, `makeWoodPile`, `makeBench`.

## Pièces techniques (paramétrables)
`makeTank(parent,pos,{kind:'ibc'|'barrel'|'cuve'|'buried',r,h,color})` → `{g,anchors:{inlet,outlet}}`, `makePump`, `makeFilter`, `makeValve`, `makePipe(parent,[pts],{r,color})`, `makeCable`, `makeSolarPanel(parent,pos,{w,h,rotX,rotY})` (pos[1] > 0 ajoute les pieds), `makeBattery`, `makeEnclosure(…,{text})`.

## Catalogue de pièces de base : `js/parts.js` (à prendre et assembler)
`import * as P from './parts.js'` : **chaque pièce est réglable (taille en mètres, couleur, matière)** et se pose avec `P.nom(parent, [x,y,z], {options})`. Origine = centre de la base (au sol), `rotY` = rotation verticale. Certaines renvoient `g.userData.anchors` (points utiles). `P.listParts()` donne la liste ; `P.PARTS[nom]` pour choisir par nom.
- **Niveau de détail** : les matières ont du **relief** (veinage et nœuds du bois, joints de brique), les murs `brick` et `stone` sont faits de **vraies briques et pierres une à une**, le toit de **vraies tuiles qui se chevauchent**, les arbres ont écorce, empattement, branches et feuillage en amas ; `makePipe(…,{clamps:true})` ajoute raccords et colliers ; planches clouées, caisse à lattes, chaise à barreaux, tasse et seau avec bords et anses.
- **Matières** : `P.mat('wood'|'planks'|'metal'|'brick'|'stone'|'concrete'|'plaster'|'tile'|'roofTile'|'soil'|'gravel'|'fabric', '#couleur', {tile})` → à passer en `{mat: …}` à `box`, `cyl`… (1 carreau de texture = `tile` mètres).
- **Maison détaillée : `P.house(parent,[x,0,z],{w,d,h,floors:1|2,kind:'plaster'|'brick'|'stone',color,roofColor,doorColor,shutterColor,chimney,porch,dormer,flowerBoxes,rotY,seed})`** : à préférer à `makeHouse` pour tout village, maison ou ferme : vraies briques ou pierres, soubassement en pierre, chaînage d'angle, toit à vraies tuiles, cheminée en briques, porche avec marches et lanterne, fenêtres à petits carreaux avec volets à lames, jardinières fleuries, lucarnes, gouttières. Renvoie `g.userData.anchors` (`door`, `roofTop`, `gutterEnd`, `gutterTop`, `chimneyTop`). Varie `kind`, couleurs, `floors` et `dormer` d'une maison à l'autre.
- **Bois et structure** : `plank{l,w,t,color,stand}`, `beam{l,s,s2,axis:'x'|'y'|'z'}` (poutre, chevron, poteau), `deck{w,d,bw}` (terrasse/plancher sur lambourdes), `slab{w,d,t}` (dalle/fondation), `wall{w,h,t,kind:'plaster'|'brick'|'stone'|'wood'|'concrete',color,openings:[{x,y,w,h,type:'window'|'door'|'hole'}]}` (mur détaillé avec ouvertures), `windowFrame{w,h,shutters}`, `door{w,h,color}`, `roof{w,d,pitch,kind:'gable'|'mono'|'flat',color,ov}`, `stairs{n,rise,run,w}`, `ladder{h,w}`, `railing{l,h}`.
- **Métal** : `bar{l,r,axis}`, `profile{l,s,t,kind:'L'|'U'|'T'|'I'|'rect'}`, `plate{w,h,t,holes}`, `bracket`, `bolt`, `hinge`, `spring{r,l,turns}`, `gear{r,teeth}`, `wheel{r,w}`.
- **Tuyauterie** : `elbow`, `tee`, `flange`, `hose(parent,[pts],{r,color})`, `tap`, `sprinkler` (et `makePipe`, `makeValve` de kitlib).
- **Nature** : `forestTree{kind:'pine'|'round'|'birch'|'poplar'|'autumn',h}` (arbre de forêt), `gardenTree{kind:'fruit'|'cherry'|'oak'|'olive'|'palm',h}` (arbre de jardin), `hedge{l,h,t}`, `log`, `stump`, `pottedPlant`.
- **Objets et outils** : `mug`, `bottle`, `bucket`, `jerrycan`, `crate`, `cardboardBox`, `sack`, `table`, `chair`, `shelf`, `lamp`, `bulb{on}`, `socket`, `cableReel`, `toolbox`, `hammer`, `wrench`, `screwdriver`, `drill`, `shovel`, `sign{text}`, `arrow3D`, `screen{text}`.
- Pour un objet qui n'existe pas, **assemble-le avec ces pièces** (par exemple une cabane = `slab` + 4 `wall` + `roof` + `door`) ou, si rien ne convient, code-le avec les briques ci-dessous.

## Briques de base (même rendu pour tes propres objets)
`toon(couleur)`, `flat`, `mesh(geo,mat,parent,pos,{rot,scale,ink:false,cast:false})`, `group(parent,pos,rotY)`, `box(p,w,h,d,couleur,pos,{b})` (chanfreiné), `cyl(p,r1,r2,h,…)`, `ball`, `cone`, `tube(p,pts,r,couleur)`, `screw/screwRow`, `label(p,texte,w,h,pos)`, `canvasTex(w,h,(ctx,W,H)=>…)`, `glint`, `Batch` (des milliers de petites formes en un seul mesh), `rboxGeo`.

## Animation (fonctions du temps)
`k(t,a,b)` 0→1 adouci, `win(t,a,b)` 0→1→0, `pop(t,a)` apparition avec rebond, `back`, `track(keys,t)`, `lerp`, `clamp`, `ease`. Hasard seedé : `rng(seed)()`. **Interdits** : `Math.random`, `Date.now`, `performance.now`.
- Flux qui circule (eau, courant) : `const f = makeFlow(parent,[pts],{color}); … f.update(t,{speed,on})` (`on` de 0 à 1).

## Sous-titres
`const SUBS = L.parseSubs([[début, fin, 'Texte [y:jaune]|nouveau groupe [g:vert]'], …])` puis `L.drawSubs(st, SUBS, t, {y:0.88,size:0.062})` après `st.draw()`. Couleurs : `y g c o r i`. En vertical : `{y:0.78,size:0.052}`.

## Règles
- Un décor réel = le monde complet (`makeWorld`), jamais un morceau de terrain flottant ni un bâtiment coupé.
- `render_frames.py` appelle `api.gpu` : renvoie `st.gpu` (texte), pas un booléen.
- Les miniatures : `renderThumbnail(n)` règle caméra/objets sur la même scène puis appelle `st.draw()`.
