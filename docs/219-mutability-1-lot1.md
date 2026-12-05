# 219 : données de RAM marquées constantes, lot 1 (phase 115)

_Sous-agent outilleur de `specs/114-mutability-1/` (US1 à US3). Worktree `phase115-1`. 2026-12-05._

## Bilan

- **US1** : post-script `tools/ghidra/ApplyMutability.java`, appelé dans `tools/rebuild.sh` juste après
  `DreamcastRE.java`. Il remet en mutabilité normale les données `CONSTANT` des blocs inscriptibles
  `data_bss`, `sdk_text_var*` et `system`. Garde : un littéral de pool (lu seulement par
  `mov.l`/`mov.w @(disp,PC)`) reste `CONSTANT` ; ce sont 47 des 48 données de `system` (code d'amorce
  d'IP.BIN). Journal `ApplyMutability: …` avec les comptes.
- **US2** : `tools/data_writes.py` (nouveau, `--check` dans `rebuild.sh`) écrit
  `symbols/data-writes.csv` : les plages de `game_data` écrites (code, vidages, image du disque).
  Une donnée `CONSTANT` de `game_data` qui recouvre une ligne repasse en mutabilité normale ; les
  autres restent `CONSTANT`. Fin de passe : 19 données remises, 782 gardées.
- **US3** : 49 fonctions changent dans `build/decomp` (16 fichiers). `TLobbyBall_render` 8C24154C
  retrouve son `switch` à 7 entrées (cas 0, 1, 2, 3, 6), sans override. `ApplyJumpTables(verif)` :
  520 tables retrouvées seules (519 avant), 0 override retiré (1 avant). Échantillon de 15 fonctions
  (graine 2026) : 15 lectures plus justes, aucune moins juste. Aucune vraie table constante n'a perdu
  sa lecture (§4).
- Passes : 0 décompilation en échec, `check_types`, `gen_sources --check`, `check_bodies --check` OK,
  0 contradiction, preuves sans échec ; point fixe dès la passe 1, trois passes au même md5 (§6).

## 1. Constat (rappel de docs/218 §3)

`DreamcastRE.java` (dc-re-ghidra, `markReadOnlyAsConstant`) marque `CONSTANT` toute donnée dont les
références sont toutes des lectures. Le décompilateur remplace alors la lecture par la valeur de
l'image (un vidage de RAM). Une variable écrite par base + décalage, par une boucle de copie ou par
un appelé n'a pas de référence d'écriture : elle devient constante.

Recensement (script de brouillon `ConstCensus.java`, lecture seule) :

| Bloc | `CONSTANT` juste après `DreamcastRE` (passe 1) | `CONSTANT` en fin de passe, avant | après |
|---|---:|---:|---:|
| `data_bss` | 318 | 52 | 0 |
| `sdk_text_var*` | 5 | 5 | 0 |
| `system` | 49 | 48 | 47 (littéraux de pool) |
| `game_data` | 2 629 | 801 | 782 |

Les comptes « juste après » sont plus grands : `ApplyGlobals` et `ApplyDataTables` recréent ensuite
les données nommées, ce qui efface leur réglage. Les blocs en lecture seule (`game_text`,
`sdk_text`, `game_vtables`, `sinit_text`) et les blocs MMIO (non initialisés, volatils) ne sont pas
touchés.

## 2. US1 : `ApplyMutability.java`

- Pour chaque donnée définie de mutabilité `CONSTANT` dans un bloc initialisé et inscriptible :
  - littéral de pool : toutes ses références viennent d'un `mov.l @(disp,PC)` ou `mov.w @(disp,PC)`
    dont l'adresse calculée est la donnée → reste `CONSTANT` ;
  - bloc `game_data` → mutabilité normale si la donnée recouvre une ligne de
    `symbols/data-writes.csv`, sinon reste `CONSTANT` ;
  - autre bloc (`data_bss`, `sdk_text_var*`, `system`) → mutabilité normale.
- Le réglage est effacé (`MutabilitySettingsDefinition.DEF.clear`), pas remplacé. Rien n'est créé,
  supprimé ni retypé. Idempotent.
- Journal de la passe :
  `ApplyMutability: 3001 CONSTANT data in writable blocks; normal again: data_bss 318, game_data 31,
  sdk_text_var* 5, system 2; pool literals kept CONSTANT: system 47; game_data kept CONSTANT 2598 (read
  only); game_data evidence: disc 2, dumps 5, indexed 19, indexed+disc 3, indexed+dumps+disc 2;
  rows 1908`.
- Garde des littéraux : sans elle, la première version remettait les 48 données de `system`. Le C de
  8C008490 (amorce d'IP.BIN, appel de 8C008C40 par un littéral, masques `0xff0f`, adresse MMIO
  `0xff00001c`) aurait lu des `DAT_` au lieu des constantes du code. La seule donnée de `system`
  remise est le vecteur d'appel système 8C0000B4 (§4).

## 3. US2 : tri de `game_data` (`tools/data_writes.py`)

### Règle

Une donnée de `game_data` est une variable si l'une des preuves suivantes la recouvre ; sinon c'est
une constante (lue seulement) et elle garde `CONSTANT`.

| Preuve (`kind`) | Source | Lignes |
|---|---|---:|
| `store` | écriture à adresse constante vue dans le code | 1 237 |
| `indexed` | écriture par base + indice inconnu (boucle de copie, tableau) ; étendue : de la base au prochain objet cité par un littéral de pool | 19 |
| `dumps` | mot différent entre les 23 vidages | 231 |
| `disc` | mot de l'image du disque différent du vidage (`build/disc/disc-image.bin`) | 421 |

- **Suivi des registres** : flot de données sur tout le code des blocs `game_text`, `sinit_text` et
  `sdk_text`, décodé linéairement (pas de liste de fonctions : pas de dépendance à la passe
  précédente). Arcs : suite, `bt`/`bf` (délai de `bt.s`/`bf.s`), `bra`, retour d'appel (r0 à r7
  perdus), cas de `symbols/jump-tables.csv`. Les mots de pool et les tables de saut sont des données.
  Jonction : un registre garde sa valeur si tous les prédécesseurs sont d'accord ; deux constantes à
  moins de 64 Kio deviennent « base + indice inconnu » (pointeur qui avance dans une boucle).
- **Formes d'écriture** : `mov.{b,w,l} Rm,@Rn`, `@-Rn`, `@(disp,Rn)`, `@(R0,Rn)`,
  `mov.{b,w} R0,@(disp,Rn)`, `fmov FRm,@Rn`, `@-Rn`, `@(R0,Rn)`, `movca.l`, `tas.b`, `sts.l`/`stc.l`.
- **Non vu** : l'écriture par un appelé (pointeur passé en argument : `memcpy`, constructeur), les
  écritures relatives à GBR. Les vidages et le disque les rattrapent quand la valeur change.
  Compter un pointeur encore présent dans r4 à r7 à un appel comme écriture a été essayé et rejeté :
  132 données de plus, surtout des vecteurs constants copiés vers la pile (8C0EA1D8, 8C255AE6).
  Suivre les pointeurs rangés dans `game_data` (charger la valeur de l'image) n'ajoute rien.
- **Sans disque** (`tools/external` absent) : les lignes `disc` du CSV existant sont gardées telles
  quelles ; la reconstruction reste identique.
- **Déterministe**, sans Ghidra, ~8 s. `--check` compare au fichier, `--stats` donne les comptes.

### Résultat sur les 801 données `CONSTANT` de fin de passe

| Preuve | Données | Exemple |
|---|---:|---|
| `indexed` | 10 | 8C2FBAFC… : tableau de 110 entrées de 40 octets remis à zéro par 8C040A50 |
| `indexed` + `disc` | 3 | 8C345F8C/8E/90 : `flash_reg_load` 8C23D7C4 copie 32 octets vers 8C345F78 |
| `dumps` | 5 | 8C310E08… : champs `attr`/`texaddr` des noms de textures de `TTecRaFoie` |
| `disc` | 1 | 8C30DC68 : pointeur rempli au démarrage |
| aucune | 782 | gardées `CONSTANT` |

- **`store`** ne recouvre aucune des 801 : une écriture à adresse constante a toujours sa référence
  d'écriture dans Ghidra (et `DreamcastRE` ne marque pas la donnée). Les lignes restent dans le CSV :
  elles protègent le jour où Ghidra manquerait l'écriture.
- **Contrôle des 782** : seules 2 sont dans un objet (de la base citée au prochain objet cité) dont
  d'autres champs sont écrits : 8C312938 et 8C312948, dans la table de 8 entrées de 16 octets
  `{int, int, float, int}` de 8C312914 (`TObjEneRe7Berura_load_assets` 8C0D1594). Seuls les flottants
  de +0x38 et +0x48 sont écrits (8C0D3190) ; les champs lus sont des entiers de table. Gardées
  `CONSTANT` à raison. Échantillon de 20 autres relu au §9.

## 4. US3 : effet sur le C

Comparaison de `build/decomp` (passe 1) avec le dépôt (`cd963ccb`) :

| Mesure | Avant | Après |
|---|---:|---:|
| Fichiers de `build/decomp` changés | — | 16 sur 54 |
| Fonctions dont le C change | — | 49 |
| `switch(` | 559 | 560 |
| « Could not recover jumptable » | 142 | 145 |
| « Treating indirect jump as call » | 142 | 145 |
| « Switch is manually overridden » | 4 | 4 |
| « Exceeded maximum restarts » | 23 | 23 |
| « Removing unreachable block » | 99 681 | 99 615 |
| Décompilations en échec | 0 | 0 |
| `ApplyJumpTables(verif)` : tables retrouvées seules / overrides retirés | 519 / 1 | 520 / 0 |

Fonctions changées, par bloc des lectures nouvelles : `data_bss` 35, `game_data` 8, `system` 3,
`sdk_text_var*` 3.

### `TLobbyBall_render` 8C24154C

- `switch(DAT_8c527f10._4_2_)` à 7 entrées : cas 0, 1, 2, 3, 6, comme `units/TLobbyGoal.cpp`. Sans
  override ; `ApplyJumpTables` ne retire plus rien. SC-001 atteint.
- `NStack_40.r = (float)DAT_8c527ee3 / 255.0` au lieu de `0.0`.
- « Exceeded maximum restarts » et 53 blocs « unreachable » restent (déjà vus en docs/218 §3 : ils
  n'empêchent pas le `switch`).

### Autres gains notables

- `TLobbyGoal` 8C24286C : les branches des types de balle 6 et 2 (particules, `camera_quake`) étaient
  absentes ; +60 lignes. 8C2426C4, 8C242004, 8C240D7C, 8C240F44 : lectures des paramètres de balle
  au lieu de 0.
- `dhc` 8C1FA75C (réponse DHCP) : le corps entier réapparaît (+37 lignes) ; l'octet de tampon lu en
  8C5028F0 était replié.
- `TObjCity_Season_XmasWreath` 8C1D90BC et 8C1D9218 : le dessin réapparaît (modèle lu dans
  `DAT_8c4f39e4`, pointeur de tas replié à 0).
- PPP 8C1FD7EA, 8C1FF8E6, 8C1FFA18… : `sRam00000058` (pointeur nul replié) devient
  `*(short *)(DAT_8c50b0bc + 0x58)`.
- 8C1056E8 : la tête de liste n'est plus un pointeur de vidage (`-0x7305d750`).
- `njUserClipping` 8C38DB9A : `y0`/`y1` lus dans `sdk_text_var28` au lieu de `0` et `0xf`.
- `flash_reg_get_n1/n2` 8C23D640/8C23D660 : la comparaison au mot magique `0x4e31` se fait sur le
  champ lu, plus sur une constante.

### Avertissements en plus

Les 3 « Could not recover jumptable » et « Treating indirect jump as call » viennent de `syBtFntGet`,
`syBtFntChkSmph` et `syBtFntClrSmph` (8C3850A8, 8C3850BC, 8C3850D0) : `mov.l lit(8C0000B4) ;
mov.l @r0,r0 ; jmp @r0`. Le vecteur d'appel système était replié en `LAB_8c001000 + 2` (adresse
de vidage, dans le bloc `system`) ; le C appelle maintenant `(*DAT_8c0000b4)()`. Lecture plus juste
(vecteur posé par le BIOS) ; le saut indirect est signalé comme appel, ce qui est le sens réel.

### Échantillon (graine 2026, 15 fonctions dont le C change)

8C06E1EC, 8C06EB3C, 8C1056E8, 8C1FD7EA, 8C1FF8E6, 8C1FFA18, 8C240D7C, 8C240F44, 8C24154C, 8C242004,
8C2426C4, 8C24286C, 8C2550EC, 8C3850A8, 8C3CD7F4.

- Plus juste : 15/15. Une valeur de vidage n'est plus prise pour une constante (pointeurs de tas,
  paramètres, indices, couleurs, champs de tableau remis à zéro au démarrage). SC-002 atteint sur
  l'échantillon.
- Moins lisible sans être faux : 8C1FD7EA (`iVar1 = DAT_8c50b0bc` placé dans la condition),
  8C3850A8 (avertissement de saut indirect).
- Aucune vraie table constante n'a perdu sa lecture : les 19 données de `game_data` remises sont
  écrites (tableau remis à zéro, copie depuis la flash, mot variable entre vidages ou différent du
  disque) ; les 8 fonctions de `game_data` changées lisent ces champs.

## 5. Choix

- **Liste explicite contre règle à la volée** : l'écriture par base + indice inconnu ne se lit pas
  dans les références de Ghidra ; elle est calculée en Python (`symbols/data-writes.csv`, `--check`),
  comme `jump-tables.csv`.
- **Étendue d'une écriture indexée** : jusqu'au prochain objet cité par un littéral de pool. Simple et
  déterministe ; elle peut couvrir trop large (8C318298 : 6 752 octets), ce qui va dans le sens sûr
  (mutabilité normale).
- **`system`** : remis en entier sauf les littéraux de pool. Le code d'IP.BIN est dans ce bloc.
- **MMIO** : non touché (blocs non initialisés et volatils : rien à replier).

## 6. Passes

Ghidra 12.1.2, `tools/rebuild.sh` du worktree sous `systemd-inhibit`, puis `tools/phase_passes.sh`.

| Passe | Résultat | md5 de `symbols/` (hors `coverage-history.csv`) |
|---|---|---|
| 1 | EXIT 0 ; 20 030 décompilées, 0 échec ; `check_types` OK ; `data_writes --check` OK ; `gen_sources --check` OK ; 0 contradiction ; preuves 1 380 fichiers, 0 échec ; `check_bodies --check` OK | `14fc1bf3e39372d3a017d2e78e264b9c` |
| 2 | mêmes critères, EXIT 0 | `14fc1bf3e39372d3a017d2e78e264b9c` (point fixe) |
| 3 | mêmes critères, EXIT 0 | `14fc1bf3e39372d3a017d2e78e264b9c` |

md5 calculé comme `tools/phase_passes.sh` (`find symbols -type f ! -name coverage-history.csv | sort |
xargs cat | md5sum`). Passe 1 lancée seule par `tools/rebuild.sh`, passes 2 et 3 par
`tools/phase_passes.sh` (qui s'arrête dès deux md5 égaux de suite). Seul fichier nouveau de `symbols/` :
`data-writes.csv` ; aucun autre fichier de `symbols/` ne change. `build/decomp` en fin de passe 3 :
les mêmes 49 fonctions et les mêmes comptes qu'en passe 1 (§4). `README.md` n'est pas modifié.

Chiffres (avant = fin de phase 114, `cd963ccb`) :

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions | 20 030 | 20 030 |
| Octets de code | 2 602 632 | 2 602 632 |
| `matched` / `matched_bytes_pct` | 13 864 / 98,30 | 13 864 / 98,30 |
| `shc_matched` / `shc_matched_bytes_pct` | 1 041/1 174 / 73,91 | 1 041/1 174 / 73,91 |
| Fichiers de `build/decomp` changés | — | 16 |

## 7. Restes et points à vérifier

- **Écritures par un appelé** non vues (`memcpy`, constructeurs, méthodes sur un objet de
  `game_data`) : une variable écrite ainsi, de même valeur dans les 23 vidages et sur le disque,
  resterait `CONSTANT`. Aucun cas trouvé dans les 782 relus par objet ; à surveiller.
- **Avertissements** : +3 sauts indirects (`syBtFnt*`), attendus.
- **TBoss1Dragon** 8C06C5D8, 8C06E1EC : `DAT_8c479410` est maintenant variable ; la mort du
  décompilateur sur override de table y reste (docs/217 §6, inexpliquée).
- **`store`** : 1 237 lignes sans effet aujourd'hui (Ghidra voit ces écritures). Les garder ou les
  retirer du CSV : choix de l'agent principal (elles rendent le CSV plus long, pas plus lent).
- **`build/disc`** : `data_writes.py --check` lit `build/disc/disc-image.bin`, écrit plus tôt par
  `decode_disc_image.py` dans la même passe.

## 8. Écarts aux consignes

- Copies du projet Ghidra dans le brouillon (`scratch-1/gh0` depuis le dépôt principal, `gh1`, `gh2`)
  pour le recensement et les essais ; jamais `build/ghidra` directement. Copie du dépôt principal en
  lecture seule.
- `build/disc/` produit dans le worktree par `decode_disc_image.py` (ignoré par git).
- Aucun autre écart. `proofs.csv`, `tests/` et `tools/external` inchangés ; `coverage-history.csv`
  restauré après chaque passe. Rien du SDK ni de l'autre décompilation ; aucun nom tiré des vidages
  (les vidages servent seulement à constater qu'un mot varie).

## 9. Auto-contrôle

20 données de `game_data` gardées `CONSTANT` en fin de passe, tirées au hasard (graine 2026) parmi
les 782, relues dans `sh-elf-objdump` (lecteur, valeur de l'image) :

- 18 sont la source d'une copie : boucle `mov.l @r3+,r0 ; dt ; mov.l r0,@r5 ; … ; bf.s ; add #8,r5`
  ou suite de `mov.l @(k,rS)` / `mov.l rX,@(k,rD)`, vers la pile ou vers un objet (vecteurs,
  modèles d'initialisation ; valeurs `0`, `1.0`, `-100.0`, `30.0`, `7.0`, `0.07`, `24.0`, octets) :
  8C290194, 8C2FF1A0, 8C30913A, 8C30ED84, 8C31427C, 8C31647C, 8C321104, 8C321A54, 8C32200C, 8C325420,
  8C3258F8, 8C3309C4, 8C33416C, 8C3348F0, 8C33713C, 8C34213C, 8C346594, 8C348144 ;
- 2 sont des pointeurs sans référence d'une table de pointeurs vers le code (8C29563C, 8C29567C).

Aucune n'est écrite par le code visible, aucune ne varie entre les vidages ni avec le disque.
**20/20 conformes** (vraies constantes lues seulement).

Les 15 fonctions de l'échantillon du §4 ont aussi été relues (diff du C, désassemblage pour 8C23D7C4,
8C040A50, 8C3850A8) : 15/15 plus justes.
