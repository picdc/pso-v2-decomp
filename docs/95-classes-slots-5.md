# 95 — Vtables anonymes et noms structurels, 5 (phase 21, US3)

_2026-10-19. Chantier US3 de `specs/020-units-states-vtables-fields/` (SC-003). Copie Ghidra de
mesure : `build/ghidra-p21-3`._

Suite de [82](82-classes-slots-4.md). Mêmes règles qu'en [42](42-slot-names.md) et
[46](46-class-names.md) : deux indices indépendants au moins, nom inventé marqué
« nom de role; invente », pas de collision, pas de nom en cas de doute.

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Vtables anonymes (`unnamed` + `orphan`) | 20 | **10** (−10) | ≥ 8 nommées |
| Vtables nommées (`class-hierarchy.csv`) | 1 127 | **1 137** (99,1 %) | — |
| Noms structurels (`Classe_vNN`, `vt8C…_`) | 72 | **43** (copie) | < 50 |
| Lignes de `symbols/analysis-classes.csv` | 254 | **264** (+10) | — |
| `match_units.py --check` | 0 | **0** | 0 |
| `check_proofs_symbols.py --check` | 0 | **0** (simulé, voir plus bas) | 0 |
| Auto-contrôle (20, graine 2026) | — | **20/20** | — |

- **Mesure** : `class_hierarchy.py --validate`, `pso_gc_match.py` (26 noms structurels →
  sémantiques), puis sur la copie `ApplyHierarchy.java` (30 appliqués, dont les 3 constructeurs),
  `ApplyMethodNames.java` et `ExportFunctions.java` vers le scratchpad. 29 noms changent ;
  43 noms structurels restent (23 `_vNN` et 20 `vt8C…_`).
- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme ; accord phase 1 inchangé (142/148 ; 144/148 à l'exécution).
- **Déterminisme** : une seconde exécution de `class_hierarchy.py` puis de `pso_gc_match.py`
  donne des fichiers identiques (`cmp`). Aucun nom en double dans `method-names.csv`.
- Aucun outil modifié. `classes.h`, `class-fields.csv` et `field-names.csv` ne sont pas
  régénérés ici (US4). Aucune valeur de dump n'a servi.

## 1. Classes nommées (10)

Les indices complets sont dans la colonne `note` de `symbols/analysis-classes.csv` (préfixe
« phase 21 »). Tous les noms sont des noms de rôle inventés.

| vtable | Classe | Fonctions | Indices principaux |
|---|---|---:|---|
| 8C27BE04 | `TBoss2BreakParts` | 1 | base certaine des deux suivantes (chaînes ctor/dtor) ; compteur +0x20 jusqu'à 160 images ; fragments de 0x2C octets mus par `FUN_8c1761c0` ; mot « BreakParts » de la variable orpheline 8C324D24 de l'unité |
| 8C27BDE8 | `TBoss2JointBreakParts` | 4 | créée par le seul `TBoss2Joint_break_joint` ; 19 éclats du modèle 6 (table 8C4EC180) ; particule 0x171 |
| 8C27BDCC | `TBoss2DeRolLeBreakParts` | 4 | créée par le seul `TBoss2DeRolLe_run_task` sur `boss_flags & 0x80`, bit posé par le seul `TBoss2DeRolLe_on_shell_broken` ; 28 éclats du modèle 5 (table 8C4EC184) placés par `body_matrices` ; particule 0x170 |
| 8C27BDB0 | `TBoss2FallingPart` | 3 | classe morte (P4.21) ; gravité, sol (`point_snap_to_floor`), rebond ×−0,8, fondu ; dessine un sous-arbre du modèle 2 de De Rol Le (`derolle_draw_shell_tree`) avec une ombre |
| 8C288184 | `THotEyeLineCtrl` | 3 | classe morte de l'unité `TObjHotEyeLine` ; lit le compte 8C527F80 écrit par `battle_record_kill` (appelé par le seul `TObjHotEyeLine_run_task`) ; crée la suivante pour un joueur visé par plus d'une ligne ; `njPrintD` des compteurs |
| 8C288168 | `THotEyeLineHitLight` | 4 | créée par la seule précédente ; 300 images ; remet à 0 le minuteur 6x78 du joueur (éteint sa ligne) et l'éclaire (`entity_light_set_full`) |
| 8C2883EC | `TEffStarLight2D_PadTest` | 3 | classe morte ; l'objet piloté +0x20 a sa position en +0x30 comme `TEffStarLight2D` (`set_position`, `_Base_run_task`) ; le dtor le détruit comme `TEffStarLight2D_Base_dtor` ; données 8C347DEC/DF8 entre la variable `TEffStarLight2D` et la couleur de `_Base_render` ; gâchettes R/L de la manette 0 |
| 8C2715AC | `TProximityLight` | 3 | classe morte ; distance xz des 4 joueurs au centre +0x20 sous le rayon +0x2C ; interpolation de deux couleurs et deux vecteurs ; `light_list_add` par joueur (sauf zone 0xF) |
| 8C27D520 | `TVmuFileTaskWait` | 2 | classe morte de l'unité `TAdVmuSaveCheck` ; `vmu_file_task_update` chaque image jusqu'au retour à 0 de l'état 8C4EC5EC ; le dtor ferme la fenêtre +0x24 et détruit l'objet +0x20 |
| 8C27B658 | `TItemDropFromData` | 2 | fille morte de `TItemDropTask` ; même `item_drop_task_update` que `TItemDropFromPlayer` ; à l'atterrissage `item_create_from_data(this+0x58)` (vérifié au désassemblage, 8C16C0DC), position +0x48 et salle +0x28 copiées dans l'objet ; aucun envoi réseau |

Remarques :

- **De Rol Le.** [46] et [71] laissaient ces quatre vtables à cause des deux variables orphelines
  `TBoss2BoneMask` (8C324D20) et `TBoss2BreakParts_Shell` (8C324D24) : quatre classes pour deux
  noms, ordre et rôles contradictoires. Les noms retenus ne les attribuent pas. Ils viennent du
  créateur de chaque classe (segment ou corps de De Rol Le). Le mot « shell » de
  `on_shell_broken` est lui-même un nom d'analyse : il n'est pas un indice indépendant.
- **Lignes de l'œil.** `battle_record_kill` (8C24D6DC) est mal nommé : `TObjHotEyeLine_run_task`
  lui passe son joueur et le joueur que sa ligne touche (`TObjHotEyeLine_update`). Il compte les
  lignes qui visent chaque joueur et range la cible de chaque ligne (8C527FE0), lue par
  `battle_target_chain_returns_to`. Ce n'est pas un compte de victimes. Nom proposé :
  `hot_eye_line_record_target` (fichier de noms, hors chantier).
- **Classe pilote de `TEffStarLight2D`.** `units/vt8C2883EC.cpp` la décrivait comme « caméra de
  mise au point ». La cible n'est pas une caméra : sa position est en +0x30, comme celle de
  `TEffStarLight2D`, et les données de la classe sont dans le bloc de l'unité de l'effet.
- Quatre de ces unités montrent une vtable plus haute pour la classe dont le code vient en
  premier (ajout à P1.8).

### Fichiers de preuve

Les sources de preuve gardent leurs classes `vt8C…` et leurs étiquettes : `check_proofs_symbols`
résout une classe `vt8CXXXXXX` par sa vtable ([89] §1). Aucun source recompilé.

| Fichier | Changement |
|---|---|
| `tests/mwshc/units/vt8C2883EC.cpp` | `@unit vt8C2883EC` → `@unit TEffStarLight2D_PadTest` ; deux lignes d'hypothèse |
| `tests/mwshc/dtors.cpp`, `families_p8.cpp`, `families_p9.cpp`, `units/TAdVmuSaveCheck.cpp` | inchangés (classes `vt8C27BE04`, `vt8C27BDE8`, `vt8C27BDCC`, `vt8C27BDB0`, `vt8C288184`, `vt8C288168`, `vt8C2715AC`, `vt8C27B658`, `vt8C27D520` et étiquettes `__dt__10vt8C…`, `_vt8C2715AC_render`, `_vt8C288168_render`) |

**Contrôle.** `check_proofs_symbols.py --check` avec les 29 nouveaux noms superposés (`--names`)
et une copie de `translation-units.csv` où l'unité 8C251688 porte son nouveau nom (`--units`) :
0 contradiction. Sur le dépôt tel quel, une contradiction `unite-absente` (8C251688) reste
jusqu'à la régénération de `translation-units.csv` par `translation_units.py`, que
`rebuild.sh` lance avant le contrôle (même situation qu'en [82] pour `vt8C28D304`).

## 2. Impasses (10 vtables, 43 noms structurels)

- **Classes mortes à corps vides ou trop courts** : vt8C270734 (dtor seul), vt8C27B63C
  (`run_task` et `render` vides), vt8C27DC74 (unité des vibrations, `run_task` et `render`
  vides : un seul indice, l'unité).
- **vt8C271600** : minuterie (+0x24 jusqu'à +0x20) dont le dtor appelle
  `player_end_interaction_phase` sur l'entité +0x28. Rôle lisible (fin différée d'une phase
  d'interaction du joueur) mais aucun créateur ni autre indice : non nommé.
- **vt8C26E104** : inchangé ([46], `EffCurse` ou `EffPreExpl`).
- **vt8C2823C4** (partie de fenêtre de type 11) : rangée d'au moins 10 cases de 16 × 16 et
  `icon_count` icônes ; aucun écrivain de `icon_count` (+0x10) ni de définition de fenêtre de
  type 11 retrouvé.
- **vt8C28CDAC** : `TObjDFEndMove` reste `speculative` ; ses deux méthodes gardent `vt8C28CDAC_`.
- **Orphelines** 8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20 : zone SDK ou données.
- **Hors vtable** : `vt8C271578_dtor`, `vt8C27156C_dtor` (`analysis-names.csv`, [88]) : ces
  vtables ne sont pas dans `vtables.csv` ; le nom vient du fichier de noms, hors chantier.
- **Slots `_vNN`** (23) : ceux de [71]. Recherche refaite dans l'export (k = slot + 2,
  P4.12) : `vtable[0x4d]` (slot 75) et `vtable[0x51]` (79) n'ont aucun site ; `vtable[0x4f]`
  (77) a toujours le seul `TItemWeapon_on_unequip`. Les sites `vtable[0x17]` (slot 21) appellent
  des familles qui redéfinissent déjà le slot (`TItem`, `TODoorBase`…). Rien de nouveau.

## 3. Auto-contrôle (graine 2026)

`random.Random(2026).sample` : 20 des 29 fonctions renommées, relues dans l'export C
(`build/decomp`) ou le désassemblage.

| Fonction | Nouveau nom | Relecture | Verdict |
|---|---|---|---|
| 8C16C06C | `TItemDropFromData_dtor` | pose 8C27B658 puis `TItemDropTask` ; `TObject_dtor` | ✔ |
| 8C1768D4 | `TBoss2DeRolLeBreakParts_ctor` | pose 8C27BE04 puis 8C27BDCC ; 28 éclats, matrice +0x4F4 | ✔ |
| 8C176E74 | `TBoss2FallingPart_render` | ombre au sol, `derolle_draw_shell_tree(+0x20)` | ✔ |
| 8C251688 | `TEffStarLight2D_PadTest_dtor` | cible +0x20 : drapeaux \|= 1 ; `TObject_dtor` | ✔ |
| 8C24D578 | `THotEyeLineCtrl_run_task` | 8C527F80 > 1 → `THotEyeLineHitLight_ctor` ; remise à zéro | ✔ |
| 8C2517FC | `TEffStarLight2D_PadTest_render` | sphère de débogage, rayon 3 | ✔ |
| 8C1765A8 | `TBoss2JointBreakParts_dtor` | 8C27BDE8 puis base 8C27BE04 | ✔ |
| 8C24D534 | `THotEyeLineCtrl_dtor` | pose 8C288184 ; `TObject_dtor` | ✔ |
| 8C24D678 | `THotEyeLineCtrl_render` | `njPrintD` des deux tableaux | ✔ |
| 8C1837B0 | `TVmuFileTaskWait_dtor` | `TWindowBase_close_and_destroy(+0x24)` ; +0x20 détruit | ✔ |
| 8C176B28 | `TBoss2DeRolLeBreakParts_render` | 28 nœuds du modèle 5 | ✔ |
| 8C24D8F0 | `THotEyeLineHitLight_run_task` | 300 images ; 8C527FB0[joueur] = 0 ; lumière | ✔ |
| 8C176D34 | `TBoss2FallingPart_run_task` | gravité, sol, rebond, fondu | ✔ |
| 8C176CF0 | `TBoss2FallingPart_dtor` | seul installeur de 8C27BDB0 | ✔ |
| 8C24D8AC | `THotEyeLineHitLight_dtor` | pose 8C288168 ; `TObject_dtor` | ✔ |
| 8C0B6C80 | `TProximityLight_dtor` | seul installeur de 8C2715AC | ✔ |
| 8C176674 | `TBoss2JointBreakParts_render` | 19 nœuds du modèle 6 | ✔ |
| 8C0B6CC4 | `TProximityLight_run_task` | rayon +0x2C, interpolation, `light_list_add` | ✔ |
| 8C176A5C | `TBoss2DeRolLeBreakParts_dtor` | 8C27BDCC puis base 8C27BE04 | ✔ |
| 8C16C0BC | `TItemDropFromData_run_task` | `item_create_from_data(this+0x58)` (8C16C0DC) | ✔ |

Résultat : **20/20**. Biais : 9 éléments sont des destructeurs, nommés par leur seule classe ;
le nom de classe est relu, pas un rôle de méthode.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P1.8 | quatre unités où les vtables suivent l'ordre inverse du code de leurs classes | observé |
| P4.21 | six classes mortes nommées par leur rôle ; liste des anonymes restantes | observé |

## Points à vérifier par l'agent principal

- Lancer `translation_units.py` (ou la passe complète) : l'unité 8C251688 prend le nom
  `TEffStarLight2D_PadTest` ; sans cela `check_proofs_symbols --check` signale `unite-absente`.
- Les dix classes sont dans `classes.h` sous leur ancien nom : une passe de plus pour le point
  fixe (comme en [82]).
- Renommer `battle_record_kill` (8C24D6DC) et, s'il y a lieu, `battle_get_player_6x78_timer`
  (minuteur de la ligne de l'œil) : fichier de noms (US2 ou agent principal).
- La copie `build/ghidra-p21-3` porte les nouveaux noms (mesure). Aucun commit, pas de
  `git stash`, aucun téléchargement.

## Fichiers

- `symbols/analysis-classes.csv` : 10 lignes ajoutées.
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` : régénérés.
- `tests/mwshc/units/vt8C2883EC.cpp` : annotation `@unit` et hypothèse.
- `docs/45-codegen-patterns.md` : ajouts à P1.8 et P4.21.
- `docs/95-classes-slots-5.md` : ce document.
