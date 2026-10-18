# 71 — Slots et classes restants, 3 (phase 15, US5)

_2026-10-18. Chantier US5 de `specs/014-islands-fields-feedback/` (SC-005). Copie Ghidra de
mesure : `build/ghidra-p15-5`._

Suite de [65](65-classes-slots-2.md). Mêmes règles qu'en [42](42-slot-names.md) et
[46](46-class-names.md) : deux indices indépendants au moins, nom inventé marqué
« nom de role; invente », pas de collision, pas de nom en cas de doute. Les impasses de 65 ont
été relues avec l'export C de la phase 14, plus lisible (convention FPSCR, [62](62-fpscr-render.md)).

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Noms `_vNN` de l'export (`build/decomp`, définitions) | 68 | **26** (−42) | ≥ 40 remplacés |
| Export Ghidra (`build/ghidra-p15-5`) : noms `_vNN` | 68 | **26** | — |
| Export Ghidra : fonctions à préfixe `vt8C…_` | 198 | 118 | — |
| … vtables encore citées en préfixe | 58 | 36 | — |
| Vtables anonymes (`unnamed` + `orphan`) | 63 | **38** (−25) | ≥ 25 nommées |
| Vtables nommées (`class-hierarchy.csv`, `named` + `root`) | 1 087 (94,5 %) | **1 112 (96,7 %)** | — |
| Lignes de `symbols/analysis-classes.csv` | 214 | **239** (+25) | — |
| Lignes de `symbols/slot-names.csv` | 316 | **346** (+30) | — |
| Auto-contrôle slots (20, graine 2026) | — | **20/20** | ≥ 18/20 |
| Auto-contrôle classes (20, graine 2026) | — | **19/20** strict, 20/20 cohérents | ≥ 18/20 |

- **Mesure** : `ApplyHierarchy.java` (76 noms au premier passage, 1 au second),
  `ApplyMethodNames.java` (51 puis 1), puis `ExportFunctions.java` vers le scratchpad. 121 noms
  changent dans l'export (préfixes de classe compris). Les 42 fonctions remplacées sont les mêmes
  dans `method-names.csv` et dans l'export.
- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme ; accord phase 1 inchangé (142/148 ; 144/148 à l'exécution).
- **Déterminisme** : deux exécutions de `class_hierarchy.py` puis de `pso_gc_match.py` donnent
  des fichiers identiques (`cmp`). Aucun nom en double dans `method-names.csv`. Aucun conflit
  `slot-names` au journal.
- `tools/class_hierarchy.py` et `tools/pso_gc_match.py` n'ont pas été modifiés.
  `name_functions.py` n'a pas été lancé.

## Méthode

Outils du scratchpad (non versionnés) : liste des slots d'une vtable et des redéfinitions ;
balayage du désassemblage du cœur (8C010000..8C26C000) à la recherche des appels virtuels
(`mov.l @(24,rX),rY` puis `mov.l @(off,rY)`, `mov #off` + `add`, `mov.l lit(off)` + `add`, ou
`mov.l @(r0,rY)`, P4.13), 6 672 sites ; recherche textuelle de `vtable[k]` (k en hexadécimal
dans l'export : `vtable[0x12]` pour le slot 16) ; appelants par les literal pools ; fenêtres de
variables de nom (P4.22).

Deux remarques sur la lecture :

- `vtable[k]` s'écrit en **hexadécimal** dans l'export (`vtable[0x17]` = slot 21). Une recherche
  en décimal ne trouve rien.
- Un champ `f_XXXX` appelé à +0x10.. est le vptr d'un objet **membre** (P4.13, ajout) : dans
  `TObjEneMe3ShinowaReal`, `f_0418` est le vptr du `TMaterialFade` placé en +0x404.

## Slots nommés (30 lignes, 42 fonctions)

Les notes complètes sont dans `symbols/slot-names.csv` (préfixe « phase 15 »).

| vtable (classe) | slots | Indice principal |
|---|---|---|
| 8C26D23C `TObjAction` | 16 `remove_exp`, 43 `is_fleeing`, 52 `check_status_immunity`, 65 `inflict_stun`, 73 `set_technique_level` | vol d'EXP (cas 3 de `receive_player_attack` : slot 16 puis slot 15 `add_exp`) ; bit 0x1000 des meutes et `ai_move` forcé dans `TObjControl_run_task` ; bit 0x40 des `TItemLockCountCtrl` et `clear_status_effects` ; cas 0x14 de `receive_attack` et décompte de `update_paralysis` ; niveaux de technique (+0x404 = bloc +0x3BC + 0x48) écrits par `TNpcPlayer_ctor` et `cmode_apply_char_template` |
| 8C271724 `TTecProjectileBase` | 5 `on_vanish`, 6 `print_debug_params` | appelé avant la destruction (mur, pas de cible) ; Foie : particules 0x1DC/0x1DD ; `njPrint` POWER / USE TP / CH SPD… |
| 8C271314 `TTecTargetPointBase` | 6 `update_at_target` | état 1 de `run_task`, posé par `update` quand la cible est atteinte |
| 8C281C40 `TItemEffNeedleBase` | 5 `follow_target` | `Needle` suit la sphère de l'entité ; `NeedlePos` (fixe) garde la base vide |
| 8C2753DC, 8C2753B8 (`TAttackTrace_*`) | 6 `remove_oldest_pair` | même décalage dans les deux filles (pas 0x20 et 0x30) ; pendant de `add_point_pair` |
| 8C27516C `TOKey` | 21 `offer_lock_on_target`, 24 `on_switch_flag_6x05` | appelé par `update_on/off` des clés ; `sub6x05_handler` (+0x68) quand l'entité existe |
| 8C27FCD0 `TObjMesBase` | 15 `update_idle`, 16 `update_script` | état `f_00E8` de `run_task` : 0 attente, 1 script (`TQuestThread` lancé par `on_player_action`) |
| 8C26F888 (anonyme) | 15 `update`, 16 `draw` | seuls appels de son `run_task` et de son `render` (après `is_in_view`) ; `TObjBattery` dessine son modèle |
| 8C28103C `TObjCityDoor` | 23 `is_in_draw_range` | testé par le `render` des quatre portes de la cité |
| 8C272A00 `TObjEneMe3Shinowa` | 111 `can_leap_attack`, 116 `spawn_mirages`, 119 `state_split_mirages`, 120 `state_vanish`, 121 `state_toggle_fade` | phase 5 (bond) et sonde 8C0D4FE4 commune ; corps égal à `split_on_hit` ; `run_phase` cas 0xE/0xF/0x10 (P4.13) ; création des mirages ; fondu à −1 et y = −500 ; `TMaterialFade` membre (show/hide puis fade_out/fade_in) |
| 8C26C9D0 `TPvrWaveTexture` | 0 `advance_phase`, 1 `update` | `TEF_PvrWave_run_task` appelle +0xC (vptr +0x20) ; le slot 1 appelle le slot 0 puis réécrit la texture |
| 8C272CA0 `TWindowPartTexture` | 3 `update_gauge` | `TWindowStatus_ctor` range max/current HP-TP en +0x20/+0x24 puis l'appelle |
| 8C27B800 `TBoss2Joint` | 109 `break_joint` | `on_hit` l'appelle quand `f_03B0` tombe à 0 ; ensuite les dégâts vont au corps |
| 8C26DCDC `TObjEneDD` | 103 `set_spheres_airborne`, 104 `set_spheres_grounded`, 105 `is_confused` | hauteur au-dessus du sol ≥ / < 30 (Bm3Fly, Canadin, Joint, Shinowa) ; bit 0x10 (confusion) et recherche d'un ennemi au lieu du joueur |

## Classes nommées (25)

Les indices complets sont dans la colonne `note` de `symbols/analysis-classes.csv`.

| Famille | vtables → classes | Indices principaux |
|---|---|---|
| Code téléchargé | 8C26CEF4 `TRelCodeLoader`, 8C26CED8 `TRelCodeRunner` | `psov2_decrypt_load_rel_code` puis création du second ; le second appelle son code en +0x20 |
| Fichiers chargés | 8C270D90 `TRelFileHolder` | `load_rel_file`, `load_pr2_pr3`, `word_select_data_file_load` ; racine 8C4E65D0 (`sinit_rel_holder_root`) |
| Techniques | 8C27144C `TTecGrantsPulse`, 8C271680 `TTecRaFoieExplosion`, 8C27B690 `TTecLukerPosSearch` | créateurs uniques (`TTecGrantsEff_run_task` ; `TTecRaFoie_explode_at_target`, textures `f064_*plasma01` ; `TTecLuker_ctor`) |
| Variable orpheline | 8C271338 `TTecCtrl` | variable 8C3107EC suivie de `technique_names`, que seul son `render` lit (P4.22, ajout) |
| Parties de fenêtre | 8C273F5C `TWindowPartGauge` (type 2), 8C2745B0 `TWindowPartRollingNumber` (5), 8C274C88 `TWindowPartSprite` (6 et 7), 8C282828 `TWindowPartInfoLine` (10) | table de sauts de `window_parts_create` ; corps (jauge à deux segments, nombre qui défile, image d'une texlist, « libellé : valeur ») |
| Caméras | 8C2710A8 `TCameraModeDebugOrbit` (1), 8C271110 `TCameraModeFixedTrack` (7), 8C2822B4 `TCameraModeVoloptCore` (10) | table des créateurs 8C30ED54 ; deuxième manette ; œil de la requête et visée sur le joueur ; `volopt_core_get_active` |
| Joueurs PNJ | 8C27505C `TNpcPlayerCtrl` | `area_create_common_objects` ; ctor crée les `TNpcPlayer`, dtor détruit les joueurs PNJ |
| Armes | 8C27BAB8 `TItemWpnShellCasing` | créé au nœud de l'arme par les fusils (SpreadGun, Yasuminkov…) ; gravité ; minuterie de 15 images |
| Effets | 8C27D598 `TParticleTrail`, 8C2711FC `TParticleBallistic` | `point_trail_push` et laser de De Rol Le ; mode 0 de `TParticleCtrl_run_task` (vitesse, amortissement, gravité) |
| Empreintes | 8C28B7A0 `TFootprintSpawner`, 8C28B784 `TFootprint` | zone 0xB en difficulté 3 ; pied gauche puis droit à des images fixes du mouvement ; sprites couchés au sol qui s'effacent en 50 images |
| Fin du jeu | 8C284050 `TStaffRoll`, 8C283E30 `TEndingScene` | `AdEnding.rel` et `ending.adx` ; `TEndingBack_run_task`, `end_player_apply_pose` |
| Divers | 8C2881E4 `TDelayedBgm`, 8C279664 `TBoss2TunnelDoorOpen`, 8C26CA18 `TDebugSelectWindow` | `duel1.adx`/`duel2.adx` après 45 images ; deux nœuds du modèle 10 écartés de ±70 à la fin du tunnel ; liste de débogage avec rappel sur l'entrée choisie |

## Impasses

- **Slots laissés (26 fonctions)** :
  - `TObjAction` 21, 75, 77, 79 (et `TObjPlayer` 75, 79, 86) : aucun appelant retrouvé dans la
    famille, même en hexadécimal ; 77 a un seul appelant (`TItemWeapon_on_unequip`) et un seul
    corps (rend 0).
  - `TObjEneMe1Canadin` / `CanadinLeader` 115 et 116 (phases 3 et 4) : relus avec l'export
    FPSCR. Phase 3 : vol bas (15), lueur bleue à l'entrée, SE 0x3001A après un décompte ;
    phase 4 : vol haut (45) et attente de l'ordre 0x80000 avant `choose_attack`. Rôles
    plausibles (approche, attente d'ordre) mais un seul indice chacun.
  - `TObjEneDD` 96 (bits 0x700000 des sphères = contact, sans appelant dans la famille).
  - `TCameraModeBase` 8 et `TCameraModePlayer` 8/11 (`TCameraModeVoloptCore` 11) : le slot 8
    place la caméra derrière un joueur avec un décalage donné, le slot 11 calcule des drapeaux
    d'obstruction ; aucun appelant pour 8, rôle de 11 non séparé.
  - `TBoss2Joint` 110 (vide, seule phase de `run_phase`), `TOMine` 94 (troisième SE de zone,
    sans appelant), `TItem` 24 et `TItemEquipBase` 24 (calcule les bonus et les retranche d'un
    tableau r7, sans appelant), `TItemWeapon` 56 (vide), `TObjNpcBase` 97 (vide),
    `TObjBase` 8 (vide, 573 vtables).
  - `TItem` 28 (`use` probable : `sub6x27_handler` l'appelle sur tout objet) : **non nommé** car
    `pso_gc_match.py` donne la priorité à la ligne de la classe qui définit le slot sur les lignes
    intermédiaires (`TItemWeapon` 28 `attack`, `TItemProShield` 28 `start_guard_effect`) : la
    ligne renommerait ces deux fonctions. Voir les points à vérifier.
  - `vt8C386530` slots 1 et 2 : ce n'est pas une vtable. Les deux « fonctions » sont l'intérieur
    de `syFbrSwitchToFiber_ISR_START` (taille 0x19C dans `sg_syf2_.obj` de `shinobi.elf.lib`
    R10.1, 8C38630C..8C3864A8) et la suite de `syFbrDelayedSwitchToFiber2`. À traiter par les
    bornes SDK, hors de ce chantier.
- **Classes laissées (38)** :
  - Écrans frontaux 6 (vt8C282894), 8 (vt8C2829B8) et 0x16 (vt8C28D358) : textes de
    `language_text` lus à l'exécution ; 8 et 0x16 sont deux saisies de mot de passe jumelles de
    `TAdLoginPassword`. Écran 0x15 (vt8C28D304) : efface le bloc d'enregistrement
    (`flash_reg_clear`) puis revient au titre, mais aucun code n'écrit l'indice 0x15 : retiré.
  - vt8C26C9FC : journal de débogage de 8 lignes, classe morte, auteur des lignes inconnu :
    retiré (un seul indice de rôle).
  - Filles de `TMaterialFade` (vt8C274524, vt8C27531C, vt8C27C1E4, vt8C2834DC) : modes de
    mélange Chunk (0x1D00 ; 0x2100/0xC00 ; 0x2500 ; sauvegarde de l'état du matériau) lus, rôle
    de jeu non séparé.
  - De Rol Le (vt8C27BE04, BDE8, BDCC, BDB0) : `TBoss2BoneMask` / `TBoss2BreakParts_Shell`
    restent contradictoires (vt8C27BDE8 naît de `break_joint`, mais l'ordre du code contredit
    celui des variables).
  - `TAreaClock` : vt8C2845C4, vt8C284570, vt8C28458C (créés à chaque « beat » Internet) ;
    vt8C288168 / vt8C288184 (`TObjHotEyeLine`) ; vt8C27B658 (largage mort) ; vt8C2715AC (lumière
    de proximité, morte) ; vt8C271600, vt8C27D520, vt8C27DC74, vt8C27B63C, vt8C270734,
    vt8C2883EC (corps vides ou triviaux) ; vt8C26E104 (`EffCurse` ou `EffPreExpl`) ;
    vt8C2823C4 (type 11, rangée d'icônes) ; vt8C26F888 (base de `TObjContainerIdo` et
    `TObjBattery` à rendu borné par la distance, sans variable de nom).
  - Orphelines 8C2EC9B8, 8C386530, 8C4033F4, 8C4037CC, 8C40BFA4, 8C40CCB0, 8C58DB20 : zone SDK
    ou données.

## Auto-contrôle (graine 2026)

`random.Random(2026).sample` : 20 des 42 fonctions renommées, puis 20 des 25 classes. Chaque
élément est relu dans l'export C ou le désassemblage.

**Slots**

| Fonction | Nouveau nom | Relecture | Verdict |
|---|---|---|---|
| 8C04ACAC | `TObjAction_remove_exp` | `sub r5` sur stats+0x1C, borne 0 (désassemblage) | ✔ |
| 8C0D519C | `TObjEneMe3Shinowa_can_leap_attack` | 100 < distance < 150, sonde 8C0D4FE4 | ✔ |
| 8C113794 | `TOKey_offer_lock_on_target` | `LockOn_offer_object_as_target` sous `is_in_view` | ✔ |
| 8C1C1FD0 | `TObjCityDoor_is_in_draw_range` | appel terminal du slot 11 | ✔ |
| 8C047794 | `TObjAction_inflict_stun` | 0x14 / durée / bit 0x4000 | ✔ |
| 8C086268 | `TObjComputer_update_idle` | offre de cible si `label_id` | ✔ |
| 8C119078 | `TAttackTrace_Texture_remove_oldest_pair` | décalage, compteur − 1 | ✔ |
| 8C0D82FC | `TObjEneMe3ShinowaReal_state_split_mirages` | création des mirages, phase 8, SE 0x30015 | ✔ |
| 8C0F7BD4 | `TWindowPartGauge_update_gauge` | appelle la base puis garde la valeur | ✔ |
| 8C0D8BEC | `TObjEneMe3ShinowaMirage_can_leap_attack` | `rts ; mov #0,r0` | ✔ |
| 8C087018 | `TObjBattery_draw` | `battery_draw_easy_model` | ✔ |
| 8C0133EC | `TObjAction_is_fleeing` | `@(52,r4) & 0x1000` | ✔ |
| 8C0BA3BC | `TTecProjectileBase_print_debug_params` | six `njPrint` de libellés | ✔ |
| 8C02CC0C | `TObjPlayer_set_technique_level` | octet +0x404 + r6 = r5 | ✔ |
| 8C03061C | `TPvrWaveTexture_advance_phase` | +0x1C + 1 modulo largeur − 2 | ✔ |
| 8C05BBD0 | `TObjEneDD_set_spheres_grounded` | bit 2 posé, bit 4 effacé | ✔ |
| 8C0D85F8 | `TObjEneMe3ShinowaReal_state_toggle_fade` | bascule 0x80000 et slots du membre +0x404 | ✔ |
| 8C175594 | `TBoss2Joint_break_joint` | bit 1, 20 000 PV, vt8C27BDE8 | ✔ |
| 8C0E1CA4 | `TWindowPartTexture_update_gauge` | +0x24 × +0x14 / +0x20 | ✔ |
| 8C0D52A4 | `TObjEneMe3Shinowa_spawn_mirages` | vide (base) ; Real : corps de `split_on_hit` | ✔ |

Résultat : **20/20**. Biais : 4 corps vides tenus par le rôle du slot.

**Classes**

| vtable | classe | relecture | verdict |
|---|---|---|---|
| 8C270D90 | `TRelFileHolder` | trois chargeurs, racine statique | ✔ |
| 8C273F5C | `TWindowPartGauge` | type 2 ; deux segments et délai | ✔ |
| 8C27BAB8 | `TItemWpnShellCasing` | créateurs : fusils ; gravité ; 15 images | ✔ |
| 8C2881E4 | `TDelayedBgm` | `duel1.adx` / `duel2.adx` (chaînes relues) | ✔ |
| 8C283E30 | `TEndingScene` | `TEndingBack_run_task` ; poses | ✔ |
| 8C28B7A0 | `TFootprintSpawner` | images de pas, pieds gauche/droit | ✔ |
| 8C271338 | `TTecCtrl` | variable suivie de `technique_names` | ✔ |
| 8C27D598 | `TParticleTrail` | 20 points ; `point_trail_push` | ✔ |
| 8C27505C | `TNpcPlayerCtrl` | `TNpcPlayer_ctor` par PNJ | ✔ |
| 8C27B690 | `TTecLukerPosSearch` | créé pour `TTecLuker_ctor` ; état 2/3 et position | ✔ |
| 8C274C88 | `TWindowPartSprite` | types 6 et 7 ; texlist et UV | ✔ |
| 8C279664 | `TBoss2TunnelDoorOpen` | deux nœuds frères écartés (x = ±d) ; « porte » déduite | ≈ |
| 8C271680 | `TTecRaFoieExplosion` | Rafoie ; textures plasma | ✔ |
| 8C2822B4 | `TCameraModeVoloptCore` | entrée 10 ; `volopt_core_get_active` | ✔ |
| 8C282828 | `TWindowPartInfoLine` | type 10 ; libellé, ':' et valeur | ✔ |
| 8C26CA18 | `TDebugSelectWindow` | rappel sur l'entrée validée | ✔ |
| 8C26CED8 | `TRelCodeRunner` | appel de +0x20 puis destruction | ✔ |
| 8C27144C | `TTecGrantsPulse` | toutes les 5 images, suit la cible | ✔ |
| 8C26CEF4 | `TRelCodeLoader` | déchiffrement puis création du runner | ✔ |
| 8C284050 | `TStaffRoll` | `AdEnding.rel`, lignes jusqu'à '*' | ✔ |

Résultat : **19/20** confirmés, 1 cohérent (rôle de porte déduit du mouvement des deux nœuds).
Deux noms prévus ont été retirés avant le tirage (écran 0x15, journal de débogage), faute de
second indice.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P4.13 | appel virtuel sur un objet membre (vptr hors +0x18) : `add rK,r4 ; mov.l @(20,r4),r0 ; mov.l @(off,r0),r0 ; jsr` ; lecture Ghidra d'un champ `f_XXXX` appelé ; ligne de l'index rapide | observé (8C0D86EC, 8C09F8B0) |
| P4.21 | nouveaux cas de classes sans constructeur émis (`TTecCtrl`, `TDebugSelectWindow`, `TRelCodeLoader`) | observé |
| P4.22 | variable orpheline suivie d'une table que lit la classe (`TTecCtrl` / `technique_names`) | observé |

## Points à vérifier par l'agent principal

- `method-names.csv` dépend aussi d'`analysis-names.csv` et de `sdk-analysis-names.csv` que
  d'autres chantiers modifient : le régénérer après intégration (`pso_gc_match.py`), puis
  relancer la mesure (`ApplyMethodNames` doit annoncer environ 51 noms, `ApplyHierarchy` environ
  76).
- `TItem` 28 : pour le nommer `use` sans renommer `TItemWeapon_attack` et
  `TItemProShield_start_guard_effect`, `slot_names()` devrait préférer une ligne
  intermédiaire à la ligne de la classe qui définit le slot (changement d'outil, non fait).
- `vt8C386530` (8C38631C, 8C3864CA) : rattacher ces octets aux fonctions SDK
  `syFbrSwitchToFiber_ISR_START` et `syFbrDelayedSwitchToFiber2` (bornes ou
  `sdk-analysis-names.csv`, hors chantier).
- Les classes renommées entrent dans les types (`gen_types.py`, `class_layouts.py`,
  `gen_sources.py`). Des preuves portent l'ancien nom de classe dans leur source
  (`units/vt8C26CEF4_8C03B368.cpp`, `units/vt8C26CED8_8C03B3E8.cpp`,
  `units/vt8C270D90_8C09B174.cpp`, `units/vt8C282828.cpp`, `units/vt8C27D598.cpp`,
  `units/vt8C271110.cpp`, `dtors.cpp`, `families_p8/p9/p12.cpp`…). Les outils de preuve ne lisent
  pas `class-hierarchy.csv` ; les symboles `@sym` restent ceux du source.
- La copie Ghidra `build/ghidra-p15-5` porte maintenant les nouveaux noms (mesure).
- Aucun commit, pas de `git stash`, aucun téléchargement.

## Fichiers

- `symbols/slot-names.csv` : 30 lignes ajoutées.
- `symbols/analysis-classes.csv` : 25 lignes ajoutées.
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` : régénérés.
- `docs/45-codegen-patterns.md` : ajouts à P4.13 (et index rapide), P4.21, P4.22.
- `docs/71-classes-slots-3.md` : ce document.
