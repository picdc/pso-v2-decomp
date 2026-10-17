# 46 — Noms des classes anonymes (phase 11, US1)

_2026-10-17. Chantier US1 de `specs/010-types-classes-reading/` (SC-001, research R1).
Copie Ghidra de mesure : `build/ghidra-p11-1`._

Fin de phase 10, 277 vtables sur 1 150 n'avaient pas de nom de classe. Leurs méthodes portaient
le préfixe `vt8C……_` (`vt8C26E5CC_on_attack`). `coverage.py` comptait donc 164 noms de slots
comme structurels. Le destructeur 8C052284 s'appelait `THunterGuildSeqOnlineTask_dtor`, alors que
la vraie `THunterGuildSeqOnlineTask` est la vtable 8C283640 (docs/43, contradiction 8 de docs/31).

## Résultat

| Mesure | Avant | Après |
|---|---:|---:|
| Vtables nommées (`class-hierarchy.csv`) | 873 (75,9 %) | **973 (84,6 %)** |
| Vtables sans nom | 277 | **177** |
| Noms par analyse (`symbols/analysis-classes.csv`) | 0 | **100** (objectif ≥ 100) |
| … dont chaîne d'origine (variable de nom orpheline) | — | 73 |
| … dont nom de rôle inventé (marqué dans la note) | — | 23 |
| … dont pso-gc (`TSocket`) et runtime MSL prouvé (`exception`, `bad_exception`, `bad_alloc`) | — | 4 |
| `method-names.csv` : noms à préfixe `vt8C…` | 711 | **403** (313 renommés, 251 → 159 vtables) |
| … dont noms de slots (`slot-analysis`) | 164 | **69** |
| Export Ghidra (`ExportFunctions`) : noms à préfixe `vt8C…` | 1 111 | **682** (−429) |
| … hors `_vNN` (noms sémantiques à préfixe anonyme) | 949 | **616** |
| … vtables encore citées en préfixe | 268 | **185** |
| `8C052284` | `THunterGuildSeqOnlineTask_dtor` | **`TObjColli_dtor`** |
| `8C208848` | `THunterGuildSeqOnlineTask_dtor_8C208848` | **`THunterGuildSeqOnlineTask_dtor`** |
| Auto-contrôle (20 tirés, graine 2026) | — | **19/20** strict, 20/20 cohérents |

Mesure : sur `build/ghidra-p11-1`, `ApplyHierarchy.java`, `ApplyMethodNames.java`,
`ApplyFunctionNames.java` puis `ExportFunctions.java` vers le scratchpad (365 + 306 + 32 noms
appliqués au premier passage). La ligne `method-names.csv` compare deux générations faites avec le
même `slot-names.csv` (celui du commit) : seul l'effet de ce chantier y figure.

- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme. L'accord avec la phase 1 ne bouge pas (142/148, 95,9 % ; 144/148 à l'exécution).
- **Déterminisme** : deux exécutions de `class_hierarchy.py`, de `pso_gc_match.py` et de
  `name_functions.py` donnent des fichiers identiques (md5).
- **Point fixe** : simulé sur la copie Ghidra. Le 2ᵉ passage de `name_functions.py` ajoute 3 noms
  `ctor-init` (`TItemWeapon_init`, `TAttackTrace_Polygon_init`, `TAdGuildCardLoad_init`) : leur
  constructeur porte désormais un nom de classe. Le 3ᵉ passage ne change plus rien.

## Méthode

### Fichier d'entrée

`symbols/analysis-classes.csv` : `vtable,class,provenance,confidence,note` (provenance
`analysis`). Chaque note donne au moins deux indices vérifiables (adresses, appels, chaînes). Un
nom sans chaîne d'origine commence par « nom de role; invente ».

`tools/class_hierarchy.py` le lit **après toutes les autres règles** : nom écrit par le
constructeur (`m_name`), par une init, noms partagés, identification structurelle pso-gc
(`TObject`), nom des dumps seuls. Une ligne n'est prise que si la vtable n'a aucun de ces noms,
si sa confiance est `probable` ou `certain`, et si le nom n'est ni déjà pris (une autre vtable,
les dumps) ni en double dans le fichier. La note de la ligne reçoit « nom d'analyse ». Ce nom
n'est **jamais écrit dans `m_name`** : la validation compare donc ces vtables comme anonymes,
et le nom prédit des objets des dumps reste celui de l'ancêtre nommé le plus proche.

### Chaîne de propagation

| Étape | Effet |
|---|---|
| `class_hierarchy.py` | la colonne `class` reçoit le nom d'analyse |
| `ApplyHierarchy.java` (inchangé) | vtable `vtable_<Classe>`, `vtXXXX_ctor/_dtor/_vNN` → `<Classe>_…` (noms structurels seulement) |
| `pso_gc_match.py` | `hierarchy_ident()` donne le nouveau préfixe aux slots nommés (`<Classe>_on_attack`) et aux méthodes TObject |
| `name_functions.py` | un nom de `analysis-names.csv` en `vt<ADDR>_…` prend le nom de classe (14 noms : `vt8C270D30_create` → `TObjCMClassSelect_create`), sans toucher le fichier source |

Deux corrections ont été nécessaires :

- **`pso_gc_match.py`** : l'étiquette des dumps (`vtables.csv`, issue de `classes.csv`) passait
  avant `class-hierarchy.csv`. Quand les deux divergent, la hiérarchie gagne ; une ligne sans nom
  efface l'étiquette (les méthodes gardent `vtXXXX`). Effet : 18 noms corrigés, dont
  `8C052284` et `8C208848` ; aussi les noms résiduels `TLoadCtrl` (8C26C780), `TFogCtrl`
  (8C273CF4), `TWindowSubStatusDisp` (8C27DCEC) et le nom hérité `TAttackTrace` (8C2753DC). Les
  vraies classes perdent leur suffixe d'adresse (`TFogCtrl_dtor_8C121AB8` → `TFogCtrl_dtor`).
- **`name_functions.py`** : une fabrique des tables de création qui appelle le constructeur d'une
  base puis installe la vtable d'une classe anonyme (constructeur dérivé inline) n'est plus
  nommée d'après la base. Sans cette garde, nommer `TObjBase` aurait produit `TObjBase_create`
  pour la fabrique 8C255390 (lens flare, vtable 8C288BAC). `source_ctor_callers` avait déjà
  cette garde.

### Indices

1. **Variables de nom orphelines** (73 noms, docs/45 P4.21 et P4.22). Le constructeur d'une
   classe nommée écrit `m_name = C_name`, où `C_name` est une variable de `.data`. mwshc range
   ces variables dans l'ordre du source. 94 variables de l'image pointent vers une chaîne `T…`
   et ne sont lues par aucun code. Entre la variable de la classe nommée qui précède et celle
   qui suit, les classes anonymes du code (dans le même ordre) sont les candidates. Le nom est
   retenu quand :
   - il n'y a qu'une candidate et son rôle concorde (`TEnemyLookat` : caméra pilotée au clavier
     qui rend la main au joueur) ;
   - ou l'ordre des variables et l'ordre du code concordent sur plusieurs classes, et au moins
     une partie des rôles le confirme (sous-menus de la création de personnage : `AutoMkData`
     tire 6 `rand`, `Proportion` règle au pad maintenu, `Name` crée un `TKeyBoardControl`) ;
   - ou la chaîne est la première du `@stringBase0` de l'unité de la classe (`TObjAction`,
     `TObjNpcTown`, `TAdVMPlayer`), ou la variable précède directement ce pool
     (`TWeaponRandom`, `TArmorRandom`, `TToolRandom`, `TObjWarpAncient`).
   Beaucoup de ces classes ne sont jamais construites : leur constructeur inline n'est pas émis,
   donc la variable n'est pas lue (P4.21, essai `TDeadCtrl`).
2. **Rôle** (23 noms inventés). Le rôle est établi par plusieurs fonctions déjà nommées (phases 6
   à 10) et par la place de la classe. Le style suit les noms voisins : `TAd…` pour les écrans
   de `frontend_screen_create_requested` (8C1CC4D4, dont les entrées nommées sont `TAdPSOPlay`,
   `TAdPSOConv`, `TAdHunLicence`), `TLight…` pour les six tâches de lumière de
   `lights_setup_from_params`, `TObjCM…` pour la création de personnage.
3. **pso-gc** : `TSocket` (8C26C494), parent commun de `TTcpSocket` et `TUdpSocket`, comme
   `class TTcpSocket : public TSocket` dans `include/pso/TTcpSocket.h`.
4. **Runtime MSL prouvé** : les slots de 8C27DBA0/8C27DB90/8C27DBB0 sont
   `__dt__9exceptionFv`, `what__13bad_exceptionCFv`, `what__9bad_allocCFv` (`runtime_lib.c`).

Les objets des dumps (`tools/dyn/objects.py --anon`) n'ont donné aucun nom nouveau : les
vtables anonymes vues vivantes portent un `m_name` résiduel ou hérité (`TAttackTrace` sur
8C2753DC, qui est en fait `TAttackTrace_Polygon`). Ils ont servi de contrôle : 0 objet non
conforme après le changement.

## Classes nommées

| vtable | classe | indice | indices vérifiables |
|---|---|---|---|
| `8C26C494` | `TSocket` | pso-gc | pso-gc: class TSocket (include/pso/TSocket.h) = parent de TTcpSocket (include/pso/TTcpSocket.h: class TTcpSocket : public TSocket); DC: 8C26C494 est le parent commun de TTcpSocket (8C26C464) et TUdpSocket (8C26C434) par les chaines ctor/dtor; ancre TSocket de pso_gc_match.py (vtable reinstallee par le dtor de TTcpSocket; 5 slots purs apres les 5 de TObject); son dtor 8C0111D0 porte deja TSocket_dtor |
| `8C26C4C4` | `THeapMonitor` | rôle (inventé) | objet global de debug construit par __sinit 8C28D3A4 (P4.18); render_shadows 8C011F98 affiche ’%06X : Heap free size’ |
| `8C26C668` | `TFogServer` | variable orpheline | 8C2EE884 -> ’TFogServer’ juste apres celle de TFog (8C2EE880) dans .data; dtor 8C0135B8 juste apres le dtor de TFog (8C013570) dans le code: meme unite que TFog; fichiers foginfo.bin/fg_default.bin dans la meme donnee |
| `8C26C6A0` | `TLightDirect` | rôle (inventé) | fille de TLightBase; ctor installe light_direct_apply_color/direction/intensity |
| `8C26C6BC` | `TLightCnkMulti` | rôle (inventé) | fille de TLightBase; ctor installe light_cnk_multi_apply_* et multi_light_apply_* (lumieres Chunk multi) |
| `8C26C6D8` | `TLightCnkEasyMulti` | rôle (inventé) | fille de TLightBase; ctor installe light_cnk_easy_multi_apply_* et easy_multi_light_apply_* (njCnkEasyMulti) |
| `8C26C6F4` | `TLightCnkSimple` | rôle (inventé) | fille de TLightBase; ctor installe light_cnk_simple_apply_ambient/direction/color (njCnkSetSimpleLight*) |
| `8C26C710` | `TLightCnkEasy` | rôle (inventé) | fille de TLightBase; ctor installe light_cnk_easy_apply_ambient/intensity (njCnkSetEasyLight*) |
| `8C26C72C` | `TLightNinja` | rôle (inventé) | fille de TLightBase; son ctor installe light_apply_global_intensity/direction/color (njSetLightIntensity/Direction/Color: lumiere Ninja de base) |
| `8C26C764` | `TLightBase` | rôle (inventé) | base commune des six taches de lumiere creees par lights_setup_from_params (8C0142D8) dans l’unite TLightEditor; seul slot propre le dtor |
| `8C26C7FC` | `TObjBase` | variable orpheline | 8C2EEEB8 -> ’TObjBase’ entre celles de TObjMotion et TObjPlayer; seul candidat de la fenetre de code (ctor 8C01D1EC entre TObjMotion 8C01C488 et TObjPlayer 8C01E920); role: base de tous les objets poses (init_from_set_entry; editor_apply_params; is_in_view; get_name) et parent de TObjMotion/TObjParticle/TCameraBehaiv/TObjLight |
| `8C26CA50` | `TTimeList` | variable orpheline | 8C2F4428 -> ’TTimeList’ juste apres TList; fille de vt8C26CA6C (TList) avec un 2e tableau +0x30 (2e __dla); render 8C033B84 imprime ’%5d %s’ (temps; nom de tache m_name sauf TObject) puis le total: liste de temps d’execution |
| `8C26CA6C` | `TList` | variable orpheline | 8C2F4424 -> ’TList’ entre TObject et TMainTask (pool de l’unite TObject 8C2F448F: TObject TList TTimeList TMainTask); dtor 8C033A98 libere un tableau +0x28 par delete[] (__dla); render affiche 10 mots du tableau (njPrintH); parent de vt8C26CA50 |
| `8C26CE68` | `TEffLevelUp` | rôle (inventé) | seul createur vt8C26CE68_create appele par player_show_level_up (effet de montee de niveau); ctor et run_task creent des particules liees au joueur (TParticleCtrl_create_8C0A7B4C; TParticleCtrl_set_owner_id); style TEff* (TEffStarLight2D est aussi fille de TObject) |
| `8C26CF10` | `TObjNpcTown` | variable orpheline | 8C2FAA18 -> ’TObjNpcTown’ = premiere chaine du pool de l’unite (8C2FAA1C = @stringBase0 de vt8C26CF10); fille de TObjEnemy dont search_target/on_hit/on_death/is_target_in_attack_range sont vides (4 octets): PNJ inerte; render = entity_draw_simple_motion |
| `8C26D0C0` | `TEditorCtrl` | variable orpheline | 8C2FAB1C -> ’TEditorCtrl’ (fenetre TSwitch..TQuadSpriteCol); vt8C26D0C0 est la 1re classe de la fenetre (dtor 8C03D5C4) et la seule liee aux editeurs (editor_list_add; is_edit_mode); TBinModel (8C2FAB30) qui suit n’a pas de classe TObject |
| `8C26D0DC` | `TAdTitleMenu` | rôle (inventé) | ecran frontal 0 de frontend_screen_create_requested (8C1CC4D4; les ecrans nommes y sont TAdPSOPlay/TAdPSOConv/TAdHunLicence); menu titre (title_menu_update; title_menu_leave; s256_1st_title01) |
| `8C26D130` | `TQuadSpriteCtrl` | variable orpheline | 8C2FCA60 -> ’TQuadSpriteCtrl’ juste avant celle de TQuadSpriteNormal (8C2FCA88); seul candidat: dtor 8C040AA8 juste avant le ctor de TQuadSpriteNormal (8C040AEC); classe jamais construite (vtable installee par le seul dtor) donc ctor jamais emis: m_name jamais ecrit |
| `8C26D23C` | `TObjAction` | variable orpheline | 8C2FD600 -> ’TObjAction’ = premiere chaine du pool de l’unite (8C2FD61C; show_miss_text lit pool+11 ’MISS’); parent de TObjEnemy/TObjPlayer/TObjContainerBase/TOMine/TOTrap: objets qui recoivent des attaques (receive_attack; apply_knockback; show_damage_number) |
| `8C26D6EC` | `TObjColli` | variable orpheline | 8C2FEB50 -> ’TObjColli’ entre TKeyBoardControl et TObjCGrass; seul candidat (ctor 8C052214); parent de TObjCollision (8C26C3F0) et de TObjMotion; ses filles allouent des spheres de collision; corrige le nom residuel THunterGuildSeqOnlineTask des dumps (docs/43; la vraie THunterGuildSeqOnlineTask est 8C283640) |
| `8C26E0CC` | `TObjEneRe2Flower_EffCurse2` | variable orpheline | 8C2FF2BC; derniere classe de la fenetre avant EffCurse3 (8C05F820); etats 0/1/2 avec compteurs (clignotement) comme les effets de malediction; ordre des sources: si E0E8=EffSmoke (particules) E0CC est EffCurse2 |
| `8C26E0E8` | `TObjEneRe2Flower_EffSmoke` | variable orpheline | 8C2FF2B8; fenetre Bomb..EffCurse3 = 4 variables (EffCurse; EffPreExpl; EffSmoke; EffCurse2) et 3 classes mortes (dtor seul) E104 < E0E8 < E0CC; run_task 8C05F2A0 emet des particules au hasard (rand) tous les 4 tours: fumee; E0CC ne peut alors etre que EffCurse2 |
| `8C26E5CC` | `TItemWeapon` | variable orpheline | 8C309130 -> ’TItemWeapon’ entre TItem et TItemEffectWeapon; seul candidat (ctor 8C0756F4); fille de TItemEquipBase; parent de toutes les armes TItemWpn* (P4.1: TItemWpnRod_ctor appelle 8C0756F4); slots on_attack/weapon_play_swing_se; nom deja employe par les preuves (tests/mwshc/items.cpp class TItemWeapon) |
| `8C2704A0` | `TEnemyLookat` | variable orpheline | 8C30B608 -> ’TEnemyLookat’ entre TBoss1DragonDemo et TObjChip; seul candidat (dtor 8C08718C); run_task place l’oeil de la camera au clavier (keyboard_key_is_held; camera_set_eye); dtor rend la camera au joueur (camera_restore_player_mode) |
| `8C270C54` | `TObjCMName` | variable orpheline | 8C30CC9C; 5e sous-menu (8C098824); cree un TKeyBoardControl et copie le texte saisi (chara_making_copy_name) |
| `8C270C70` | `TObjCMProportion` | variable orpheline | 8C30CC58; 4e sous-menu (8C0987F4); reglage continu au pad maintenu (chara_making_pad_held x4; fabsf) de la silhouette |
| `8C270C8C` | `TObjCMAutoMkData` | variable orpheline | 8C30CC4C; 3e sous-menu (8C0987C4); run_task tire 6 rand puis applique (generation automatique du personnage) |
| `8C270CA8` | `TObjCMHairMenu` | variable orpheline | 8C30CC30; 2e sous-menu (8C098794) dans l’ordre des sources; lit la classe du modele (visual_config_get_model_class) et choisit au pad (choix de coiffure par classe) |
| `8C270CC4` | `TObjCMAssignMenu` | variable orpheline | 8C30CC24; sous-menus de vt8C270CE0 dans l’ordre du code CC4 < CA8 < C8C < C70 < C54 et des variables Assign < Hair < AutoMkData < Proportion < Name; les 3 derniers concordent par le role (rand; reglage continu; clavier) donc CC4 = AssignMenu |
| `8C270CE0` | `TObjCMMainMenu` | variable orpheline | 8C30C7B4 -> ’TObjCMMainMenu’ en tete de la donnee de l’unite: la table des classes (8C30CA98 HUmar..) qui suit n’est lue que par vt8C270CE0_render; cree par TCharaMaking_create; ses fonctions 8C098750..8C098824 creent les sous-menus (AssignMenu..Name) nommes juste apres |
| `8C270CFC` | `TObjCMCamera` | rôle (inventé) | camera de la creation de personnage: fille de la base de camera vt8C270F84; entree 5 de la table des createurs de camera 8C30ED54 (cible 0;10.5;0); code entre l’ecran de choix de classe et TObjCMMainMenu (8C096AB0..8C096BB8); style TObjCM* |
| `8C270D30` | `TObjCMClassSelect` | rôle (inventé) | nom de role; invente (aucune chaine): ecran de choix de classe de la creation de personnage; fonctions de son unite chara_making_class_select_open/input/confirm/finish; cree par TCharaMaking_update; style TObjCM* des ecrans voisins |
| `8C271D24` | `TEnemyKiller` | variable orpheline | 8C312018 -> ’TEnemyKiller’ (fenetre TObjEnemyCustom..TBreakUpMdl); 1re classe apres la famille C98..D08 (sans variable); run_task: get_enemy_by_id puis send_or_dispatch_subcommand (tue un ennemi par son id) |
| `8C271D40` | `TObjEneNanoDragoLaser` | variable orpheline | 8C312030; cree par 8C0C1DF4 (code de TObjEneNanoDrago); fille de TObjColli; tir oriente (atan2f; vec3_set_length) avec particules; ordre: Laser avant Beam en donnee et D40 avant D84 en code |
| `8C271D84` | `TObjEneNanoDragoBeam` | variable orpheline | 8C312060; cree par 8C0C0B2C (code de TObjEneNanoDrago); fille de TObjColli; rayon qui suit le sol (snap_point_to_floor_below) avec particules |
| `8C27219C` | `TObjEneMe1Canadin_EffLineGrad` | variable orpheline | 8C312340 entre EffDischarge et EffLight; seul candidat (dtor 8C0CBCB8); effet additif de la famille Canadin |
| `8C2721F0` | `TObjEneMe1Canadin_EffLineFade2` | variable orpheline | 8C312334 entre EffLineFade et EffLine; seul candidat (dtor 8C0CB774); run_task de 34 octets comme TObjEneMe1Canadin_EffLineFade_run_task (34 octets); render additif |
| `8C272260` | `TObjBoss1MokoHill_Belt` | variable orpheline | 8C3123F8 entre Canadin_EffLight et TObjBoss1MokoHill_SoloM; seul candidat (dtor 8C0CCCC0) dans l’unite TObjBoss1MokoHill_Solo |
| `8C273420` | `TObjDubParts` | variable orpheline | 8C313D60 juste apres TItemProShield; 1re classe de la fenetre (ctor 8C0E8B24); creee par 8C0CF0A8 dans le code de TObjEneDubchik; les autres candidats sont des ecrans frontaux |
| `8C273464` | `TAdVmuSpace` | rôle (inventé) | ecran frontal 1 (8C1CC4D4); controle de la place libre du VM (frontend_check_vmu_space; vmu_space_screen_blocks_needed; ’PSO______SYS’) |
| `8C273480` | `TAdOpeningMovie` | rôle (inventé) | cree par game_mode_opening_movie_init (mode 6); film d’ouverture pso_op3600.sfd; style TAd* des ecrans frontaux |
| `8C2734D4` | `TAdDialing` | rôle (inventé) | cree par game_mode_online_init (mode 16); affiche la numerotation (online_draw_dialing_number) |
| `8C273768` | `TObjEneDubLaser` | variable orpheline | 8C314A48 entre TODoorAncient04 et TOWreckAncient; seul candidat (ctor 8C0F0398); cree par 8C0CF9A8 (TObjEneDubchik_state_attack); particules dirigees vers un joueur |
| `8C273CF4` | `TObjEneDD_Damage` | variable orpheline | 8C315864 entre TOFenceAncient04 et TObjEneRe7BeruraPunch; seul candidat (ctors 8C0F37C4/8C0F3820); objet de degats (attack_probe_create) parent de TObjEneRe2Flower_Bomb; corrige le nom residuel TFogCtrl des dumps |
| `8C274C6C` | `TObjEneDf2Bringer_Eff_LanceTrace` | variable orpheline | 8C316F60 entre TWindowActionPalette et TObjEneDf2Bringer_Eff_Rush; seul candidat (dtor 8C10405C); trainee additive comme TAttackTrace |
| `8C274D94` | `TDeadPtcl` | variable orpheline | 8C317164; fille de TRadPtcl; v05 pose la particule au sol (find_floor_below_point): particule de mort |
| `8C274DB4` | `TRadPtcl` | variable orpheline | 8C317160 (TRadPtcl puis TDeadPtcl) dans l’unite de TDeadSpot; DB4 (ctor 8C107870) precede D94 (8C1079D4) et en est le parent; v05 place une particule au hasard (rand; TParticleCtrl_set_position) |
| `8C274DD4` | `TDeadSpot_Dark` | variable orpheline | 8C317184 juste apres TDeadSpot; fille de TDeadSpot; creee a la mort des ennemis sombres (TObjEneDf2Bringer/Re4Sorcerer/Re7Berura_state_dying) |
| `8C275094` | `TObjGyaranzoMine` | variable orpheline | 8C31B85C avant TObjGyaranzoMissile; ctor 8C111BC0 appele par 8C109EC0 (code de TObjEneGyaranzo); fille de TObjColli; collision avec joueurs et ennemis (entity_collide_with_players_and_enemies); l’autre candidat 8C27505C cree un TNpcPlayer |
| `8C2753B8` | `TAttackTrace_Texture` | variable orpheline | 8C31C000; fille de TAttackTrace; render njSetTexture + njDrawTexture3DEx (texture) |
| `8C2753DC` | `TAttackTrace_Polygon` | variable orpheline | 8C31BFFC (Polygon puis Texture); fille de TAttackTrace; render njDrawPolygon3DEx (polygones); m_name a l’execution TAttackTrace (dumps) |
| `8C275BA8` | `TObjNpcMale` | variable orpheline | 8C31D3B8 entre TObjNpcMaleTall et TObjNpcMaleBase; seul candidat (ctor 8C11FA20); fille de TObjNpcBase |
| `8C2768A8` | `TObjNpcFemale` | variable orpheline | 8C31D8F8 entre TOKurage et TObjNpcFemaleBase; seul candidat (ctor 8C1241E0); fille de TObjNpcBase |
| `8C27A154` | `TObjWarpAncient` | variable orpheline | 8C321C54 juste avant le pool de l’unite (8C321C60) de TObjGoalWarpAncient/TObjMapWarpAncient; seul candidat (dtor 8C157C44) |
| `8C27A324` | `TObjVoloptMissile` | variable orpheline | 8C321F94 entre TObjVoloptCage et TObjVoloptPillar; seul candidat (ctor 8C15A6F8); cree par 8C153BAC (TBoss3VoloptP02); projectile qui vise un joueur (vec3_to_angles; collision joueurs) |
| `8C27AE60` | `TBoss2Mine2` | variable orpheline | 8C322EEC; fille de TBoss2Mine; 2e fille (ctor 8C166A38) |
| `8C27B038` | `TBoss2Mine1` | variable orpheline | 8C322EE8 (Mine1; Mine2; TShieldEditor); fille de TBoss2Mine; 1re des deux filles (ctor 8C166450) |
| `8C27B3E8` | `TShieldEditor` | variable orpheline | 8C322F30; fille de TEditor (enter; update_editor; leave); 3e classe de la fenetre comme la 3e variable |
| `8C27BE20` | `TEffVoloptCageLaser` | variable orpheline | 8C324D88; ctor appele par 8C15345C (TBoss3VoloptP02; cage) comme TObjVoloptBeam; effet additif texture; ordre CageLaser < Laser < Beam = BE20 < BE3C < BE58 |
| `8C27BE3C` | `TEffVoloptLaser` | variable orpheline | 8C324DC8; cree par TBoss3VoloptP02_create_target_effects/create_aux_objects; effet additif |
| `8C27BE58` | `TObjVoloptBeam` | variable orpheline | 8C324E24; fille de TObjColli (objet; prefixe TObj); cree par 8C15345C; touche les joueurs (volopt_cage_shot_hit_players) |
| `8C27C304` | `TEffFreeze` | variable orpheline | 8C324FA4 entre TItemWpnKatana et TPhotonMylla; seul candidat (ctor 8C178634); charge les ressources de gel (freeze_effect_load_assets) |
| `8C27D504` | `TAdVmuSaveCheck` | rôle (inventé) | tache creee par game_mode_vmu_save_check_init (mode 27); verifie puis reecrit PSO______SYS (vmu_save_check_finish; vmu_save_file) |
| `8C27D69C` | `TEdgeEff` | variable orpheline | 8C325830 entre TObjEvtCollision et TShopItemListWindow; seul candidat (ctor 8C1888A4); effet de particules (rand; TParticleCtrl_create) cree par TObjVoloptPillar_run_task et 8C13B130 |
| `8C27DB38` | `TWeaponRandom` | variable orpheline | 8C325980 juste avant le pool de l’unite (8C325984); unite des tirages d’armes de boutique (shop_generate_weapon; shop_weapon_roll_special/attribute1/2) |
| `8C27DB90` | `bad_exception` | runtime MSL | runtime MSLRuntimeDC prouve: slots __dt__13bad_exceptionFv et what__13bad_exceptionCFv; fille de exception (8C27DBA0) |
| `8C27DBA0` | `exception` | runtime MSL | runtime MSLRuntimeDC prouve (runtime_lib.c): slots __dt__9exceptionFv et what__9exceptionCFv (’!bad_exception!!’ 8C325A90); racine de bad_exception et bad_alloc |
| `8C27DBB0` | `bad_alloc` | runtime MSL | runtime MSLRuntimeDC prouve: slots __dt__9bad_allocFv et what__9bad_allocCFv (’Allocation Failure’); fille de exception (8C27DBA0) |
| `8C27DBC0` | `TArmorRandom` | variable orpheline | 8C325B38 juste avant le pool de l’unite (8C325B3C); unite des tirages d’armures (shop_generate_armor_list/frames/shields/units) |
| `8C27DBDC` | `TObjEneDarkGunnerBeam` | variable orpheline | 8C325C24 entre TArmorRandom et TToolRandom comme DBDC entre DBC0 et DC20; ctor appele par 8C07A020 (code de TObjEneDarkGunner); fille de TObjColli; tir avec particules |
| `8C27DC20` | `TToolRandom` | variable orpheline | 8C325C48 juste avant le pool de l’unite (8C325C4C); unite des tirages d’outils (shop_generate_tool_list; shop_pick_random_tools; shop_generate_tech_disks) |
| `8C27DC3C` | `TWindowSubCustom` | variable orpheline | 8C325C68 apres TToolRandom; dernier candidat de la fenetre (ctor 8C190830); lie a TWindowSubCustomEquip/TWindowSubCustomSelect (palette) |
| `8C27DC90` | `TWindowSubStatus` | variable orpheline | 8C325CA8 juste apres TWindowSubMag; ctor cree un TWindowSubStatusDisp; ouvert par TWindowMainMenu_open/restore_after_submenu |
| `8C27DED4` | `TAdVMSelect` | variable orpheline | 8C3285C4 entre TAdTitle et TShopJudgmentItemWindow; seul candidat (ctor 8C19AC68); selection du lecteur VM (vmu_drive_select_*) |
| `8C27DF30` | `TJudgeItem` | variable orpheline | 8C3286E0 entre TShopKeepItemWindow et TObjQuestColBase; seul candidat (dtor 8C19D49C) dans les unites de l’expertise (TShopJudgmentItemWindow) |
| `8C27E190` | `TItemMagEditor` | variable orpheline | 8C328830; fille de TEditor (enter; update_editor; leave) comme TShieldEditor; l’autre candidat (8C27E17C) est une classe 2D hors TObject |
| `8C27EFD0` | `TObjNpcForce` | variable orpheline | 8C3295D8 entre TObjNpcARW00 et TObjNpcHFW00; seul candidat (ctor 8C1A4700); fille de TObjNpcBase |
| `8C27FB7C` | `TWindowSubOption` | variable orpheline | 8C32FA60 apres TWindowReturnCity; seul candidat (ctor 8C1A982C); options (option_window_create_menu/checkbox; option_window_apply_selection) |
| `8C27FC10` | `TObjEvtPlayer` | variable orpheline | 8C330894 (EvtPlayer puis EvtPlayerCol); run_task lit la chaine ’TObjEvtPlayer’ (pool de l’unite); objet d’evenement qui cree le chargeur vt8C27FBF4 quand le joueur approche |
| `8C27FC54` | `TObjEvtPlayerCol` | variable orpheline | 8C3308EC; fille de TObjColli; ne fait que poser/oter des drapeaux de collision (entity_set/clear_collision_flags) + editor_apply_params; derniere classe de la fenetre comme la derniere variable |
| `8C280CA4` | `TWindowChatSymbolCtrl` | variable orpheline | 8C334080 entre TOMonitorMachine01 et TOLightMachine01; seul candidat (ctor 8C1C03F8); chat symbole (symbol_chat_get_saved_entry; TWindowChat_open_input_mode) |
| `8C2810A4` | `TObjCityElevator` | variable orpheline | 8C3343B0 (Elevator puis TAdVMPlayer); fille de TObjBase; objet de la ville (city_common_get_object); 1re des 2 classes de la fenetre |
| `8C2810E4` | `TAdVMPlayer` | variable orpheline | 8C3343C8; ’TAdVMPlayer’ est la 1re chaine du pool de l’unite (8C3343FC); apercu du personnage charge du VM (chara_preview_model_init; vmu_begin_load_system_file) |
| `8C281D5C` | `TAdStartMenu` | rôle (inventé) | ecran frontal 3 (8C1CC4D4); menu de demarrage NEW GAME / DRESSING ROOM (start_menu_run; start_menu_handle_overwrite_confirm; game_mode_10_init) |
| `8C2828CC` | `TItemEffPlayerPart` | variable orpheline | 8C3369A0 juste avant celle de TItemEffEquip (8C3369A4); construite en ligne par TItemEffEquip_ctor (8C1DE238); fille de TObjColli placee sur le joueur (get_effect_pos -> get_player_by_id) |
| `8C28325C` | `TOContainerAncientItem` | variable orpheline | 8C3370D0 avant TOContainerAncientItemCommon; fille de TObjContainerBase (open; draw); l’autre candidat 8C2829B8 est l’ecran de mot de passe |
| `8C28344C` | `TLogo` | variable orpheline | 8C337AE0 apres TAdSoniclogo; game_mode_logo_init (8C1E69D0) suit ses methodes dans la meme unite et la construit en ligne (vtable installee en 8C1E6A92); l’autre candidat 8C283468 est l’ecran de numero de serie |
| `8C283468` | `TAdSerialEntry` | rôle (inventé) | ecran frontal 10 (8C1CC4D4); saisie du numero de serie et de la cle d’acces (serial_entry_screen_*; TAdHunLicence_goto_serial_entry) |
| `8C28375C` | `TWindowDD_WS_Func` | variable orpheline | 8C3419A0 entre TWindowDD et TWindowDD_WS_ScrollBar; seul candidat (ctor 8C2154B4); fille de TWindowBase dans l’unite TWindowDD |
| `8C283858` | `TAdLoginPassword` | rôle (inventé) | ecran frontal 9 (8C1CC4D4); menu ’Log in password’ (login_password_menu_create_8C218B10; language_text[23][1]) prerempli par net_config_get_password; saisie TKeyBoardControl |
| `8C283B84` | `TWindowCondition` | variable orpheline | 8C342180 entre TWindowTimer et TWindowSubQuestBoard; seul candidat (ctor 8C21E5DC); fille de TWindowBase |
| `8C283DDC` | `TAdEndPlayer` | variable orpheline | 8C342984 entre TObjWarpBoss03 et TItemDownLoad; seul candidat (ctor 8C220C0C); cree par vt8C27349C qui cree aussi TAdRicoRingCtrl (famille TAd* de la fin) |
| `8C284370` | `TAdRicoRingCtrl` | variable orpheline | 8C343D6C juste apres TAdRicoRing; ctor 8C22CA04 cree deux TAdRicoRing (controleur) |
| `8C284424` | `TAdQuestVM` | variable orpheline | 8C3458F0 apres TWindowDeposit; cree par TQuestVmDownLoadServer; choix du lecteur VM des quetes (vm_quest_drive_select_*) |
| `8C284440` | `TAdGuildCardSave` | rôle (inventé) | ecran frontal 18 (8C1CC4D4); ecrit le fichier de cartes de guilde sur le VM (vmu_save_guild_card_file_v2; ’PSO______GCD’) |
| `8C2844BC` | `TFontSmallLobby` | variable orpheline | 8C345EE8; fille de TFontSmallHelp (seule TFontSmall* de la fenetre); affiche le titre colore du joueur (cmode_get_title_color_argb) |
| `8C284510` | `TAdIspSelect` | rôle (inventé) | ecran frontal 14 (8C1CC4D4); choix de la configuration du fournisseur (isp_config_select_entry; isp_config_get_phone_number/user_name) |
| `8C28CD74` | `TPlayerSonar` | variable orpheline | 8C34CE80 entre TOKeyCol et TObjDFEndMove; seul candidat; run_task joue un son dont la hauteur suit la distance au joueur (vec3_dist_sq_xz; snd_set_se_pitch): sonar |
| `8C28D0E8` | `TAdSerialRegister` | rôle (inventé) | ecran frontal 16 (8C1CC4D4); enregistrement du numero de serie (serial_register_screen_*; TAdPSOPlay/TAdHunLicence_goto_serial_register) |
| `8C28D294` | `TAdGuildCardLoad` | rôle (inventé) | ecran frontal 19 de frontend_screen_create_requested (8C1CC4D4); ctor lance vmu_begin_load_guild_card_file (PSO______2GC/GCD); run_task enchaine sur TAdPSOConv |

## Impasses

Variables orphelines non attribuées (21 sur 94) :

- **Deux candidates ou plus, rôle muet** :
  - `TTecCtrl` (8C3107EC) : vt8C271314 (base `TEffect` des projectiles de technique, ctors
    8C0AD7C0/8C0AD9C4) ou vt8C271338 (jamais construite ; son `render` affiche le nom de la
    technique et POWER/SPEED/SCOPE/USE_TP/CH_SPD). Les deux lisent le pool 8C310A0C.
  - `TObjEneRe2Flower_EffCurse` / `EffPreExpl` (8C2FF2B0/B4) : 4 variables pour 3 classes mortes.
    E0E8 = `EffSmoke` et E0CC = `EffCurse2` dans les deux ordres compatibles ; vt8C26E104
    (sphère qui grossit puis tient 20 images) reste `EffCurse` ou `EffPreExpl`.
  - `TBoss2BoneMask` / `TBoss2BreakParts_Shell` (8C324D20/24) : vt8C27BE04 (base), vt8C27BDE8
    (créée par `TBoss2Joint_v109`), vt8C27BDCC (créée par `TBoss2DeRolLe_run_task`), vt8C27BDB0
    (morte). L'ordre et les rôles se contredisent.
  - `TSearchItemPutPos` (8C3234C8) : la base des tâches de largage vt8C27B6AC ou une de ses trois
    filles ; aucune n'est tranchée.
  - `TBattleParamCtrl` (8C325050) : les candidates vt8C27C4CC/vt8C27C4B0 sont de petits objets
    d'état créés par Volopt (8C139978), sans rapport visible.
  - `TSetEvtScriptCore` (8C3254F8) : vt8C27D598 (particules à la mort de De Rol Le) ou vt8C27D5D0
    (`run_task` de 22 octets).
  - `TObjHotEyeLine` (8C347938) : vt8C2881A0, vt8C288184, vt8C288168 (combat, lumière) ; rôle
    inconnu.
- **Une candidate, un seul indice** : `TSGCtrl` (8C328910 ; vt8C27E220 a `run_task` et `render`
  vides).
- **Sans classe dans la fenêtre** : `TFileServer`, `TObjWarp`, `TFileLoading`, `TItemTableCtrl`,
  `TItemCondition`, `TGStream`, `TQuestListOnline`, `TItemEnemyExplosion`, `TItemEffExplosion`,
  `TBinModel` (classe hors `TObject` probable), `TCMPeri` (après `TObjCMName`).
- **Pas des classes** : `TL_SU`, `TL_00`…`TL_07`, `TL_PARTICLE` (noms des listes de tâches de
  `TMainTask`), `TECHNIC`, `TECHNIQUE_*`.

Rôles clairs mais non nommés (le nom serait inventé sans second indice, ou ambigu) :

- deux écrans de mot de passe (vt8C2829B8 « Login password », vt8C283858 nommé
  `TAdLoginPassword`) : la différence de rôle entre les deux n'est pas établie pour le premier ;
- l'écran titre vt8C273528 (`game_mode_title_init`, textures `s256_1st_title01..08`) : risque de
  confusion avec `TAdTitle` et `TAdTitleMenu` ;
- les comportements de caméra (base vt8C270F84, 9 entrées de la table 8C30ED54) ;
- les particules émises par `TParticleCtrl` (base vt8C271234, filles 2711FC/271218/271250) ;
- les 9 filles de `TItemTimerEvent` (8C283E88…8C283FA8) ;
- la tâche vt8C26C748 qui vide chaque image les listes de lumières (8C428DFC, 8C42937C).

Les 177 vtables restantes sont en majorité des petites tâches `TObject` sans chaîne ni rôle
nommé, des écrans de la création de personnage qui passent leur texte en r5 (vt8C2833E4,
vt8C283508, vt8C28C938, docs/41) et 7 vtables orphelines du SDK.

## Auto-contrôle

20 lignes tirées au hasard (`random.seed(2026)`, `random.sample` sur les 100 lignes), relues
contre le code :

| vtable | classe | relecture | verdict |
|---|---|---|---|
| 8C26D0C0 | `TEditorCtrl` | dtor 8C03D5C4 vide la liste des 16 éditeurs (8C473788) et remet le mode édition à 0 ; `editor_list_add` suit | ✔ |
| 8C273480 | `TAdOpeningMovie` | ctor lit `pso_op3600.sfd`, appelé par `game_mode_opening_movie_init` | ✔ |
| 8C27DB38 | `TWeaponRandom` | unité `shop_generate_weapon`, `shop_weapon_roll_*` ; variable avant le pool | ✔ |
| 8C27DB90 | `bad_exception` | slots `__dt__13bad_exceptionFv`, `what__13bad_exceptionCFv` | ✔ |
| 8C2810E4 | `TAdVMPlayer` | « TAdVMPlayer » 1re chaîne du pool 8C3343FC ; aperçu du personnage du VM | ✔ |
| 8C26CE68 | `TEffLevelUp` | seul créateur appelé par `player_show_level_up` ; particules liées au joueur | ✔ |
| 8C270CC4 | `TObjCMAssignMenu` | 1er sous-menu de 8C098750 ; nom tenu par l'ordre, rôle non lu directement | ≈ |
| 8C27EFD0 | `TObjNpcForce` | fille de `TObjNpcBase`, parent de `TObjNpcHFW00`/`HFW01` | ✔ |
| 8C27FC54 | `TObjEvtPlayerCol` | fille de `TObjColli`, ne fait que poser/ôter les drapeaux de collision | ✔ |
| 8C27DC3C | `TWindowSubCustom` | ctor crée `TWindowSubCustomEquip` ; ouvert par `TWindowMainMenu_handle_confirm` | ✔ |
| 8C27A154 | `TObjWarpAncient` | variable 8C321C54 juste avant le pool 8C321C60 des `T…WarpAncient` | ✔ |
| 8C27DED4 | `TAdVMSelect` | `vmu_drive_select_*` | ✔ |
| 8C27DC20 | `TToolRandom` | unité `shop_generate_tool_list`, `shop_pick_random_tools` | ✔ |
| 8C284424 | `TAdQuestVM` | créé par `TQuestVmDownLoadServer` ; `vm_quest_drive_select_*` | ✔ |
| 8C28D294 | `TAdGuildCardLoad` | écran 19 ; ctor lance `vmu_begin_load_guild_card_file` | ✔ |
| 8C28D0E8 | `TAdSerialRegister` | écran 16 ; `serial_register_screen_*` | ✔ |
| 8C27D504 | `TAdVmuSaveCheck` | tâche de `game_mode_vmu_save_check_init` ; `vmu_save_file` | ✔ |
| 8C284510 | `TAdIspSelect` | écran 14 ; `isp_config_select_entry`, numéro et nom d'utilisateur | ✔ |
| 8C27E190 | `TItemMagEditor` | fille de `TEditor` (`enter`/`leave` poussent la caméra), éditeur vide | ✔ |
| 8C27B038 | `TBoss2Mine1` | 1re fille de `TBoss2Mine`, comme la 1re variable | ✔ |

Résultat : **19/20** confirmés par le code, 1 cohérent mais tenu par l'ordre seul
(`TObjCMAssignMenu`). Objectif ≥ 18/20 atteint.

## Fichiers

- `symbols/analysis-classes.csv` (nouveau, 100 lignes) ;
- `tools/class_hierarchy.py` (lecture du fichier, statistique « noms par analyse ») ;
- `tools/pso_gc_match.py` (la hiérarchie gagne sur l'étiquette des dumps) ;
- `tools/name_functions.py` (préfixe de classe des noms d'analyse ; garde des fabriques) ;
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` (régénérés) ;
- docs/45 : P4.21 (classe jamais construite), P4.22 (variables de nom orphelines).
