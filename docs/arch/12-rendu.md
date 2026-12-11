# 12 — Rendu : Ninja, Kamui, caméra, textures, FPSCR

_Phase 138, lot 1. Suite de [10-moteur](10-moteur.md). Rédigé le 2026-12-11._

## 1. Rôle et schéma d'appel

Le jeu dessine avec **Ninja** (bibliothèque graphique du kit Katana, pile de matrices, modèles
« Chunk » `njCnk*`), posé sur **Kamui** (pilote du PowerVR, `km*`). Il n'y a pas de liste de rendu
propre au jeu : chaque tâche dessine elle-même dans son slot 2 (`render`), pendant
`TMainTask_render`, dans l'ordre de l'arbre (§[10-moteur](10-moteur.md) 4.4). Ninja envoie les
polygones au PowerVR ; la fin de rendu déclenche le rappel EOR ; la trame se termine par
`njWaitVSync`.

```text
game_system_init (une fois) : system_init → njInitSystem(mode vidéo, 0, 2)
  njInitTextureBuffer / njInitVertexBuffer / njInit3D / njInitShape / njInitMatrix / njInitTexture
  njSetVSyncFunction(vsync_callback) ; njSetEORFunction(eor_callback_run_tasks)
  njControl3D(8), njClipZ(-50, -10000), njSetCheapShadowMode(0x60), njUserClipping

Par trame (fonction de trame du mode) :
  TMainTask_run_task
    └─ tl_01 : TCameraCtrl_run_task (8C0A19F8)
         ├─ TCameraCtrl_apply_requested_mode, camera_cycle_target_player
         ├─ TCameraCtrl_update_behaviour → mode de caméra → TCameraModeBase_apply_view (8C0A1084)
         │     njTranslateCameraPosition / njPointCameraInterest / njSetCamera(game_camera)
         └─ camera_get_view_matrix(game_camera, camera_view_matrix)
  TMainTask_render → render_nodes : pour chaque tâche sans DISALLOW_RENDER, slot 2
    ├─ tl_00 : fondus (TScreenFade*), films
    ├─ tl_02 : TScene_render (sections de carte), lumières (TLight*), TFogCtrl
    ├─ tl_03..tl_06 : joueurs, ennemis, objets : njPushMatrixEx ; njTranslate ; njRotate* ;
    │                 njSetTexture ; njCnkSimpleDrawObject / njCnkEasyDrawObject ; njPopMatrixEx
    ├─ tl_07 : effets ; tl_particle : sprites (njDrawTexture / njSetQuadTexture)
  njWaitVSync
Interruption de fin de rendu : eor_task_root → TFogCtrl_EOR_run_task, TNECFontEORFunction_run_task
```

## 2. Initialisation

Lu dans `tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` (**prouvé**) et
`build/src/game/units/TScene.c` :

| Appel | Paramètres | Tampon |
|---|---|---|
| 8C38C84A `njInitSystem` (dans `system_init`) | mode 0x31 (VGA), 0x2007A ou 0x38 selon 8C37ED26 `syCblCheck` ; `0, 2` | — |
| 8C38F660 `njInitTextureBuffer` | 0x40000 | 8C42D660 `nj_texture_buffer` |
| 8C38D116 `njInitVertexBuffer` | `-4, 0, 0x2C000, 0, 0x7000` | interne |
| 8C398FF0 `njInit3D` | `nj_texture_buffer`, 0x1000 | partage le tampon de textures |
| 8C3974D2 `njInitShape` | — | 8C42D670 `nj_shape_buffer` (0x6000) |
| 8C391484 `njInitMatrix` | 0x80 matrices | 8C42D614 `nj_matrix_stack` (0x2000) |
| 8C38F676 `njInitTexture` | 0x400 entrées | 8C4603E4 `game_tex_memlist` |
| 8C38B3E8 `njSetAspect` | 1:0.85 ou 1:0.9061 (câble 2) | — |
| 8C399020 `njControl3D` | 8 | — |
| 8C3CD6B0 `njClipZ` | -50, -10000 | — |
| 8C38DB9A `njUserClipping` | 0, {0, 0, 20, 15} (8C2EEE54) | — |

`nj_texture_buffer` sert aussi de tampon de lecture de `manatee.drv` dans `snd_system_init`
(**prouvé**, `tests/mwshc/units/unit_8C05F9CC.cpp`) : il est réutilisé avant `njInit3D`.

8C01C2C8 `display_test_enter_video_mode` et 8C01C380 `display_test_leave_video_mode` basculent le
mode vidéo à chaud : trois VSync, `njStopDisplay`, `njReleaseTextureAll`, `njExitPrint`,
`njChangeSystem`, `njInitVertexBuffer`, `njInitPrint`, trois VSync (**prouvé**, même fichier).

## 3. Caméra

**Prouvé** pour `TCameraCtrl_run_task`, `TCameraModeBase_apply_view` et
`TCameraCtrl_update_behaviour` (`tests/mwshc/units/TCameraCtrl.cpp`, 48 fonctions sur 53).

| Adresse et nom | Rôle |
|---|---|
| 8C0A17AC `TCameraCtrl_ctor` | contrôleur de caméra (0xF8 octets), écrit 8C47F980 `camera_ctrl` ; créé sous `tl_01` par 10 init de modes |
| 8C0A2FD8 `TCameraCtrl_create` | `heap_alloc(obj_heap, 0xF8)` puis ctor sous `tl_01` |
| 8C0A19F8 `TCameraCtrl_run_task` | slot 1 : mode demandé, cible, comportement, puis `camera_get_view_matrix` |
| 8C0A1B74 `TCameraCtrl_apply_requested_mode` | `camera_activate_mode(requested_mode + 6)` (+0x20) |
| 8C0A1C0C `TCameraCtrl_update_behaviour` | appelle le comportement courant |
| 8C0A1084 `TCameraModeBase_apply_view` | œil et cible → angles ; `njTranslateCameraPosition`, `njPointCameraInterest`, `njSetCamera(game_camera)` ; si 8C47FAD0 `camera_flags` & 0x200 : `njSetScreen(8C47FAD4 camera_screen)` et clip utilisateur |
| 8C0A1DDC `camera_activate_mode_and_snap` | change de mode et recopie œil et cible |
| 8C0A1D54 `TCameraCtrl_update_quake` | secousse (+0x6C..+0x74) |
| 8C042290 `camera_get_view_matrix` | matrice de vue → 8C47FB2C `camera_view_matrix` |
| 8C0A3010 `camera_load_view_matrix` | `njSetMatrix(0, camera_view_matrix)` ; un seul appelant (`enemy_load_camera_view_matrix`) |
| 8C0A1F5C `camera_system_init` | remet les drapeaux et l'écran ; table de modules 8C31D7B0 |

Champs de `TCameraCtrl` (`symbols/class-fields.csv`) : `requested_mode` +0x20, œil `eye_x..z`
+0x90..+0x98 (certain), cible `look_x..z` +0x9C..+0xA4 (certain), angle de vue Y +0xAC (lu par
`pad_update_states` et `snd_update_frame`), œil voulu +0xB8..+0xC0, cible voulue +0xC4..+0xCC.
8C47F984 `game_camera` : `NJS_CAMERA` de 0x40 octets (probable).

## 4. Rendu de la carte, lumières, brouillard

| Adresse et nom | Rôle | Niveau |
|---|---|---|
| 8C0316EC `TScene_render` | si 8C45C918 `scene_render_enabled` = 1 : visibilité puis dessin des sections ; seulement en séquence 15 (hors ligne) ou 16 (en ligne) ; variante LOD dans les zones 1 et 2 en ligne | **prouvé** (`tests/mwshc/units/vt8C26C9D0.cpp`) |
| 8C031C98 `TScene_update_section_visibility` | distance et cône de vue de la caméra par section | probable |
| 8C031790 `TScene_draw_sections` | sections visibles (drapeau +0x38 & 0x1000) : objets directs, statiques, animés | probable |
| 8C01476C `TLightNinja_render` | lumières Ninja (classes `TLight*` sous `tl_02`) | probable |
| 8C1219A8 `fog_system_create` | `TFogCtrl` sous `tl_02` | probable |
| 8C121E54 `TFogCtrl_render` | rendu du brouillard (vide ou court ; famille prouvée) | **prouvé** (`tests/mwshc/families_p9.cpp`) |
| 8C1229E4 `TFogCtrl_EOR_run_task` | en fin de rendu, si `fog_flags` & 1 : `njSetFogColor`, `njSetFogDensity`, `njSetFogTable` | **prouvé** (`tests/mwshc/units/TFogCtrl.cpp`) |
| 8C04BECC `TNECFontEORFunction_run_task` | travail de police en fin de rendu | **prouvé** (`tests/mwshc/units/TNECFontEORFunction.cpp`) |
| 8C38B714 `njSetFogTable` | enveloppe de `kmSetFogTable` (8C3C41F0) ; table nulle de 128 flottants posée par les init de modes | **prouvé** (appel) |

Écran : fondus `TScreenFadeOut` / `TScreenFadeIn` / `TScreenFadeHalf` (`tl_00`, rendu 8C0C4C48
`TScreenFade_render`) ; `njFadeEnable` (8C39EC04, 187 appelants) et `njFadeDisable` (8C39EBD4).

## 5. Textures

| Adresse et nom | Rôle | Appelants |
|---|---|---:|
| 8C38F718 `njSetTexture` | liste de textures courante | 338 |
| 8C3946E8 `njLoadTexturePvmMemory` | PVM en mémoire → VRAM (via [11-fichiers](11-fichiers.md) `LoadPvmFileTls`) | — |
| 8C38A474 `njReleaseTexture` | libère une liste | 102 |
| 8C01C2B0 `texture_cache_garbage_collect` | `njGarbageTexture(game_tex_memlist, 0x400)` : compacte la mémoire de textures | — |
| 8C033C18 `pvm_texname_buffer_alloc` | tampon de noms 0x1800 (8C4603E0 `pvm_texname_buffer`) | 1 |
| 8C11AC98 `load_shadow_texture` / 8C11ACB8 `release_shadow_texture` | ombre ronde | 1 |

Taille de la mémoire de textures : `njSetTextureMemorySize(0x100000)` au démarrage (**prouvé**).

## 6. Primitives Ninja les plus appelées

Comptage des appelants distincts dans `build/decomp/` (appels directs seulement) :

| Appelants | Adresse et nom |
|---:|---|
| 472 | 8C397C50 `njPopMatrixEx` |
| 422 | 8C38AED0 `njRotateY` |
| 386 | 8C397DA8 `njPushMatrixEx` |
| 338 | 8C38F718 `njSetTexture` |
| 322 | 8C38F980 `njTranslateEx` |
| 237 | 8C38BA4C `njSin` |
| 149 | 8C397D24 `njPushMatrix` |
| 126 | 8C3B7656 `njCnkSimpleDrawObject` |
| 124 | 8C3CB1C0 `njCalcPoint` |
| 121 | 8C399EC0 `njPrint` (texte de debug et menus) |
| 59 | 8C3B638A `njCnkEasyDrawObject` |

Forme typique d'un `render` d'objet (analyse certaine, lue dans `build/src/game/`) :
`njPushMatrixEx` → `njTranslateEx(position)` → `njRotateY(angle)` … → `njSetTexture(liste)` →
`njCnkSimpleDrawObject(modèle)` → `njPopMatrixEx`.

## 7. FPSCR

Source : `docs/62-fpscr-render.md` et `symbols/fpscr-safety.csv` (outil
`tools/ghidra/fpscr_safety.py`, analyse certaine sur l'image).

- Le code du jeu (Metrowerks) suppose **SZ = 0, PR = 0** (simple précision, transferts 32 bits) à
  l'entrée et à la sortie de chaque fonction. Aucune fonction de `game_text` n'écrit FPSCR, sauf la
  bibliothèque C Hitachi (8C12BAB8 `longjmp`, 8C12F050 `_log10`, 8C12D9C4 `_fmtout`…).
- 136 fonctions du SDK écrivent le mode et le **rendent** sur tous les chemins (verdict
  `restores`) : matrices Ninja (8C397DA8 `njPushMatrixEx`, `njRotate*`, `njSetMatrix`,
  `njMultiMatrix`), copies (`njMemCopy*`, `njTexMemCopy*`), dessin Chunk (`njCnkSimple*`,
  `njCnkEasy*`), décodage Sofdec. Elles passent en `fschg` (paires de flottants) puis reviennent.
- Exceptions (mode non rendu) : `longjmp`, `_log10` (PR = 1), fibres VMU (8C37F0C4
  `buFbrExecFiberServer`), gestionnaires d'interruption (8C37923C `syIntBrkRteRte`).

Conséquence pour un patch : appeler une fonction Ninja avec SZ = PR = 0 ; si le patch utilise
`fschg` ou `fmov.d`, rendre le mode avant tout appel et avant `rts`.

## 8. Points d'accroche

1. **Dessin supplémentaire par trame** : une tâche sous `tl_07` ou `tl_00` dont le slot 2 dessine
   (pile de matrices équilibrée). La caméra courante est déjà posée par `TCameraCtrl_run_task`.
2. **Texte à l'écran** : 8C399EC0 `njPrint(position, format, …)` ; position `(colonne << 16) |
   ligne` (forme lue dans `debug_draw_heap_stats` : 0x140004 = colonne 0x14, ligne 4).
3. **Fin de rendu** : une tâche sous 8C45C9F4 `eor_task_root` tourne après le rendu
   (brouillard, police) : bon endroit pour des réglages Kamui.
4. **Caméra** : la méthode d'application 8C0A1084 `TCameraModeBase_apply_view` est un slot de
   vtable (slot 10, +0x30, de la vtable 8C270F84 de `TCameraModeBase`) partagé par les modes de caméra.
5. **Masquer une couche entière** : bit de 8C45CA50 `tl_render_flags`.

## 9. Pièges

1. **Pile de matrices** : 0x80 matrices (`njInitMatrix`). Un `njPushMatrixEx` sans `Pop`
   décale tous les rendus suivants de la trame ; un débordement écrit hors de
   8C42D614 `nj_matrix_stack`.
2. **FPSCR** : ne jamais revenir avec SZ ou PR à 1 (§7). Le décompilateur Ghidra montre des
   branches `cVarN == '\0'` dans 608 fonctions à appel indirect : bruit d'analyse, pas du code réel.
3. **`TScene_render` dépend de la séquence** (15 ou 16) et de `scene_render_enabled` : la carte
   n'est pas dessinée ailleurs.
4. **Tampon partagé** : `nj_texture_buffer` sert à `njInit3D` et a servi à lire `manatee.drv`.
5. **Ordre de rendu = ordre de l'arbre** : un objet transparent créé avant un opaque de la même
   couche est dessiné avant lui (pas de tri par le jeu, sauf ce que fait le PowerVR par liste).
6. **`render_shadows`** (slot 3) n'est pas appelé par la boucle : une ombre doit se dessiner dans
   `render` (§[10-moteur](10-moteur.md) 4.5).

## 10. Modifier X → regarder Y

- Changer la caméra → 8C0A19F8 `TCameraCtrl_run_task` et 8C0A1084 `TCameraModeBase_apply_view`.
- Changer le brouillard → 8C1229E4 `TFogCtrl_EOR_run_task` et `fog_system_init` (8C1216FC).
- Changer le mode vidéo ou l'aspect → 8C01BC98 `game_system_init` et 8C03071C `system_init`.
- Dessiner un objet → slot 2 d'une tâche ; primitives du §6.

## 11. Zones inconnues

- Listes du PowerVR (opaque, transparente, punch-through) choisies par Ninja : non relu ;
  lire `njControl3D` et les chunks de matériau.
- Rôle exact de 8C38D116 `njInitVertexBuffer` (-4 et tailles) : paramètres du SDK non décodés.
- Cadence réelle du rendu (une ou deux VSync par trame) : inconnu (voir 10-moteur §3.4).
