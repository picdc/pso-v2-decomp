# 23 — Propagation contrôlée des noms de fonctions (chantier US4 de la phase 5)

_Rédigé le 2026-10-16 (tâches T011 à T013)._

La phase 4 s'est arrêtée à 55,6 % de fonctions nommées. Il restait 8 558 fonctions anonymes
(`FUN_…`, source `DEFAULT`), dont 7 731 dans le texte du jeu. Ce chantier ajoute à
`tools/name_functions.py` une cinquième source de noms. Une fonction anonyme reçoit un nom
seulement si deux conditions sont remplies :
- elle a un **propriétaire** unique, déterminé par ses appelants ;
- elle a un **rôle** établi par son propre code.

Chaque règle a été évaluée sur un échantillon de 20 noms, relus un par un dans le C exporté
(`build/decomp/`). Une règle sous 18/20 est désactivée. Tous les chiffres viennent du script,
de `ApplyFunctionNames.java` et de `tools/coverage.py` (§ 6).

## En bref

| Mesure (copie `build/ghidra-p5-4`, critère de `tools/coverage.py`) | Avant | Après |
|---|---|---|
| Fonctions | 19 276 | 19 276 |
| Fonctions nommées | 10 718 (55,6 %) | **11 500 (59,7 %)** |
| Octets couverts par un nom | 52,2 % | **58,7 %** |
| Noms sémantiques | 8 245 | **9 027 (+782)** |
| Noms structurels | 2 473 | 2 473 |

- **782 noms propagés** dans `symbols/function-names.csv`, tous `probable`, avec la provenance
  `propagation:<règle>`. Les 830 entrées des phases 3 et 4 sont inchangées : avec
  `--no-propagation`, la sortie est identique octet pour octet au fichier commité.
- **8 règles retenues**, toutes à ≥ 18/20 (ou 100 % de leur effectif quand il est inférieur à
  20). **3 règles désactivées** : `render-draw` (13/20), `callee-wrap` (7/20) et `play-se` (5/20).
- **SC-004 (> 60 %) n'est pas atteint : 59,7 %.** Il manque 66 noms. Le seuil a été dépassé
  pendant la mise au point (60,0 %), mais seulement avec `callee-wrap`, qui a échoué à
  l'échantillon. Elle a donc été retirée (§ 4).
- Contrôles :
  - le script est déterministe (deux exécutions donnent le même fichier) ;
  - son résultat est un **point fixe** : relancé sur l'export d'après application, il redonne le
    même fichier ;
  - l'application est **idempotente** : une seconde passe donne 0 nom appliqué ;
  - durée : environ 17 s ;
  - `python3 -I tools/data_tables.py --check` passe, car l'API importée par US2 est inchangée.

## 1. Principe

### 1.1 Propriétaire

Les appelants sont calculés sur le graphe d'appels de `sh4feat`. Les nouveaux débuts de
fonctions sont pris en compte (`Code.calls`). Un appelant compte comme preuve seulement s'il
porte un **nom établi** : un nom Ghidra qui ne vient pas de ce script, ou une entrée non
propagée et au moins `probable` de la même exécution.

Ce nom établi donne le propriétaire, de l'une de ces façons :
- la classe de `method-names.csv` ;
- le plus long préfixe de classe connu (`TObjPlayer_ctor2` → `TObjPlayer`) ;
- pour une fonction hors classe au nom sémantique, la fonction elle-même (`qop_DD_load_midi`,
  `area_city_release`).

Trois exclusions s'appliquent :
- les classes anonymes (`vt8C26…`) ne donnent pas de propriétaire ;
- les noms structurels donnent leur classe (`X_vNN` → `X`) mais pas de phase ;
- les noms de signatures SDK (`r11.lib…`) ne servent pas.

Trois extensions s'appliquent :
- **héritage** : un appelant anonyme qui a déjà un propriétaire le transmet. Le calcul est un
  point fixe sur le graphe ;
- **base commune** : si les appelants appartiennent à plusieurs classes d'une même hiérarchie,
  le propriétaire est leur plus proche base commune nommée (`class-hierarchy.csv`). `TObject`
  est exclu, car c'est la racine de tout. Exemple : une fonction appelée par plusieurs ennemis
  `TObjEneDD_ST` est attribuée à `TObjEneDD_ST` ;
- **phase** : la méthode appelante donne une phase. `ctorN` donne `init`, `run_task` et
  `update` donnent `update`, `render` donne `draw`, `dtor` donne `release`. Un appelant anonyme
  transmet sa phase. Une fonction appelée par des constructeurs et par `run_task` a la phase
  `init+update`.

**`this`.** La fonction `this_flow` suit le registre d'entrée r4 dans chaque fonction, par un
balayage linéaire :
- copies de registres ;
- sauvegardes sur la pile (`mov.l r4,@r15` puis `mov.l @r15,r4`) ;
- `this + constante`, pour un membre ;
- delay slot exécuté avant l'appel.

Elle note, à chaque site d'appel, si r4 vaut `this`, un membre de `this`, ou autre chose. Elle
détecte aussi les écritures à travers `this`. Une fonction **reçoit `this` de X** quand tous
ses sites d'appel passent `this` ou un membre, et que chaque appelant est une méthode de X, ou
une fonction qui reçoit elle-même `this` de X.

### 1.2 Rôle

Le rôle vient du corps de la fonction, par ordre de priorité. Le premier rôle candidat dont la
règle est active l'emporte. Une règle désactivée ne masque donc pas les suivantes.
- **Appels nommés.** Les appels neutres sont ignorés : mathématiques, libc, runtime, pile de
  matrices, `get_player_by_id`, `debug_printf`. Les autres doivent tous appartenir à une
  famille cohérente : dessin Ninja, son, libération, création, envoi.
- **Phase confirmée par le code** (`ctor-init`, `update-state`). La fonction reçoit `this` et
  le modifie : écriture directe, ou passage de `this` à une fonction du même propriétaire qui
  le modifie.

**Pas d'enchaînement de suppositions.** Un nom propagé ne sert jamais de preuve pour un autre
nom, d'où le point fixe. Seule exception : les fonctions son nommées par `sdk-sound`. Leur nom
vient de leurs appels SDK, pas de leurs appelants, et ne sert qu'à la règle `play-se`, qui est
désactivée.

**Nom.** Le nom a la forme `<propriétaire>_<rôle>`. Une collision reçoit le suffixe `_<ADDR>`
(règle commune du script). Sans propriétaire unique, seules les règles qui n'en ont pas besoin
s'appliquent : `sdk-draw`, `debug-print` et `sdk-sound`. Le nom est alors `<rôle>_<ADDR>`
(`draw_model_8C01CC90`), ou `snd_<rôle>` pour le son.

**Zones exclues.** Les bibliothèques liées dans le texte du jeu gardent leurs noms exacts pour
plus tard. Ce sont les lignes `range:` de `symbols/source-layout.csv` : libc Hitachi, runtime
MSL et îlots SHC (PPP/TCP, Dricas…). Le code SDK (`8C34D000+`) est hors cible lui aussi.

## 2. Règles retenues

| Règle | Condition | Rôle → nom | Noms | Échantillon |
|---|---|---|---|---|
| `sdk-draw` | appelle une primitive de dessin Ninja (`nj*Draw*`, `njSetTexture`, quads, matériau) ; tous les autres appels nommés sont graphiques | `draw_model`, `draw_texture`, `draw_polygon`, `draw_sprite`, `draw_line`, sinon `draw` ; `draw_shadow…` sous `render_shadows` | 192 | **20/20** |
| `spawn` | corps concentré (≤ 320 octets, ≤ 3 appels anonymes) ; alloue et construit une seule classe Y, ou n'appelle que des fabriques de Y, ou que des `TParticleCtrl_create*` | `create_<Y>`, `spawn_particles` | 51 | **20/20** |
| `ctor-init` | phase `init`, reçoit `this`, modifie `this` | `init` | 135 | **20/20** |
| `update-state` | phase `update` (ou `init+update`), reçoit `this`, modifie `this` | `update` (366), `set_state` (15) | 381 | **20/20** |
| `sdk-sound` | n'appelle que la bibliothèque son du SDK (`sdShot*`, `sdMidi*`, `sdPstm*`, `sdBank*`…) ; ≤ 400 octets | `play_se`, `stop_se`, `stop_all_se`, `play_midi`, `stop_midi`, `load_sound_bank`, `set_sound_fx`, `close_sound_ports` | 10 | **10/10** |
| `debug-print` | appelle `njPrint*`/`dbPrint`, seulement du graphique, aucun appel anonyme | `debug_print` | 6 | **6/6** |
| `send` | corps concentré ; un seul appel nommé `TProtocol_send_<x>` | `send_<x>` | 4 | **4/4** |
| `release` | aucun appel anonyme ; n'appelle que des libérations (`free9`, `delete[]`, `njReleaseTexture`, dtor…), ou phase `release` avec au moins une libération | `release` | 3 | **3/3** |
| **total** | | | **782** | |

Pour les règles de moins de 20 noms, tout l'effectif a été relu.

Le sens des noms de phase est précis. Il ne faut pas lui en faire dire plus :
- `X_init` : « appelée seulement pendant la construction d'un X, avec ce X, et écrit dans ce X
  (ou dans un membre) » ;
- `X_update` : « appelée seulement pendant la mise à jour par trame de X (`run_task`), avec ce X,
  et modifie son état ».

Ces noms disent **quand** la fonction agit et **sur quoi**. Ils ne disent pas son algorithme.
Plusieurs `X_update_<ADDR>` sont des étapes de machines à états. Ces noms restent des noms de
rôle, pas de position dans une vtable. La provenance permet de les filtrer, et la règle peut
être coupée dans `PROP_RULES` si l'intégration la juge trop générique.

## 3. Échantillons relus (`--sample 20 --seed 2026 --rule <r>`)

Les verdicts suivent la lecture du C exporté (`build/decomp/`, avant application).

### `sdk-draw` — 20/20

| Adresse | Nom | Verdict |
|---|---|---|
| 8C01CC90 | `draw_model_8C01CC90` | ✔ `njCnkSimpleDrawMotion` encadré de `njCnkSetMotionCallback` |
| 8C0749D4 | `draw_model_8C0749D4` | ✔ installe `njCnkSimpleDrawModel` comme fonction de dessin d'un parcours de nœuds |
| 8C07AB4C | `TObjEneDarkGunner_draw_model` | ✔ texture selon un drapeau, `njTranslateEx`, `njCnkSimpleDrawObject` |
| 8C0C3CA8 | `draw_model_8C0C3CA8` | ✔ `FUN_8c0c473c(njCnkSimpleDrawModel)` |
| 8C0C5690 | `draw_8C0C5690` | ✔ remet les modes de mélange (`njColorBlendingMode`) : état de dessin |
| 8C0DF3D8 | `TWindowFukidasi_draw_texture_8C0DF3D8` | ✔ trois `njDrawQuadTextureEx` (bulle) |
| 8C118780 | `TFogEditor_draw_polygon_8C118780` | ✔ `njDrawPolygon` (affichage de l'éditeur) |
| 8C131310 | `TODoorAncient08_draw_model` | ✔ sous `render`, pile de matrices et dessin des battants |
| 8C1967DC | `TObjCMSprCharSelBG_draw_polygon_8C1967DC` | ✔ `njDrawPolygon2D` (fond de sélection de personnage) |
| 8C19A130 | `draw_texture_8C19A130` | ✔ suite de quads texturés |
| 8C19AAD4 | `draw_texture_8C19AAD4` | ✔ quads de caractères |
| 8C1B195C | `TBoss4Type2_draw_model` | ✔ texture puis dessin du modèle animé |
| 8C1B84D8 | `TBoss4Type3_draw` | ✔ texture, dessin des parties par des fonctions auxiliaires |
| 8C1C3A3C | `draw_8C1C3A3C` | ✔ matériau constant puis dessin |
| 8C1D8200 | `TWindowSubAreaMapDisp_draw_texture` | ✔ quads texturés (carte de zone) |
| 8C1DEBB0 | `TWindowKeyBoardSoft_draw_texture_8C1DEBB0` | ✔ dessin du clavier logiciel |
| 8C1E1AA4 | `TWindowKeyBoardBase_draw_polygon` | ✔ `njDrawPolygon2D` |
| 8C20B718 | `TWindowDD_WS_String_draw_texture` | ✔ `njDrawTextureMemList` |
| 8C21FDB0 | `TWindowSubSymbolChatHelp_draw_texture` | ✔ quads (aide du chat symbole) |
| 8C256654 | `TObjDoaEx01_draw` | ✔ texture, matrice, dessin des parties |

### `spawn` — 20/20

| Adresse | Nom | Verdict |
|---|---|---|
| 8C01AA50 | `TLobby_create_TWindowMessage` | ✔ crée la fenêtre de message et y place le texte |
| 8C0D8148 | `TObjEneMe3ShinowaReal_create_TObjEneMe3ShinowaMirage` | ✔ |
| 8C0D8268 | `…_create_TObjEneMe3ShinowaMirage_8C0D8268` | ✔ |
| 8C0DDA70 | `TWindowCtrl_create_TWindowShortListCtrl` | ✔ contrôles, puis alloue et construit la liste |
| 8C108938 | `TObjEnemy_spawn_particles` | ✔ effet sonore et deux `TParticleCtrl_create*` |
| 8C10A168 | `TObjEneGyaranzo_create_TObjChip` | ✔ |
| 8C112B74 | `TShopEquipmentGearSequence_create_TShopArmorListWindow` | ✔ alloue, construit, installe le rappel |
| 8C113074 | `TShopItemTecSequence_create_TShopItemListWindow` | ✔ idem |
| 8C151F24 | `TBoss3VoloptMonitor_spawn_particles` | ✔ |
| 8C165228 | `TPhotonEstlla_create_TPhotonLine` | ✔ |
| 8C1ABE94 | `TItemWpnFrameVisit_create_TItemShootParticle` | ✔ |
| 8C1B87C0 | `TBoss4Type3_spawn_particles` | ✔ |
| 8C1D48E4 | `TWindowSubComCard_create_TKeyBoardControl` | ✔ renvoie l'objet créé |
| 8C208B00 | `THunterGuildSeqOnline_Server_create_TMemberCheck` | ✔ |
| 8C226C94 | `TWindowCtrl_create_TWindowMessage` | ✔ |
| 8C245564 | `TItemWpnBerlaCanon_create_TItemShootModel` | ✔ |
| 8C24B0DC | `TItemWpnRocketPunch_spawn_particles_8C24B0DC` | ✔ |
| 8C25D13C | `TItemWpnOnRocketPunch_spawn_particles_8C25D13C` | ✔ |
| 8C26A2D0 | `TObjChallengeRetry_create_TWindowMessage` | ✔ |
| 8C26B74C | `TObjDeadListWin_create_TWindowMessage` | ✔ |

### `ctor-init` — 20/20

Toutes ces fonctions initialisent `this` ou un membre de `this` pendant la construction :
- 8C01E5C0, 8C03B7E0, 8C0DB294 et 8C244AF4 (`TObjPlayer_init*`, `TLockOnCursor_init_…`) mettent
  à zéro ou à `{1.0, 0}` un petit membre, un vecteur par exemple ;
- 8C01FB7C copie une table dans `this` puis appelle deux initialisations ;
- 8C0265F4 choisit un mode selon une configuration ;
- 8C03B2F0 borne un flottant de `this` ;
- 8C042C3C et 8C042E38 (`TBoss1Dragon_init`, `TObjBoss2Tunnel_init`) sont des constructeurs de
  membres qui mettent 9 mots à zéro ;
- 8C09152C fixe des bits d'état ;
- 8C0B1448 et 8C0B40FC (`TTecFoie_init`, `TTecJelin_init`) copient une matrice de départ ;
- 8C0C813C efface un drapeau ;
- 8C0DFD5C choisit la couleur de la bulle selon le joueur ;
- 8C156210 et 8C179518 (`TPhotonLeilla_init`, `TPhotonMylla_init`) mettent 4 champs à zéro ;
- 8C1A1C04 et 8C1BDD8C dérivent un champ d'un autre ;
- 8C252B78 remplit 19 octets avec `0xFF` ;
- 8C25EA04 remet 5 paires à zéro.

**Nuance.** Les initialiseurs de membres (8C01E5C0, 8C042C3C…) sont en réalité les
constructeurs d'un petit type embarqué, utilisés uniquement par X. « Initialise une partie
de X » est exact, mais le vrai nom serait celui du type membre.

Une première version de la règle (67 noms, écriture directe seulement) avait aussi donné 20/20
sur un autre tirage. C'est le cas de `TPhotonGolla_init` (8C14EACC), qui choisit la cible
initiale de la technique.

### `update-state` — 20/20

Chaque fonction est appelée seulement sous `run_task` de X, avec ce X, et modifie son état :
- 8C022D94 met à jour le drapeau `0x100000` et renvoie le résultat ;
- 8C07BC74 lie le centre au `TObjEneDarkGunner` correspondant ;
- 8C088334 applique la physique de `TObjChip` ;
- 8C0DD7F4 oublie les références détruites ;
- **8C0F8E48 `TObjEneSlimeOne_set_state`** écrit l'état puis appelle le pointeur de méthode
  associé : c'est littéralement un *set state* ;
- 8C131FC0 gère la trajectoire ;
- 8C191990 et 8C1D49B4 mémorisent une valeur seulement si elle change ;
- 8C199AE0, 8C21EDF4, 8C2248CC et 8C1BE064 jouent un effet sonore et mettent à jour un drapeau
  ou une valeur de menu ;
- 8C1B89CC et 8C1E86E4 gèrent un compteur ou une détection de joueurs ;
- 8C1E0F68 mémorise la touche reconnue ;
- 8C21C3D4 pose un bit ;
- 8C225FC0 fait défiler le journal ;
- 8C22ABF0 crée une particule à un instant donné et la mémorise ;
- 8C22E104 enchaîne une séquence ;
- 8C26A770 arme une fenêtre et un minuteur.

### `sdk-sound` — 10/10 (effectif complet)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C05FB84 | `snd_close_sound_ports` | ✔ ferme le port MIDI et les 54 ports `sdShot` |
| 8C05FBD8 | `snd_load_sound_bank` | ✔ initialise le son et charge la banque (`sdMultiUnitDownloadFromFile`) |
| 8C05FF54 | `snd_play_se` | ✔ cherche une voie libre, règle les paramètres, puis `sdShotPlay(bank, id)`. 554 appelants, avec des identifiants `0x5xxxx` (menus) et `0x3xxxx` (ennemis) |
| 8C0600D8 | `snd_play_se_8C0600D8` | ✔ même chose avec réutilisation d'une voie : variante en boucle ou positionnée, 89 appelants |
| 8C060504 | `snd_stop_all_se` | ✔ `sdShotStopAll`, `sdShotResetAllPrm`, remise à zéro de la table des voies |
| 8C060620 | `snd_stop_se` | ✔ `sdShotStop` d'une voie |
| 8C0606B0 | `snd_set_sound_fx` | ✔ `sdSndSetFxPrg(0)`, `sdSndSetFxOutPrm` |
| 8C0606DC | `qop_DD_load_midi_load_sound_bank` | ✔ `sdBankDownload` d'une banque MIDI |
| 8C060794 | `qop_DD_load_midi_play_midi` | ✔ `sdMidiPlay` avec transposition bornée |
| 8C060810 | `area_city_release_stop_midi` | ✔ `sdMidiStop` |

Le serveur de sons par trame 8C05FD40 (426 octets) appelle aussi `sdShotStop`. La première
version de la règle l'appelait donc `snd_stop_se` (✗). D'où la borne de 400 octets.

### `debug-print` (6/6), `send` (4/4), `release` (3/3)

- **`debug-print`** :
  - 8C08DE0C `TObjRoomId_debug_print` affiche l'identifiant de salle ;
  - 8C0A4148 `TCameraEditor_debug_print` affiche 38 lignes de l'éditeur ;
  - 8C0A8988 `debug_print_8C0A8988` affiche `POS X/Y/Z/SCL` ;
  - 8C134A2C `TLightEditor_debug_print` affiche la page de l'éditeur de lumière ;
  - 8C1A822C `TQuestScriptChecker_debug_print` et 8C240114 `TPlyPKEditor_debug_print` affichent
    des en-têtes et des listes.
- **`send`** :
  - 8C017510 `TLobby_send_text_list` prépare puis appelle `TProtocol_send_text_list` ;
  - 8C018FF4 `TLobby_send_chara_data_v2` remplit la structure personnage puis l'envoie ;
  - 8C019164 `TLobby_send_save_count_check` et 8C01B94C `TLobby_send_pso_dir_list` suivent le
    même schéma.
- **`release`** :
  - 8C035130 `TObjPlayer_release` libère deux jeux de textures et remet les pointeurs à zéro ;
  - 8C199BDC et 8C23A328 (`area_visual_lobby_release_release…`) font un `njReleaseTexture` du
    lobby. Le nom est redondant (propriétaire `area_visual_lobby_release`, rôle `release`), mais
    il est exact.

## 4. Règles désactivées et versions corrigées (impasses)

### `render-draw` — 13/20, désactivée

Condition : appelée seulement sous `render` de X, avec au moins un appel Ninja (`njRotate`,
`njCalcPoint`…). Échantillon relu, tiré alors que l'effectif était de 29 :

| Adresse | Nom | Verdict |
|---|---|---|
| 8C011F00 | `TMainTask_draw_shadow` | ✗ affiche les statistiques du tas (`njPrint`) pendant `render_shadows` |
| 8C031C98 | `TScene_draw` | ✗ calcul vectoriel lié à la caméra, sans dessin |
| 8C032614 | `TScene_draw_8C032614` | ✗ test de distance (visibilité), renvoie un booléen |
| 8C032648 | `TScene_draw_8C032648` | ✗ idem |
| 8C05E6C8 | `TObjEneRe2Flower_draw` | ✔ rappel de nœud pendant le dessin du modèle |
| 8C072B0C | `TBoss1Dragon_draw` | ✗ test de visibilité |
| 8C072B8C | `TBoss1Dragon_draw_8C072B8C` | ✔ rappel de nœud |
| 8C082BC8 | `TObjDoor_draw` | ✗ test « à l'écran » (`njProjectScreen`) |
| 8C0BD42C, 8C0CB2E8, 8C0F71F0, 8C1C4540 | `…_draw` | ✔ rappels de nœuds (rotation ou échelle d'un nœud donné) |
| 8C0FC1B8, 8C101284, 8C15EA6C | `…_draw` | ✔ matrice puis dessin des sous-parties |
| 8C1B1824, 8C1B41E8, 8C1B8354 | `TBoss4Type*_draw` | ✔ matrice puis dessin |
| 8C21B304 | `TObjDFEnding_draw_8C21B304` | ✔ relève des matrices pendant le dessin |
| 8C262460 | `TObjHexLine_draw` | ✗ calcul trigonométrique, renvoie 1 |

**Cause.** Dans `render`, les jeux appellent aussi des tests de visibilité et de l'affichage de
debug. La phase seule ne fait pas un rôle. Seule `sdk-draw`, qui exige une primitive de dessin,
est fiable.

### `callee-wrap` — 7/20, désactivée

Condition : ≤ 128 octets, un seul appel nommé non neutre S, aucun appel anonyme. Nom :
`S_wrap`.
- **✔** : 8C014A00, 8C014EDC (lumières Ninja), 8C04BE08 (`njLoadTexture` plus drapeau),
  8C10BE90 et 8C193CA0 (allocation paresseuse `new[]`), 8C1307C4 (`cosf` avec `errno`),
  8C17F4E0 (prépare l'en-tête VMU « PSOV2 GUILD CARD » puis `buMakeBackupFileImage`).
- **✗** :
  - 8C041C08 alloue un nœud et le chaîne ;
  - 8C0A303C transforme un point ;
  - 8C1035EC est un « get or create » de table ;
  - 8C1057E8, 8C105820, 8C10585C et 8C105898 postent une requête à un gestionnaire de vsync
    puis attendent : `njWaitVSync` n'est qu'un détail ;
  - 8C185D24 et 8C185D5C parcourent des enfants ;
  - 8C18BC50 cherche un nom dans une liste ;
  - 8C219D7C et 8C250C8C tirent des nombres aléatoires ;
  - 8C22372C construit le masque des VMU prêtes.

**Cause.** Sans contrainte de taille stricte, l'unique appel nommé est un outil, pas le rôle.
La version limitée à 64 octets avait le même défaut (les quatre « vsync »).

Avec cette règle, la couverture atteignait **60,0 %** (11 568 noms). Elle a été retirée
malgré tout.

### `play-se` — 5/20, désactivée

Condition : petite fonction de X dont les seuls appels nommés sont les fonctions
`snd_play_se*` (deuxième niveau du son).
- **✔** : 8C04FDA0, 8C0605E8, 8C131AA0, 8C15CDE4 et 8C15CE9C jouent un son selon la zone.
- **✗** :
  - les gestionnaires de menus 8C199B24, 8C21EDB4, 8C220A64, 8C220AA4, 8C2248CC, 8C2257CC,
    8C22C114, 8C23B95C et 8C1E0098 jouent le son de validation `0x50001` ou d'annulation
    `0x50016` **et** posent le drapeau correspondant : leur rôle est « valider / annuler » ;
  - les étapes d'états de boss 8C151174, 8C151C34, 8C1ADEB4 et 8C1B89CC ;
  - les déplacements de curseur 8C157844 et 8C1BE18C.

**Piste.** Les identifiants de sons des menus (`0x50000` curseur, `0x50001` validation,
`0x50016` annulation) permettraient une règle « confirm/cancel ». Il faudrait d'abord prouver
la table des sons.

### Corrections apportées en cours d'échantillonnage

- **`spawn` (1re version, 123 noms).** Elle nommait `spawn_particles` des étapes d'IA de
  1 à 1,7 Ko qui créaient aussi une particule (8C04E804, 8C0C1098, 8C1095F4, 8C14820C…). Ajout
  de la condition de **corps concentré** (≤ 320 octets, ≤ 3 sites d'appel anonymes) : 51 noms,
  20/20.
- **`debug-print` (1re version, 39 puis 26 noms).** Les pages des éditeurs (8C1340D4,
  8C1A7D04…) lisent la manette, et le champ hexadécimal 8C03D0AC modifie la valeur avec la
  croix. Ce sont des gestionnaires de saisie, pas des affichages : 16/20. D'où la condition
  « aucun appel anonyme » : 6 noms, 6/6.
- **`release` (1re version).** 8C1D4A9C convertit des données puis libère son tampon. D'où la
  condition « aucun appel anonyme ».
- **Propriétaires `vt8C26…`.** Ils donnaient des noms `vt8C2810E4_release`, que
  `coverage.py` classe comme structurels. Ils sont exclus.
- **Bibliothèques du texte du jeu.** Les `_in_log10s_wrap`, `PP_put16_wrap`… tombaient dans
  la libc Hitachi et les îlots SHC. Ces zones sont exclues (lignes `range:` de
  `source-layout.csv`).
- **Libellé du dessin.** `njSetTexture` faisait classer en `draw_texture` des fonctions qui
  dessinent des modèles. Seuls les quads et listes de textures donnent `draw_texture`.
  Sinon le libellé est `draw`.

## 5. Impasses et limites

- **La phase seule n'est pas un rôle.** Avant de retenir l'exigence « reçoit `this` et le
  modifie », on a regardé les fonctions de la phase `init` sans écriture (86) : un talon
  `return 0` (8C26ADB0), une recherche (8C03153C), un prédicat de distance (8C25BF08). Même
  constat pour la phase `release` : 8C2278E4 applique le mode son de la configuration dans un
  destructeur de fenêtre, et 8C020440 est vide. Ces fonctions ne sont pas nommées.
- **Volume disponible.**
  - 2 618 fonctions anonymes du jeu ont un propriétaire. 782 reçoivent un rôle.
  - Sur les autres, 1 270 n'appellent que des fonctions anonymes, environ 820 sont des feuilles
    et environ 500 n'appellent que des fonctions neutres. Aucun indice de rôle.
  - Environ 5 100 fonctions n'ont pas de propriétaire. La plupart sont dans des sous-arbres dont
    la racine n'a pas d'appelant direct : environ 990 racines, atteintes par des tables ou des
    pointeurs. Le rattachement par tables de pointeurs n'en récupère que 72 (estimation, non
    intégrée).
- **Les gros gains passent par des pivots anonymes.** Les fonctions les plus appelées
  (`8C01C5F0`, 277 appelants ; `8C0DCB58`, 224…) sont anonymes. `snd_play_se` (554 appelants)
  a pu être nommé par ses appels SDK. Nommer les autres pivots demande de la rétro-ingénierie
  manuelle, hors propagation. C'est la piste la plus rentable pour dépasser 60 %.
- **Noms de champs.** Les champs nommés du chantier US1 (`field-names.csv`) n'étaient pas
  disponibles au démarrage. Une règle « écrit le champ nommé F » donnerait des rôles bien plus
  précis que `X_update`. À reprendre après l'intégration.
- **Les noms `X_update_<ADDR>` sont génériques** : 366 noms. Ils situent la fonction (classe,
  phase, effet sur l'objet), ce qui sert notamment au rangement par classe de
  `gen_sources.py`. Ils ne remplacent pas une analyse. Si l'intégration les juge trop pauvres,
  couper `update-state` dans `PROP_RULES` retire 381 noms (≈ 57,7 %).

## 6. Reproduction

```sh
python3 tools/name_functions.py --stats            # écrit symbols/function-names.csv (~17 s)
python3 tools/name_functions.py --no-propagation --out /tmp/x.csv && cmp /tmp/x.csv <ancien fichier>
python3 tools/name_functions.py --sample 20 --seed 2026 --rule sdk-draw          # une règle
python3 tools/name_functions.py --sample 20 --seed 2026 --rule callee-wrap --all-rules  # règle désactivée

# Application et mesure sur la copie (jamais build/ghidra)
S=$(mktemp -d)
/opt/ghidra/support/analyzeHeadless build/ghidra-p5-4 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportFunctions.java $S/before.csv \
  -postScript ApplyFunctionNames.java "$PWD/symbols/function-names.csv" \
  -postScript ExportFunctions.java $S/after.csv \
  -postScript ApplyFunctionNames.java "$PWD/symbols/function-names.csv"
# couverture : tools/coverage.py + symbols/{class-hierarchy,signatures,vtables}.csv copiés dans
# un répertoire temporaire, avec $S/after.csv placé en symbols/functions.csv ; --no-append
python3 tools/name_functions.py --functions $S/after.csv --out $S/fn2.csv --quiet
cmp symbols/function-names.csv $S/fn2.csv                                         # point fixe
python3 -I tools/data_tables.py --check                                           # API US2
```

Journal de la mesure sur `build/ghidra-p5-4` :

```
ApplyFunctionNames: 782 appliqués, 48 ignorés (48 confiance speculative (commentaire seul));
  765 déjà nommés, 0 fonctions créées, 0 noms ANALYSIS remplacés, 782 commentaires ajoutés
(seconde passe) ApplyFunctionNames: 0 appliqués, 48 ignorés (...); 1547 déjà nommés,
  0 fonctions créées, 0 noms ANALYSIS remplacés, 0 commentaires ajoutés
before: functions 19276  named 10718  named_pct 55.6  named_bytes_pct 52.2  semantic 8245
after:  functions 19276  named 11500  named_pct 59.7  named_bytes_pct 58.7  semantic 9027
```

**Intégration.** Rien à changer dans `tools/rebuild.sh` : `name_functions.py` et
`ApplyFunctionNames.java` y sont déjà. La première reconstruction déplacera environ 780
fonctions dans les fichiers de classe de `gen_sources.py`, qui les range par préfixe de classe.
