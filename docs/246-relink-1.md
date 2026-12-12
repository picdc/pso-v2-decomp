# 246 — Relink A complet (phase 141)

_2026-12-12. Spec : `specs/140-relink-1/`. Étude préalable : `../pso-v2-ep2/docs/04-edition-des-liens.md`
(stratégie A, étape 2 du plan). Brouillon : `pso/scratch/p141/relink/`._

## En bref

- `tools/relink.sh` refait `DP_ADDRESS.JPN` décodé par une **édition des liens GNU** : objets des preuves
  plus morceaux de l'image. Sortie **identique** : sha1 `cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19`.
- **77,17 %** du fichier vient d'objets compilés ou de membres de bibliothèque (3 265 113 octets).
  22,83 % reste en blobs de l'image (966 151 octets), surtout des données sans source.
- Toutes les catégories de preuves sont des objets : mwshc, îlots SHC, `sdk_src`, Katana, NETSDK104, MSL.
- Les 35 noms globaux en conflit et l'addend RELA des `R_SH_DIR32` sont réglés dans l'outil. Aucune
  preuve n'est modifiée.
- Vérifié depuis un clone neuf du worktree : même sha1, même inventaire, 8,5 s avec un cache vide.

## Commande

```
tools/relink.sh            # ou : python3 tools/relink.py [--jobs N] [--image FICHIER] [--no-link]
```

- Prérequis : `tools/external/` (compilateurs et bibliothèques, comme `tools/run_proofs.sh`),
  `build/cw_plugin_host` (pour `r3ide`), `build/disc/dp_address.dec` (`tools/decode_disc_image.py`),
  `sh-elf-as`, `sh-elf-ld`, `sh-elf-objcopy`.
- Sorties dans `build/relink/` (ignoré par git) :
  - `dp_address.relink.bin` et `dp_address.relink.sha1` ;
  - `inventory.txt` (octets par catégorie) et `pieces.csv` (une ligne par morceau d'objet placé) ;
  - `s/*.s` (un fichier d'assembleur par preuve, plus `blobs.s`), `o/*.o`, `link.ld`, `.elf` ;
  - `cache/` : résultats de compilation, clé = source, en-têtes partagés, compilateur, outils.
- Code de sortie 1 si le sha1 diffère (premières adresses différentes affichées), 2 si une preuve ne
  compile pas.

## Pourquoi `dp_address.dec` et pas `baserom.bin`

- `baserom.bin` vient d'un vidage RAM. Il diffère du fichier du disque sur **3 640 octets** dans
  8C010000..8C419060 (données réécrites à l'exécution, par exemple 8C290178).
- Les blobs et les mots relogés sont donc lus dans `dp_address.dec`. C'est aussi la cible du sha1.
- Le code des preuves est identique dans les deux (contrôlé : 0 morceau écarté).

## Méthode

1. **Preuves.** Toutes celles de `tools/run_proofs.sh`, sauf les contre-épreuves : 1 393 fichiers,
   20 085 étiquettes `@addr`. Même chemin que `tools/mw_compare.py` (`compile_source`,
   `library_members`) : même compilateur par fichier (mwshc, r3, r3ide, SHC 5.x), mêmes membres.
2. **Morceaux de fonction.** Chaque `@addr` donne ses octets à son adresse. On compare à l'image hors
   des mots relogés. 0 morceau différent. 111 doublons (deux preuves pour la même adresse) : un seul
   est gardé, aucun octet perdu. Priorité : mwshc, SHC, `sdk_src`, Katana, NETSDK, MSL ; `units/`
   avant les autres.
3. **Sections entières des objets ELF.** Pour un objet mwshc ou un membre Katana/MSL, l'adresse d'une
   section étiquetée est connue. L'adresse d'une autre section du même objet se déduit d'une relocation
   du code placé (mot de l'image moins addend). On itère. Une section déduite n'est gardée que si
   tous ses octets valent ceux de l'image : 1 109 gardées, 23 écartées. Les octets de ces sections
   qu'aucun morceau de fonction ne donne deviennent des morceaux : chaînes et `.data` mwshc, `DSG` et
   `CSG` des bibliothèques Katana, code statique, pools, bourrage. 5 restes écartés (3 650 octets).
4. **Relocations.** Chaque `R_SH_DIR32` devient `.reloc ., R_SH_DIR32, SYMBOLE`, suivi du mot.
   - Symbole local d'une section du même objet : l'étiquette globale du morceau qui le contient
     (`P_ADRESSE`). Lien réel entre objets.
   - Symbole global défini par un morceau placé : son étiquette, exportée par ce morceau. Lien réel.
   - Sinon (données, near, symbole hors objet) : adresse lue dans l'image, définie dans `link.ld`.
5. **Blobs.** Chaque trou devient `.incbin "build/disc/dp_address.dec", début, longueur`, lu à la
   construction. Rien de binaire n'est versionné.
6. **Lien.** Une section de sortie par morceau et par blob, à son adresse (`link.ld`), puis
   `sh-elf-objcopy -O binary`. Comparaison octet par octet avec `dp_address.dec`.

## Inventaire (mesuré, `build/relink/inventory.txt`)

Fichier : 8C010000..8C419060, 4 231 264 octets.

| Origine | Octets | Part | Détail |
|---|---:|---:|---|
| **Objets** | **3 265 113** | **77,17 %** | 21 087 morceaux |
| … mwshc, r3, r3ide (jeu) | 2 335 848 | 55,20 % | fonctions 2 295 738 (13 878) + sections 40 110 (918) |
| … Katana SDK (membres ELF) | 770 791 | 18,22 % | fonctions 732 840 (4 747) + sections 37 951 (190) |
| … îlots SHC (listing) | 127 346 | 3,01 % | 1 105 fonctions |
| … `sdk_src` (SHC) | 14 302 | 0,34 % | 169 fonctions |
| … NETSDK104 (SYSROF) | 9 578 | 0,23 % | 31 fonctions |
| … runtime MSL | 7 248 | 0,17 % | fonctions 7 098 (44) + sections 150 (5) |
| **Blobs de l'image** | **966 151** | **22,83 %** | 805 blobs |
| … `game_data` (chaînes, tables, `.data`) | 735 571 | | aucune source |
| … `game_vtables` | 135 732 | | aucune source (structure dans `vtables.csv`) |
| … fonctions `near` du jeu et des îlots SHC | 31 352 | | 71 near + 4 petites fonctions MSL |
| … `sdk_text` hors fonction | 30 098 | | données du kit, tables de bornes, Sofdec |
| … `payload_mainana` | 15 012 | | charge utile SHC liée ailleurs (docs/88) |
| … fonctions `near` de `sdk_text` | 10 138 | | 31 near |
| … `game_text` hors fonction | 7 784 | | bourrage, pools, données entre fonctions |
| … `sdk_text_var*` | 258 | | mots qui changent à l'exécution |
| … assembleur écrit à la main | 204 | | 2 fonctions (`symbols/handwritten-asm.csv`) |
| … `sinit_text` hors fonction | 2 | | bourrage |

Relocations `R_SH_DIR32` écrites : 89 474.

| Résolution | Nombre | Sens |
|---|---:|---|
| `linked` | 45 316 | symbole global défini par un morceau placé : vrai lien |
| `local` | 3 466 | section du même objet (`@rel`, table de saut, chaîne, données) : vrai lien |
| `script` | 38 968 | adresse lue dans l'image (données, near, symbole sans objet) |
| `alias` | 1 724 | nom en conflit, ou symbole local d'une section restée en blob |

Symboles : 19 643 définis par un morceau, 10 538 par le script, 683 alias.

L'étude prévoyait 76,0 % (étendues de fonctions comptées avec leur pool et leur bourrage). On obtient
77,17 % : les sections de données des objets ELF compensent les pools et bourrages restés en blobs.

## Pièges réglés dans l'outil

- **Addend des `R_SH_DIR32`.** mwshc met l'addend dans l'entrée RELA et laisse le mot à zéro. GNU ld
  (`elf32-sh`) traite `R_SH_DIR32` « en place » et ignore l'addend RELA. L'outil écrit l'addend dans le
  mot (pour les bibliothèques GNU, addend RELA + mot en place). Chaque mot est contrôlé avant le lien.
- **Noms en conflit.** 59 noms désignent plusieurs adresses selon la preuve, dont **35 noms globaux**
  (l'étude en comptait 27 sur les seules preuves mwshc ; les îlots SHC et les bibliothèques en
  ajoutent). Exemples : `_malloc9` (8C011ECC, 8C379C56, 8C379C60), `_serial_number` (8C4F3C20,
  8C52A7A0), `___ct__9ColorFadeFv` (deux classes locales homonymes), `_strcpy` (8C12B49C, 8C18EC88),
  `__divls`. Règle : le nom garde l'adresse majoritaire ; les autres références reçoivent un nom propre
  au morceau (`NOM__pADRESSE`), défini dans `link.ld`. Les 24 autres sont des noms locaux par nature
  (symboles de section vides, littéraux `@123`, statiques `init$196`). La liste est dans l'inventaire.
- **Deux sections sous un même nom.** Un membre GNU peut citer `.data` et `.bss` par des symboles de
  section sans nom. Un alias est donc propre au morceau **et** à l'adresse.
- **Étiquettes entre fichiers.** Une section d'un objet peut être placée par une autre preuve (doublon
  de membre). Les étiquettes `P_ADRESSE` sont globales.
- **Mot relogé coupé.** Un mot relogé à cheval entre un morceau de fonction et un reste de section
  reste dans l'image.

## `mwldshx` (essai)

- `mwldshx.exe` (Metrowerks, 2.4, 3 mars 2000) est dans `tools/external/codewarrior-dc`. Il se lance
  sous `wibo`. Il lit un fichier `.lcf` (les modèles du kit sont dans `dc-gcc-cw/x/CodeWarrior/*/Stationery`).
- Essai : objet de `tests/mwshc/units/TItemDownLoad.cpp` (11 fonctions, 6 relocations de table de saut
  avec addend), `.text` en 8C221518, externes définis dans le `.lcf` par leur adresse.
  Résultat : 796 octets, identiques à l'image sauf **2 mots**, qui visent les données de l'objet,
  placées exprès ailleurs (8C600000) dans l'essai. Les addends des tables de saut sont donc bien appliqués.
- Non retenu pour A : il faudrait un segment `MEMORY` par morceau (21 087) et il ne lit ni les listings
  SHC ni SYSROF. Il reste un bon candidat pour lier une **extension** (étape B), sans conversion.
- Brouillon : `pso/scratch/p141/relink/mwld/`.

## Contre-épreuve et `--keep-differ` (agent principal)

Par défaut, une fonction recompilée qui diffère de l'image est **écartée** : l'image la remplace. Le
sha1 reste donc identique même si une preuve est fausse. Dans un lien normal, 0 pièce est écartée
(`inventory.txt`, ligne « pièces écartées »). Le sha1 identique est donc légitime.

`tools/relink.sh --keep-differ` garde ces pièces. C'est le mode qui sert à patcher :

- Une constante change dans `enemy_award_experience` (taille du texte `20, 20` → `40, 40`,
  `tests/mwshc/units/TObjAction_8C012008.cpp`) : **1 octet** diffère, en 8C01296C. La sortie
  vient donc bien de l'objet compilé.
- Si la fonction s'agrandit (`add_exp(exp + 1)`), elle déborde sur 8C0129E8. L'outil refuse avec un
  message clair : il faut alors `pso-v2-ep2/tools/dc/make_patch.py --at` (zone libre et détour) ou l'extension L3.
- La preuve est remise à l'identique ensuite ; le sha1 redevient `cf11fa9e…`.

## Limites

- **Données du jeu** (735 571 + 135 732 octets) : aucune source. Elles restent en blobs. Les générer
  (vtables depuis `vtables.csv`, chaînes, tables) relève de l'étape C2 de l'étude.
- **Sections des îlots SHC** : le listing ne rend que les fonctions des sections de programme. Les
  constantes SHC (`C`) des preuves font au plus 10 738 octets (somme des listings, doublons compris) ;
  il faudrait étendre `parse_shc_listing` pour les placer. Gain ≤ 0,25 % : laissé en blob.
- **NETSDK104** : même limite pour les sections de données des modules SYSROF.
- **`near` et assembleur** : équivalence non prouvée, octets de l'image (41 694 octets).
- Les symboles du script sont lus dans l'image : pour A c'est exact par construction. Pour une
  édition qui **déplace** du code, il faudra la table des pointeurs (étude, §2.4 et étape 5).
- `pieces.csv` et l'inventaire ne sont pas versionnés (ils se refont en quelques secondes).

## Suite

- **L2, chargeur et disque** (étude, étape 3) : lire le décodage de `1ST_READ.BIN`, allonger
  `DP_ADDRESS.JPN` ou remplacer l'étendue d'un fichier ; `pso-v2-ep2/tools/dc/cdi_patch.py --exe` sur
  `dp_address.relink.bin` doit rendre un CDI identique.
- **L3, extension** (étape 4) : réserve prise au tas par `system_init` recompilée, extension liée à
  adresse fixe avec les symboles de `build/relink/link.ld` et des morceaux exportés ; `mwldshx` ou
  `sh-elf-ld`.
- Pour gagner encore des octets d'objets : sections SHC (`C`, `D`) et SYSROF ; vtables générées.

## Fichiers

- `tools/relink.py`, `tools/relink.sh` (nouveaux).
- Brouillon : `pso/scratch/p141/relink/` (`libdata_exp.py` : mesure des sections de bibliothèque ;
  `shc_listings.py` et `lis/` : tailles des sections SHC ; `mwld/` : essai `mwldshx` ; `clone/` :
  vérification depuis un clone neuf).
