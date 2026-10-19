# 82 — Classes, noms structurels et `this` typé, 4 (phase 18, US3)

_2026-10-19. Chantier US3 de `specs/017-editors-classes-sdk-fields/` (SC-003). Copie Ghidra de
mesure : `build/ghidra-p18-3`._

Suite de [71](71-classes-slots-3.md) et de [75](75-open-points.md) §7. Mêmes règles qu'en
[42](42-slot-names.md) et [46](46-class-names.md) : deux indices indépendants au moins, nom
inventé marqué « nom de role; invente », pas de collision, pas de nom en cas de doute.

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Vtables anonymes (`unnamed` + `orphan`) | 30 | **20** (−10) | ≥ 10 nommées |
| Vtables nommées (`class-hierarchy.csv`) | 1 117 | **1 127** (98,3 %) | — |
| Noms structurels (`Classe_vNN`, `vt8C…_`) | 104 (export) | **70** (copie) | < 80 |
| Lignes de `symbols/analysis-classes.csv` | 244 | **254** (+10) | — |
| `match_units.py --check` | 0 | **0** | 0 |
| Auto-contrôle (20, graine 2026) | — | **20/20** | ≥ 18/20 |

- **Mesure** : `ApplyHierarchy.java` (33 noms), `ApplyMethodNames.java` (3), puis
  `ExportFunctions.java` vers le scratchpad. 34 noms structurels disparaissent ; les 70 restants
  sont les impasses de [71] et [75] (liste plus bas).
- **`class_hierarchy.py --validate`** : 0 cycle, 0 violation de slots, 0 objet des dumps non
  conforme ; accord phase 1 inchangé (142/148 ; 144/148 à l'exécution).
- **Déterminisme** : deux exécutions de `class_hierarchy.py` puis de `pso_gc_match.py` donnent
  des fichiers identiques (`cmp`). Aucun nom en double dans `method-names.csv` (4 190 lignes).
- Aucun outil modifié. `classes.h`, `class-fields.csv` et `field-names.csv` ne sont pas régénérés
  ici (US4).

## 1. Classes nommées (10)

Les indices complets sont dans la colonne `note` de `symbols/analysis-classes.csv` (préfixe
« phase 18 »). Tous les noms sont des noms de rôle inventés.

| vtable | Classe | Fonctions | Indices principaux |
|---|---|---:|---|
| 8C28D304 | `TAdFlashRegClear` | 4 | écran frontal 0x15 de `frontend_screen_create_requested` (style `TAd*` des écrans 0..0x17) ; `run_task` : 30 images, `flash_reg_clear` (0x20 octets à 0xFF puis `flash_reg_write`), 60 images, retour à `TAdTitleMenu`. Proposé par [79] (`TFlashClearScreen`) |
| 8C28D358 | `TAdPasswordEntry` | 4 | écran 0x16 ; message `language_text[0x22][0]` (« You must register a password… PASSWORD ISSUE from WEBSITE » dans les dumps), menu `[0x22][1]` (« Please input passord. »), `TKeyBoardControl` de 16 caractères, table d'états 8C34D738. Proposé par [79] |
| 8C282894 | `TAdIspNotFound` | 4 | écran 6 ; atteint par `TAdOnlineFeeNotice` quand `isp_config_any_enabled() == 0` ; message `language_text[0x15][1]` (« ISP Information Not Found ») ; invite clignotante |
| 8C2829B8 | `TAdIspPassword` | 4 | écran 8, atteint depuis `TAdLoginPassword` (ISAO NET, `[0x17]`) ; menu `[0x16][1]` (le message `[0x16][0]` demande le mot de passe du fournisseur) ; le texte saisi va dans `s_password_8c472ce9`, que `ppp_dial_isp_number` passe à `AvepppOpen` ; `render` affiche des `*` |
| 8C2845C4 | `TLobbyBall` | 4 | balle du lobby (fille de `TObjAction`) créée par `TAreaClock_run_task` ; `lobby_ball_check_goal` (message `C4Goal`, `send_gogo_ball_6x79`), `collide_move_slide`, ombre ; modèle `biri_ball.bml` |
| 8C284570 | `TLobbyGoal` | 5 | quatre buts créés avec la balle aux quatre points que `lobby_ball_check_goal` compare à la balle (bits 1/2/0x10/0x20 de 8C527F30, scores +1 ou +3) ; textures `fd_obj804_gorl03` ; deux battants qui s'ouvrent |
| 8C28458C | `TLobbyGoalRocket` | 3 | créé par le but au premier but marqué ; texture `rokeorange_churoke` ou `rokeblue_pso_churoke` selon l'équipe ; monte en tournant (y += t² × 0,001) avec des particules |
| 8C26E4B0 | `TBoss1DragonDamage` | 3 | fille de `TObjEneDD_Damage` créée par le seul `TBoss1Dragon_ctor` (`attack_collider` +0x73C, détruit par son dtor) ; utilisée par `TBoss1Dragon_attack_collider_hit2` ; sœur de `TBoss1DragonEffTail` |
| 8C26CEA0 | `TPlayerParticleEffect` | 1 | base de `TRevivableEffect` : id du joueur +0x20 (0xFFFF) et `TParticleCtrl` +0x24 ; le dtor valide la particule par son nom puis la détruit |
| 8C26C9FC | `TDebugLogWindow` | 2 | `render` : 8 lignes de 0x80 caractères lues en anneau (+0x4A0 & 7) et écrites en blanc ; même unité que `TDebugListWindow` et `TDebugSelectWindow` ; classe jamais construite (P4.21) |

Les textes de `language_text` ont été lus dans un dump (`inv-T0.bin`, version française :
`*(*(language_text + 4 i) + 4 j)`). Le jeu américain affiche les mêmes rôles en anglais.

Remarques :

- vt8C28D358 n'est pas `TTeamName` (variable orpheline 8C34D6A0) : contre-exemple de P4.22
  ([55]). Le mot de passe saisi n'est jamais rangé (`password_entry_confirm` le libère) ;
  l'indice 0x16, comme 0x15, n'est écrit par aucun code : deux écrans morts.
- `TAdLoginPassword` et `TAdIspPassword` se court-circuitent : chaque constructeur appelle aussitôt
  `frontend_screen_goto_*` de l'écran suivant. Le rôle vient du corps de `run_task`, pas du flot.
- 8C2845C4 portait à l'exécution le nom `TObjMotion` (ancêtre) : pas de variable de nom propre.
  Aucune chaîne de classe près des ressources du lobby (8C3465A8..8C3466AA).

### Unités renommées

Deux unités prouvées portent ces vtables. Seule l'annotation change (fichier non renommé) :

| Fichier | `@unit` avant | `@unit` après |
|---|---|---|
| `tests/mwshc/units/vt8C28D304.cpp` | `vt8C28D304` | `TAdFlashRegClear` |
| `tests/mwshc/units/vt8C28D358.cpp` | `vt8C28D358` | `TAdPasswordEntry` |

`match_units.py --check` rend 0 : les deux déclarations sont résolues par leurs `@addr`
(`complete -> vt8C28D304`, `-> vt8C28D358`) tant que `translation-units.csv` n'est pas régénéré ;
après `translation_units.py`, le nom de l'unité suit l'annotation. Les symboles du source
(`__ct__10vt8C28D358`…) ne changent pas.

## 2. Impasses (20 vtables, 70 noms structurels)

- **Classes jamais construites, corps vides ou triviaux** (dtor seul, P4.21) : vt8C270734,
  vt8C2715AC (lumière de proximité), vt8C271600, vt8C27B63C, vt8C27B658, vt8C27D520,
  vt8C27DC74 (unité des vibrations, `run_task` et `render` vides), vt8C2883EC (déplace une
  cible par les gâchettes : outil de débogage, rôle trop vague), vt8C288184 (compte des victimes
  par image en bataille, affichage `njPrintD`) et vt8C288168 (lumière d'un joueur pendant 300
  images, créée par la précédente seulement).
- **vt8C26E104** : entre `TObjEneRe2Flower_Bomb` et `TObjEneRe2Flower_EffSmoke` ; sphère qui
  grandit puis disparaît après 20 images. Deux variables orphelines possibles (`EffCurse`,
  `EffPreExpl`) : non tranché.
- **De Rol Le** (vt8C27BE04, vt8C27BDE8, vt8C27BDCC, vt8C27BDB0) : inchangé depuis [71].
- **vt8C2823C4** (partie de fenêtre de type 11) : rangée d'au moins 10 cases de 16 × 16 ; le
  compteur +0x10 est écrit hors de la classe ; écrivain non trouvé.
- **vt8C28CDAC** : `TObjDFEndMove` reste `speculative` (variable orpheline seule ; le ctor écrit
  `TObjHexLine`) ; ses deux méthodes gardent `vt8C28CDAC_`. Son `run_task` envoie la
  sous-commande 0x92 selon les gâchettes : rôle de débogage, pas de second indice du nom.
- **Orphelines** 8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20 : zone SDK ou données.
- **Slots `_vNN`** (23 noms) : ceux de [71] (`TObjAction` 21/75/77/79, `TObjPlayer` 75/79/86,
  Canadin 115/116, `TCameraMode*` 8/11, `TItem` 24…). Rien de nouveau.

## 3. `this` non typé des méthodes de `TMaterialFade*`

**Constat ([76] §4).** Les méthodes de `TMaterialFade` et de ses quatre filles prennent
`void *this`. Ce n'est pas propre à cette famille : **96 signatures sur 97** des 27 classes hors de
la famille `TObject` sont dans ce cas (`TWindowPart` et ses 12 filles, `TMaterialFade*`,
`TDebugEditHex/Int/Float`, `TPvrWaveTexture`, `TItemAfsReader` et ses 2 filles, `exception`,
`bad_alloc`, `bad_exception`), ainsi que la partie anonyme vt8C2823C4.

**Cause (règle générale).** La chaîne est :

1. `tools/class_layouts.py` ne calcule de disposition que pour la famille `TObject` :
   `is_tobject()` filtre `method_owners()`, `compute_fields()`, `topo_order()` et la passe des
   dumps ; l'attribution des accès écarte aussi tout ce qui est sous +0x20 (« en-tête TObject »).
   Les 27 classes n'ont donc **aucune ligne** dans `class-fields.csv` ni de structure dans
   `classes.h`.
2. `tools/signatures/pointers.py` ne connaît que les classes de `classes.h` (`self.classes`) : un
   `this` dont la classe n'y est pas reste `void *`. `proof_signatures.py` / `gen_types.py`
   gardent ce type (les sources de preuve déclarent d'ailleurs la racine `vt8C275348`, inconnue
   des en-têtes).
3. `ApplyTypes.java` (et l'étape `this_only.py`) ne fait que reprendre ces signatures.

Ni `ApplyTypes`, ni `this_only.py`, ni la propagation par slot ne sont en cause.

**Correction proposée (non faite : outil et sorties d'US4).** Dans `class_layouts.py` :

- traiter aussi les familles des racines hors `TObject` (`class_hierarchy.py` donne déjà le
  décalage du vptr : +0x0 ×3, +0x4 ×13, +0x8 ×3, +0x14 ×8, +0x20 ×1 ; P4.14) ;
- base de ces familles = 0 octet, vptr `void **vtable` à son décalage (+0x14 pour
  `TMaterialFade`, +0x4 pour `TWindowPart`), les données avant le vptr appartenant à la racine ;
- n'appliquer la règle « en-tête TObject » (accès < 0x20 écartés) qu'à la famille `TObject` ;
- tailles : `TMaterialFade` n'est jamais alloué seul (membre de 20 ennemis, +0x404 dans
  `TObjEneMe3Shinowa`…) : structure ouverte, bornée par les accès ;
- puis `class_layouts.py`, `gen_types.py` et une passe complète (`pointers.py` lit le
  `classes.h` de la passe précédente).

Effet attendu : un layout pour 27 classes et `this` typé sur environ 96 méthodes (accès
`this->speed` au lieu de `*(float *)((int)this + 0x10)`).

## 4. Auto-contrôle (graine 2026)

`random.Random(2026).sample` : 20 des 34 fonctions renommées. Chaque élément est relu dans
l'export C (`build/decomp`) ; pour les destructeurs, l'installation de la vtable et l'appel du
destructeur parent.

| Fonction | Nouveau nom | Relecture | Verdict |
|---|---|---|---|
| 8C1DDDF8 | `TAdIspNotFound_dtor` | vt8C282894 posée ; `TObject_dtor`, `heap_free` | ✔ |
| 8C2426C4 | `TLobbyGoalRocket_render` | texture churoke orange ou bleue selon +0x54 | ✔ |
| 8C1DDC98 | `TAdIspNotFound_ctor` | `language_text[0x15][1]` ; SE 0x50006 | ✔ |
| 8C26AF48 | `TAdFlashRegClear_run_task` | 30 images, `flash_reg_clear`, 60 images | ✔ |
| 8C26B9BC | `TAdPasswordEntry_render` | corps vide (slot 2 de la classe) | ✔ |
| 8C26B7E4 | `TAdPasswordEntry_ctor` | `TAdBack`, `TAdTitle`, `language_text[34][0]` | ✔ |
| 8C2424E4 | `TLobbyGoalRocket_run_task` | bits de but, SE, montée, particules | ✔ |
| 8C26AEE4 | `TAdFlashRegClear_dtor` | vt8C28D304 ; tâches +0x28/+0x2C détruites | ✔ |
| 8C24154C | `TLobbyBall_render` | objet +0x38 de `biri_ball.bml`, `lobby_ball_draw_shadow` | ✔ |
| 8C1E4188 | `TAdIspPassword_render` | texte saisi masqué par des `*` | ✔ |
| 8C242488 | `TLobbyGoalRocket_dtor` | vt8C28458C ; `TObject_dtor` | ✔ |
| 8C242C2C | `TLobbyGoal_render` | `fd_obj804_gorl03`, deux battants ±angle | ✔ |
| 8C240EEC | `TLobbyBall_dtor` | vt8C2845C4 ; `TObjAction_dtor` | ✔ |
| 8C242828 | `TLobbyGoal_dtor` | vt8C284570 ; `TObject_dtor` | ✔ |
| 8C240D7C | `TLobbyBall_ctor` | `TObjAction_ctor`, sphère, bits de but remis à 0 | ✔ |
| 8C26AFD8 | `TAdFlashRegClear_render` | corps vide | ✔ |
| 8C032FDC | `TDebugLogWindow_render` | anneau de 8 lignes | ✔ |
| 8C03B8B8 | `TPlayerParticleEffect_dtor` | `particle_ctrl_ref_validate` puis destruction | ✔ |
| 8C065544 | `TBoss1DragonDamage_dtor` | vt8C26E4B0 ; `TObjEneDD_Damage_dtor` | ✔ |
| 8C0655B4 | `TBoss1DragonDamage_hit_target_spheres` | slot 16 : sphère 0x8000000 puis slot 25 de la cible | ✔ |

Résultat : **20/20**. Biais : 9 éléments sont des destructeurs ou des corps vides, nommés par leur
seule classe ; le nom de classe est relu, pas le rôle de la méthode.

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P4.14 | lecture Ghidra : `void *this` des 27 classes hors famille `TObject` (cause : `class_layouts.py`) | observé (96/97 signatures) |
| P4.21 | cas `TDebugLogWindow` (8C26C9FC) ; liste des classes jamais construites restées anonymes | observé |

## Points à vérifier par l'agent principal

- Régénérer `translation-units.csv` (`translation_units.py`) : les unités `vt8C28D304` et
  `vt8C28D358` prennent les noms `TAdFlashRegClear` et `TAdPasswordEntry`.
- Les dix classes renommées sont dans `classes.h` sous leur ancien nom (`vt8C28D304`…) :
  `pointers.py` ne les utilise pas pendant la passe du renommage (structure « périmée ») ; il faut
  une passe de plus pour le point fixe (comme en [71]).
- Trois talons `FUN_` de [74] peuvent maintenant être nommés par leur classe : 8C26AE94
  (`TAdFlashRegClear`), 8C26B7DC et 8C26B7E0 (`TAdPasswordEntry`). Les noms
  `frontend_screen_goto_vt8C282894` / `_vt8C2829B8` (`analysis-names.csv`) peuvent suivre
  (`frontend_screen_goto_ad_isp_not_found`…). Hors chantier.
- `this` des classes hors `TObject` : correction de `class_layouts.py` décrite au §3 (US4 ou
  agent principal).
- `tests/mwshc/units/vt8C26CE84.cpp` (`TRevivableEffect`, nommé en phase antérieure) garde
  `@unit vt8C26CE84` : non touché (vtable hors de ce lot).
- Le dépôt montre des modifications de `class-fields.csv`, `field-names.csv`,
  `analysis-fields.csv` et `classes.h` : elles viennent d'US4, pas de ce chantier.
- La copie `build/ghidra-p18-3` porte les nouveaux noms (mesure). Aucun commit, pas de
  `git stash`, aucun téléchargement.

## Fichiers

- `symbols/analysis-classes.csv` : 10 lignes ajoutées.
- `symbols/class-hierarchy.csv`, `symbols/method-names.csv` : régénérés.
- `tests/mwshc/units/vt8C28D304.cpp`, `tests/mwshc/units/vt8C28D358.cpp` : annotation `@unit`.
- `docs/45-codegen-patterns.md` : ajouts à P4.14 et P4.21.
- `docs/82-classes-slots-4.md` : ce document.
