# 57 — Unités recompilées, sixième série (phase 13, chantier US1)

_2026-10-18. Chantier US1 de `specs/012-units-dynamic-bounds/` (SC-001)._

Ce chantier prolonge [40](40-units-4.md), [49](49-slots-units.md) et [52](52-units-5.md). Il ajoute
des **unités de traduction complètes** (toutes les fonctions d'une unité de
`symbols/translation-units.csv` recompilées à l'octet) et des familles de fonctions de même forme.
Les trois compilateurs hors dépôt de [50](50-toolchain-search.md) restent choisis par fichier :
`mwshc` du 21 mars (défaut), `mwshc` du 12 mai (`// @compiler r3`), plug-in IDE R3 du 2 juin
(`// @compiler r3ide`). Les patterns sont rangés dans [45](45-codegen-patterns.md).

## Bilan

```text
$ tools/run_proofs.sh | tail -3                      # les trois compilateurs presents ; code 0
files: 434  as expected: 434  failed: 0  errors: 0
byte-identical functions: recompiled 3935, runtime library 44; counter-proofs failing as expected: 26
relocations of the passing proofs: 10440 of 10747 checked against the image (@sym), the rest masked
$ MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x tools/run_proofs.sh | tail -3   # sans les builds R3 : code 0
files: 434  as expected: 354  failed: 0  errors: 0  skipped (no mwshc R3 / R3 IDE plug-in): 80
$ python3 tools/match_units.py --check | head -1     # code 0, aucune declaration en echec
units: 973  complete: 379  partial: 488  untouched: 106
$ python3 tools/coverage.py --no-append | tail -3
matched          3932
matched_bytes_pct 10.16
units_complete   379
```

| | Avant (HEAD de la phase 13) | Après | SC-001 |
|---|---:|---:|---|
| Unités complètes nouvelles (même `translation-units.csv`) | — | **36** (+4 unités d'une fonction fermées à la demande de l'US3, §6) | ≥ 30 : atteint |
| Part des octets du jeu recompilés | 8,99 % | **10,16 %** (+1,17 point) | ≥ +1 point : atteint |
| Fonctions du jeu nouvellement recompilées | — | **289** (21 296 octets) | |
| Fonctions recompilées (suite) | 3 643 | 3 935 | |
| Fichiers de la suite | 424 | 434 | |
| Fichiers `// @compiler r3ide` | 47 | 76 | |
| Lignes de `symbols/proofs.csv` | 4 028 | 4 336 (+308) | |

Le décompte « unités complètes » de `match_units.py` (379) mélange ce chantier et le regroupement
refait par l'US3 ([59](59-bounds-units-names.md)) : les 36 unités sont celles que la comparaison
« étiquettes de `HEAD` contre étiquettes actuelles » rend complètes sur le même CSV
(script de contrôle non versionné, rejouable avec `git show HEAD:<fichier>`).

## 1. Méthode

1. **Unités presque complètes** (`match_units.py`, une ou deux fonctions manquantes) : surtout des
   armes `TItemWpn*`. Chaque fonction manquante est écrite d'après le désassemblage, puis compilée
   avec les **trois** builds (`try3.sh`, script de travail : la même source avec `@compiler mars`,
   `r3`, `r3ide`). Le build retenu est celui qui fait passer **tout** le fichier.
2. **Unités entières par analogie** : `TTecDeband` écrite à la main, puis `TTecSifta`, `TTecResta`,
   `TTecAnti` dérivées par substitution (adresses, constantes, ordre des fonctions) et quelques
   retouches ; `TTecReverser` reprend les déclarations.
3. **Familles** : groupes de fonctions de même forme (instructions égales, immédiats et pool
   exceptés) sans représentant prouvé. Un représentant est écrit à la main dans
   `tests/mwshc/families_p13_reps.cpp`, puis une famille (`phase=13`) est ajoutée à
   `tools/match_siblings.py`.

## 2. Unités nouvelles

Compilateur : `r3ide` = plug-in du 2 juin ; `mars` = défaut ; `3` = les trois builds conviennent.

| Unité | Fonctions (ajoutées) | Compilateur | Ce qui manquait / recette |
|---|---|---|---|
| `TItemWpnBag`, `TItemWpnSealNodachi`, `TItemWpnMuramasa` | 5, 4, 4 (1 chacune) | r3ide (r3 aussi) | slot 54 : événement minute `new vt8C283xxx(f_01BC, f_00E6, n)` ; base `TItemTimerEventU(TObject *, unsigned short, long)` (P2.15) |
| `TItemWpnSunShade`, `TItemWpnUmbrella` | 7, 7 (2) | r3ide | slot 51 (ouverture, son 0x10024) et slot 54 (minute 90 images ; vtable 8C283F3C pour l'ombrelle, vérifiée par `@sym`) |
| `TItemWpnLavisBlade`, `TItemWpnBasyoSen2` | 5, 4 (1) | r3ide, 3 | slot 49 : `techs == 2` puis slot 33 == 1 puis `FUN_8c076e50(k, 0, 1)` ; le flottant est le **premier** paramètre (P2.3) |
| `TItemWpnSRed`, `TItemWpnTwinGun` | 9, 5 (1) | r3ide | slot 49 : techniques Deband/Shifta ; boucle `i != 2` (P7.4) |
| `TItemWpnPickel`, `TItemWpnOnScythe` | 6, 6 (1) | r3ide | slot 50 : angle de la lame (macro `WPN_SWING_V50`, prédicats `? 1 : 0`, flottants déclarés `lo, hi, frame`) |
| `TItemWpnBearCane`, `TItemWpnBlueCane` | 9, 9 (2) | mars (3) | slot 53 (pommeau) et slot 49 (Foie / GiBarta) |
| `TItemWpnCSorcer` | 9 (2) | r3ide (r3 aussi) | slot 53 (TP rendu : lire le TP avant le champ) et slot 57 (table d'échelles) |
| `TItemWpnOnWindCane` | 8 (1) | mars (3) | slot 52 : bit 0x10 de l'objet du modèle |
| `TItemWpnBindMechGun` | 5 (2) | r3ide | slot 52 (second canon par le modèle +0x1CC) et slot 49 |
| `TItemWpnNaganoClaw` | 6 (2) | r3ide | slot 53 (deux traînées `TItemEffectWeapon`) et slot 52 (prédicat `subc`) |
| `TItemWpnOnSpreadGunB`, `TItemWpnSpreadGunB` | 6 (2), 11 (6) | r3ide | slot 53 (recul, tir de trois balles) ; balle `vt8C27BAB8` complète : création à constructeur inline, `render` (P8.17), minuterie |
| `TItemWpnSpreadGun`, `TItemWpnOnSpreadGun`, `TItemWpnUnknownSpreadGun` | 7 (4), 7 (4), 4 (1) | r3ide | cinq tirs par le slot 48 (cas 1 du §9 de [45]) |
| `TItemWpnSpreadNeedle`, `TItemWpnOnSpreadNeedle` | 4 (1), 4 (1) | r3ide | même forme, nœud 1 ; « ordre de chargement de this » levé par le plug-in |
| `TItemWpnGyaranzo` | 6 (1) | r3ide | quatre tirs en éventail |
| `TItemWpnMagicalPiece`, `TItemWpnMaserBeam` | 4 (1), 4 (1) | r3ide, mars (3) | **`__construct_array`** d'une liste locale de 11 cibles (P4.7 prouvé) ; `case 1` écrit avant `case 0` (P7.13) |
| `TItemWpnBasyoSen` | 4 (2, fichier nouveau) | r3ide | constructeur et slot 49 ; create et destructeur prouvés ailleurs |
| `TItemWpnPArms` | 5 (2) | 3 | slot 52 et tirage à 70 % : **méthode** sans `this` (r4 posé au second appel, P2.9) |
| `TItemWpnChaoCane` | 6 (3) | r3ide | slots 53, 49, 52 ; borne `0x1555 <= f` (P5.8) |
| `TItemWpnRabbitCane` | 6 (3) | r3ide | dessin animé ; 8C075040 appelée sans `this` (fonction libre) |
| `TTecDeband` | 12 (8, fichier nouveau) | r3ide | deux constructeurs (`(a, b, c)` et `(a, b, liste, d)` relayant `Parent(a, b, d)`, P2.12), liste membre (`__construct_array`), effet persistant |
| `TTecSifta`, `TTecResta`, `TTecAnti` | 12 (8), 12 (7), 10 (4) | r3ide | dérivées de `TTecDeband` ; Sifta remplit l'attaque après le test de mort ; Resta et Anti ont leur effet et la tâche sonore 8C0B6AB4 ; Anti copie ses paramètres de la table 8C310248 |
| `TTecReverser` | 8 (5, fichier nouveau) | r3ide | création à constructeur inline avec membre à constructeur inline : `#pragma inline_depth(2)` (P3.9) ; effet de résurrection |

Soit 36 unités et 88 fonctions écrites à la main (plus 11 au §6, 5 pour `TItemWpnScythe` et 23
représentants de familles). Unité presque complète ajoutée en passant :
`TItemWpnScythe` (5 fonctions dont le slot 50 par `WPN_SWING_V50`), déclarée `@unit-partial` car
le CSV actuel la fond dans l'unité heuristique `TItemProUnit` (8C17B444-8C17BD80, deux classes) :
toutes ses fonctions (8C17B444-8C17B6E4) sont prouvées ; elle peut passer en `@unit` après
reconstruction par `tools/translation_units.py` (segment fixe de l'US3).

## 3. Familles générées

`tests/mwshc/families_p13_reps.cpp` (23 représentants écrits à la main, mars) ;
`python3 tools/match_siblings.py tests/mwshc/families_p13.cpp` (151 fonctions, mars, les trois
builds conviennent) ; `python3 tools/match_siblings.py tests/mwshc/families_p13b.cpp --kinds
tail6,clr8,shoot86,dtor68c` (14 membres de familles de phase 12 apparus depuis, dont
`TItemShootModel_create` 8C1AC300 qui posait conflit de déclaration en phase 12).

| Famille | N | Représentant | Forme |
|---|---:|---|---|
| `scrgoto14` | 20 | 8C1CCA04 | écran frontal suivant : deux globales = deux constantes |
| `status34` | 10 | 8C051D50 | état d'ennemi : test, réaction, rend 1 ou 0 |
| `qopscore48` | 8 | 8C1709A8 | score de quête `r[a] + r[a+1] / r[a+2]` (conversion à la déclaration, P6.4) |
| `phase24` | 8 | 8C0553C8 | si la phase +0x30A n'est pas k, passe à la phase k |
| `shopcnt94` | 7 | 8C18FA78 | quantités du magasin par tranche de niveau |
| `lineadd48`, `se30`, `three26`, `cmdtext42` | 7 chacune | 8C1A0148, 8C0E606C, 8C1CC088, 8C02E17C | ligne de menu, son d'ennemi, trois appels, commande de serveur (texte + rappel) |
| `subcancel54`, `dtorfree30`, `clear4f34`, `light22` | 6 chacune | 8C197DAC, 8C042C54, 8C14EF14, 8C014874 | annulation de sous-fenêtre, destructeur `free9`, quatre flottants à 0, lumière de zone |
| `newtl32`, `qopret30`, `relglob30`, `plstatus42`, `seqcreate46`, `vs2create60` | 5 chacune | 8C031328, 8C16E9D8, 8C054CC8, 8C029FEC, 8C10B3A0, 8C257644 | `new C(tl_N)`, registre de quête = appel, `delete` d'une globale (vptr en +8), état du joueur (P7.14), `return new C(tl_N, a)`, épave VS2 (constructeur inline) |
| `itemrec30`, `sub6x32`, `lockon40`, `ephase38` | 4 chacune | 8C074B48, 8C067588, 8C084774, 8C0C2C78 | requête sur l'enregistrement d'un objet (slot 31), sous-commande 6x, verrouillage, phase d'ennemi |

Les représentants comptent dans les 23 + 151 + 14 = 188 fonctions des familles. Sans `--kinds`,
`match_siblings.py` donne à un fichier `families_p13*` les familles de phase 13 et à tout autre
fichier celles de phase 12 (`families_p12.cpp` régénéré garde son contenu).

## 4. Choix du compilateur

Sur les 37 fichiers d'unités de ce chantier (36 unités et `TItemWpnScythe`), 32 portent
`// @compiler r3ide` et 5 restent au build de mars (`TItemWpnBearCane`, `TItemWpnBlueCane`,
`TItemWpnOnWindCane`, `TItemWpnMaserBeam`, `TItemWpnPArms`, où les trois builds conviennent).
Parmi les 32, les événements minute (P2.15) et `TItemWpnCSorcer` correspondent aussi avec le build
de mai ; aucune fonction ne demande mars seul. Les écarts de mars sont ceux du §9 de [45]
(« `this` en dernier », registres, cas 6) ; le plug-in les lève tous ici. Le défaut reste mars
(trois fonctions sans écriture pour le plug-in, [52](52-units-5.md) §4, non retentées). Les
familles de `families_p13*.cpp` correspondent avec les trois builds et restent au build de mars.

## 5. Impasses et non tentés

- **Non tentés faute de temps** (gros, mais même méthode) : techniques à projectile `TTecFoie`,
  `TTecGiBarta`, `TTecMegid`, `TTecGiFoie`… (constructeurs de 550 à 780 octets sur la base
  8C0B9A94 de `TTecBarta`), armes `TItemWpnDevilCane` (8 fonctions), `TItemWpnDorillArm` (9),
  `TItemWpnWindCane` (11), `TItemWpnFireWand` (7), `TItemWpnCatHand`, `TItemWpnHand`,
  `TItemWpnDragonClaw`, `TItemWpnBerlaCanon` (4 chacune), `TItemWpnYasuShotGun`,
  `TItemWpnYasumuraShiki` (3), `TItemWpnDoubleCanon` (3, dont un tir de 650 octets).
- **Familles non écrites** : destructeurs de conteneurs (82 × 7, parents inline), `TDeadSpot_create`
  (68 × 8 : un flottant du pool chargé par `mova` que le gabarit ne sait pas encore écrire),
  `TWindowKeyBoardBase_key_f*` (70 × 7), menus de confirmation (90 × 6), `TOFenceAncient` (264 × 4).
- **Blocages connus non retentés** : `TAdPSOPlay` 8C266354, `TItemObject` 8C0E7760, 8C100470,
  8C033D18, `TBoss4DarkFalz`/`TBoss4Type3` (`__sinit`), slot 57 de `TItemWpnRikoSlicer` (cas 4),
  et les 31 unités à une fonction manquante de `match_units.py` (blocages documentés en
  [40](40-units-4.md), [49](49-slots-units.md), [52](52-units-5.md)).
- **Essais sans succès (puis résolus par une autre écriture)** : slot 49 de `TItemWpnBasyoSen2`
  avec `(Vec3 *, long, float)` (trois builds) ; slot 50 de `TItemWpnPickel` avec `if (held)` en
  premier et `frame` déclaré d'abord ; slot 53 de `TItemWpnCSorcer` avec la différence écrite d'un
  bloc ; `render` de la balle de `TItemWpnSpreadGunB` avec l'argument lu dans l'appel ou
  `if ((model = …) != 0)` ; constructeur 2 de `TTecDeband` déclaré `(a, b, c, liste, d)` (le
  parent reçoit alors cinq mots) ; `TTecReverser` sans `inline_depth(2)`.

## 6. Demandes de l'US3 (traitées)

Le regroupement de l'US3 ([59](59-bounds-units-names.md)) fige les unités `@unit` prouvées et
ajoute des débuts de fonctions ; cinq unités déclarées étaient trop courtes et une avait trois
fonctions nouvelles :

| Fichier | Fonctions ajoutées | Compilateur |
|---|---|---|
| `units/vt8C27B3E8.cpp` (`TShieldEditor`) | 8C167450, 8C167498, 8C16749C (`rts ; nop`), correctif fourni par l'US3 relu et intégré (7/7) | mars |
| `units/TObjSoloPlayWin.cpp` | `allowed` 8C26A8D4 : `return count_connected_players() <= 1;` | 3 |
| `units/TObjTailsTailsMove.cpp` | `FUN_8c26b100` 8C26B100 : ondulation, phase +0x2C += 0x444 | 3 |
| `units/TWindowBreakIn.cpp` | 8C217E74 : parties 0/3, 1/4, 2/5 cachées (bit 2) selon les bits de 8C480924 | 3 |
| `units/TWindowRoom.cpp` | 8C1CC05C (cadre), 8C1CC070 (texte), 8C1CC080 (partie de texte) | 3 |
| `units/vt8C28344C.cpp` (`TLogo`) | `game_mode_logo_run` 8C1E6B24 et `game_mode_logo_release` 8C1E6C30 | r3 (fichier), r3ide aussi |

Toutes ces unités sont complètes ; `match_units.py --check` ne signale aucune déclaration en échec.

## 7. Contradictions preuve ↔ symboles (pour l'US4/US5)

| Symbole | Fichier | Ce que dit la preuve |
|---|---|---|
| 8C076E50 `FUN_8c076e50` | signatures | `(this, float f, Vec3 *pos, long b)` : le flottant est le **premier** paramètre ; `pos` peut être nul |
| 8C075040 `weapon_draw_push_render_state` | — | appelée sans `this` (fonction libre) par le slot 57 de `TItemWpnRabbitCane` ; les preuves plus anciennes la déclarent membre |
| 8C17AB34 `rand_chance_70_percent` | functions.csv | méthode de `TItemWpnPArms` qui ne lit pas `this` |
| 8C0B6DD8 `TTecPlayerInfluence_ctor` | signatures | trois paramètres relayés (le 4ᵉ du constructeur fille passe en r7) |
| 8C223B64 `TItemTimerEvent_ctor` | signatures | `unsigned short id` (confirmé par six armes) |
| 8C07E1F8 `target_slot_ctor` | — | constructeur de l'élément de liste de cibles (id u16 0xFFFF, partie 0, distance 0.0) |
| 8C0B0AC8 et voisines | — | `params` en +0x78 (64 octets), `level` +0xBE, liste des cibles +0xFC dans les techniques `TTecPlayerInfluence` |
| 8C1CC05C `TWindowRoom_draw_frame` | — | `draw_texture_8C19A624(s, s + 16, 0, width)` où `s` est la valeur rendue par le slot 5 |

## 8. Patterns versés dans docs/45

- **P7.13** (nouveau, prouvé) : `switch` court, l'ordre des `case` du source fixe l'ordre des blocs.
- **P7.14** (nouveau, prouvé) : `if (!a || b) return 0;` place le retour nul avant le dernier appel.
- **P8.17** (nouveau, prouvé) : argument chargé dans le délai d'un `bt.s` = lecture avant le test.
- **P4.7** (essai → prouvé) : `__construct_array`, tableau local et membre.
- Compléments : **P2.3** (position d'un paramètre flottant), **P2.9** (`this` lu chez l'appelant),
  **P2.12** (relais partiel d'un constructeur), **P2.15** (événements minute, build de mai aussi),
  **P3.9** (membre à constructeur inline, `inline_depth(2)`), **P5.8** (constante à gauche),
  **P6.4** (moment de la conversion), **P7.4** (borne `!=`) ; index rapide (5 lignes), §10
  « Familles générées », Bilan recompté (103 → 109 patterns, en comptant P1.10, P2.16 et P8.16
  des autres chantiers).

## 9. Auto-contrôle (20 tirages, graine 2026)

Tirage `random.seed(2026); random.sample(…, 20)` parmi les 292 lignes `symbols/functions.csv`
ajoutées à `symbols/proofs.csv`, puis relecture : correspondance et relocations dans la sortie de
`mw_compare.py`, désassemblage relu pour la forme et le nom.

| Adresse | Nom (functions.csv) | Fichier | Contrôle |
|---|---|---|---|
| 8C0AC89C | `TTecAnti_run_task` | units/TTecAnti | MATCH, 4/4 ; lanceur, puis cibles verrouillées |
| 8C175E48 | `spread_shot_finish_cb` | units/TItemWpnSpreadGunB | MATCH ; `m_flags \|= 1` |
| 8C24A1B0 | `TItemWpnRabbitCane_update_extra` | units/TItemWpnRabbitCane | MATCH ; image d'animation (slot 53) |
| 8C24B9F0 | `TItemWpnSunShade_start_equip_effect` | units/TItemWpnSunShade | MATCH, 4/4 ; minute 90 images |
| 8C09D9FC | `TSetManager_create` | families_p13 (`newtl32`) | MATCH, 4/4 |
| 8C10B450 | `TShopEquipmentGearSequence_create` | families_p13 (`seqcreate46`) | MATCH, 4/4 |
| 8C25DC04 | `TItemWpnOnSpreadGun_on_draw_node` | units/TItemWpnOnSpreadGun | MATCH, 2/2 ; rotation Z ± angle |
| 8C1CCB08 | `frontend_screen_goto_vt8C2844D8` | families_p13 (`scrgoto14`) | MATCH, 2/2 ; écran 11 |
| 8C25D458 | `TItemWpnOnScythe_update_attacking` | units/TItemWpnOnScythe | MATCH ; angle de la lame (slot 50) |
| 8C2465A4 | `TItemWpnChaoCane_update_extra` | units/TItemWpnChaoCane | MATCH ; battement (slot 53) |
| 8C1CCBF8 | `frontend_screen_goto_vt8C2734B8` | families_p13 (`scrgoto14`) | MATCH, 2/2 ; écran 23 |
| 8C112838 | `FUN_8c112838` | families_p13b (`clr8`) | MATCH, 1/1 |
| 8C0148CC | `set_area_cnk_easy_light_color` | families_p13 (`light22`) | MATCH, 2/2 ; flottants +40..+48 |
| 8C0788D0 | `TItemWpnSpreadGun_on_draw_node` | units/TItemWpnSpreadGun | MATCH, 2/2 |
| 8C0AC484 | `TPlayerReviveEff_ctor` | units/TTecReverser | MATCH, 4/4 ; trois particules |
| 8C1709A8 | `qop_F848_give_damage_score` | families_p13_reps | MATCH, 2/2 |
| 8C090EEC | `TObjEneMe1Canadin_on_hit` | families_p13 (`phase24`) | MATCH, 1/1 ; phase 12 |
| 8C1CE10C | `TWindowMenuIconLine_add_no_mail` | families_p13 (`lineadd48`) | MATCH, 1/1 |
| 8C014CC0 | `light_cnk_multi_apply_ambient` | families_p13 (`light22`) | MATCH, 2/2 |
| 8C175C18 | `vt8C27BAB8_run_task` | units/TItemWpnSpreadGunB | MATCH, 2/2 ; balle : avance, gravité −0.2 |

**20/20 conformes** ; les noms relus concordent avec le code (8C24B9F0 « start_equip_effect » =
création de l'événement minute du slot 54 ; 8C25D458 « update_attacking » = angle pendant les coups).

## 10. Fichiers touchés

- `tests/mwshc/` : nouveaux `families_p13.cpp`, `families_p13b.cpp`, `families_p13_reps.cpp`,
  `units/TItemWpnBasyoSen.cpp`, `units/TItemWpnScythe.cpp`, `units/TTecDeband.cpp`,
  `units/TTecSifta.cpp`, `units/TTecResta.cpp`, `units/TTecAnti.cpp`, `units/TTecReverser.cpp` ;
  modifiés : 31 fichiers `units/TItemWpn*.cpp` (§2 ; `TItemWpnOriginalSaber` : seul l'ordre des
  arguments de `FUN_8c076e50` change), `units/vt8C27B3E8.cpp`,
  `units/TObjSoloPlayWin.cpp`, `units/TObjTailsTailsMove.cpp`, `units/TWindowBreakIn.cpp`,
  `units/TWindowRoom.cpp`, `units/vt8C28344C.cpp` (§6) ; `include/item_weapon.h`
  (`TItemTimerEventU` et macros `TIMER_EVENT_U(F)`, `FUN_8c076e50(float, Vec3 *, long)`,
  `FUN_8c0770d8`, champs `f_01CC`, `f_020C`, `SwingOwner` et `WPN_SWING_V50`, structures des
  cibles verrouillées).
- `tools/match_siblings.py` : 23 familles `phase=13`, choix des familles par défaut selon le nom
  du fichier.
- `symbols/proofs.csv` (+308 lignes), `docs/45-codegen-patterns.md`, ce document.
