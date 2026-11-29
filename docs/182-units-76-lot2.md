# Phase 79, lot 2 : unité TBoss2DeRolLe

Plage 8C14342C-8C14CAD0 (96 fonctions). Avant le lot : 16 prouvées ailleurs (dtors.cpp,
families_p9, p12, p13, object_creates.cpp), 80 manques. Fichier créé :
`tests/mwshc/units/TBoss2DeRolLe.cpp` (`@unit-partial`, `// @compiler r3ide`, `-O4`).

## Bilan

- **60 fonctions nouvelles prouvées** (MATCH), 16 + 60 = **76/96**. Restent 20 manques, listés dans
  l'en-tête `@unit-partial` : 4 quasi-correspondances et 16 grosses fonctions non tentées.
- Aucune fonction déjà prouvée n'est recopiée.
- Patterns versés dans docs/45 : **P8.1160 à P8.1163** (tous prouvés).
- `symbols/proofs.csv` non modifié (consigne).
- `tools/run_proofs.sh` complet : 0 échec. `python3 tools/check_proofs_symbols.py -v` : 0
  contradiction (voir la fin).

## Classes de la plage

1. **TBoss2DeRolLe** (vtable 8C279480, base TObjEneDD_ST, 0x77C octets). Prouvés : destructeur,
   `run_task`, `run_phase` (33 phases), `on_hit`, sphères, chargement et libération des modèles,
   dessin des nœuds, profil trapézoïdal (plan et pas), envois 6x13/6x14 et leurs gestionnaires,
   script d'actions, cible au hasard, coups des débris du plafond et des tentacules, éclat de coup,
   lueur, points caméra, rappel de capture des nœuds, et les états `start`, `tentacle_strikes`,
   `lay_mines`, `laser_intro`, `laser_end`, `death_sink`, `dead`.
2. **TObjBoss2Tunnel** (vtable 8C279648, 0xE0 octets) : constructeur, destructeur, `create`,
   segments (init, défilement), émetteurs de poussière, et les huit petits accès à
   `boss2_tunnel_flags`. **TBoss2TunnelDoorOpen** (vtable 8C279664) : `run_task`.
3. Les virtuelles de TObjEneDD utilisées : slot 41 `is_hit`, 50/51, 70 `on_hit`, 93 `run_phase`,
   94 sphères, 99 `enable_hit_spheres`, 101/102 (cacher/montrer les pièces, aussi sur les
   articulations TBoss2Joint), 110 `update_edit_mode`. Noms de slots internes au fichier.

## Réglages trouvés

- **États** : `switch (step)` sur les événements 0..9. Les blocs suivent l'ordre du source (P7.13) :
  4, 2, 9, 0, puis 6, 5 (tentacules), 6 (mines). Les cas non traités sont énumérés vides pour la
  table de 10 entrées (P7.25), y compris dans `state_dead` qui n'a que 0 et 4.
- `run_phase` : ordre source 0-14, 18-23, 16, 17, 15, 24-32 (lu sur les cibles de la table).
- `run_task` : `if (net_role != 1) {…} else {…}` (bloc « 1 » placé en second) ; `switch (net_role)`
  dans l'ordre 1, 0, 2 ; `enemy_is_editor_selected` et `boss_any_player_in_photon_chain` sans
  argument (délai `nop`).
- Paramètres de bataille restaurés par un inline à trois indices (`s`, `a`, `r` mis à 0 sauf `a`).
- Table de script normale : symbole propre en 8C320720 (`boss2_derolle_action_script_normal`,
  milieu de `TBoss2DeRolLe_params`, P8.1082) ; idem 8C320EE4, 8C320FA4, 8C320AF8, 8C320B04.
- Pool de chaînes : les tables de noms .nj/.njm, `TBoss2DeRolLe_files` et le nom de classe sont
  définis dans le fichier avant `load_assets` (P8.1160).
- `load_assets` : pointeur local pour les nœuds (P8.1161), zéro flottant après les entiers (P8.1163),
  `o = o->sibling` réutilisé pour les trois pointeurs de matériaux.
- Compteurs de boucles distincts : `j` dans `lay_mines` (P8.79), compteur de bloc dans
  `tentacle_strikes` (P8.1162).
- `TBoss2Joint_damage_body` : fonction C sur le corps (`TBoss2DeRolLe *`), pas une méthode de
  TBoss2Joint (le corps est le boss).
- Tunnel : `scroll_state` (+0x28) est un entier (mise à zéro par `mov.l`) ; membre
  `TObjBoss2TunnelPart` (+0x6C, ctor/dtor 8C042E38/8C042E50) ; `new TObjBoss2RaftSplash` deux fois.
- Rotation nulle de l'émetteur : `long rot[3]` (pas `Vec3f`), déclarée après `Vec3f p` pour être en
  bas du cadre.

## Impasses (formes essayées)

- **8C144FA8** `TBoss2Joint_damage_body` (34 octets) : l'image charge 0.5 et l'adresse de
  `play_se` avant le champ +0x6CC. Essayé : `-=` direct, temporaire `long`/`int`, `0.5f * x`,
  `x * 0.5f`, temporaire flottante. `permute.py` (3 min, 3 001 essais) : meilleur 16 octets, par
  une forme morte (résultat jeté), donc sans valeur.
- **8C145068** `continue_action` : `exts.w` du champ `phase` refait au lieu d'être gardé.
  `permute.py` trouve la correspondance avec `#pragma opt_common_subs off` (P8.119) ; formes
  ordinaires essayées : locale `short`/`unsigned short`, champ relu, `switch` : 10 octets au mieux.
- **8C1452E0** `update_particles` (558 octets) : reste 40 octets. `splash_segment` lu en r1 au lieu
  de r4, compteurs r9/r8 permutés dans les deux dernières boucles. Essayé : locales `k`, `n`, `j`,
  pointeur `sp`, union de paires (`particle_pairs`). `permute.py` (3 min) : 28 octets au mieux, avec
  `opt_lifetimes off`.
- **8C145718** `apply_glow_color` : couleur gardée en r13 et constante 0xFF000000 en r3 dans
  l'image ; ma forme (inline `glow_byte`) répartit autrement les registres. `permute.py` (3 min) :
  sans correspondance.
- Non tentées (taille) : constructeur 8C143A54 (1 814), `state_intro` 8C145AF8 (1 422),
  `pad_select` 8C146264, `swim_lanes` 8C1466C4, `cross_lanes` 8C146FD8 (2 000), `leap` 8C147A70,
  `ram_tunnel` 8C14820C, `dive_away` 8C148EB0, `drop_ceiling_junk` 8C149264, `photon_pads`
  8C1496F8, `laser` 8C149ED4, `dying` 8C14AAE0, `render` 8C14B374, `render_edit_mode` 8C14B7C8
  (conversions `unsigned` → flottant), `TObjBoss2Tunnel_run_task` 8C14BFE8 (2 136) et `render`
  8C14CAD0. `state_dying` utilise "deldeath.adx" : la chaîne suit dans le pool (+0x2A7).

## permute.py

Huit appels (`--jobs 2 --max-minutes 3`) : 8C143438 MATCH (ordre de deux déclarations), 8C149AD0
MATCH (avec `scheduling off`, ramené à un second compteur `j` sans pragma), 8C143560 MATCH (avec
deux pragmas, ramené au seul déplacement de `render_fields[0] = 0.0f`), 8C148AFC MATCH (ramené au
compteur de bloc), 8C145068 MATCH seulement avec `opt_common_subs off` (ne compte pas), 8C144FA8,
8C1452E0, 8C145718 sans correspondance.

## Points à vérifier

- Noms de données inventés pour des adresses sans nom dans `globals.csv` (seulement en `@sym`) :
  `boss2_derolle_action_script_normal` 8C320720, `boss2_tunnel_segments_8C320EE4`,
  `boss2_tunnel_emitter_pos_8C320FA4`, `boss2_splash_segments_8C320AF8`,
  `boss2_splash_ranges_8C320B04`, `TObjBoss2Tunnel_name` 8C320FA0, `TBoss2DeRolLe_nj_names`
  8C320950, `TBoss2DeRolLe_njm_names` 8C320970, `TBoss2DeRolLe_name` 8C320ADC. Les types de
  `globals.csv` diffèrent par endroits : `derolle_render_fields` est en flottants (`fmov`), pas
  `u32[4]` ; `TBoss2DeRolLe_particle_range_table` 8C320AEC mêle des entiers (indices de segments
  0, 5, 9 en 8C320AF8) et des flottants ; `TObjBoss2Tunnel.scroll_state` +0x28 est un entier.
- `TBoss2DeRolLe_files` est une structure `{nom, noms .nj, noms .njm, 7, 18, 3}` (et non un
  pointeur de chaîne comme le laisse croire `PTR_s_bm_boss2_de_rol_le_bml_8c3209bc`).
- Slots 101/102 nommés `hide_parts`/`show_parts` d'après leur usage (états de mort et d'entrée) :
  à confirmer sur TBoss2Joint.
- Champs nommés d'après l'export (`net_role` +0x414, `f_03E4`, `control_pad` +0x3E8) : `control_pad`
  est un pointeur dont le mot +8 porte le bit 0x10000 (bouton) ; nom non vérifié.

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 60 prouvées (`random.seed(2026)`), recompilées et relues
contre `symbols/functions.csv` : 8C144478, 8C144D1C, 8C145568, 8C14BE78, 8C14A888, 8C1439B8,
8C144BA8, 8C148AFC, 8C149AD0, 8C1456E8, 8C145044, 8C14581C, 8C14BC00, 8C14BB48, 8C14555C,
8C145A8C, 8C145124, 8C144BCC, 8C14342C, 8C14BC1C. Résultat : **20/20 MATCH**, chaque étiquette
`@addr` désigne la fonction du même rôle dans `functions.csv` (méthodes `Classe::m` pour les noms
`Classe_m`).

## Usage

Environ 200 appels d'outils ; ordre de grandeur 2 M jetons (estimation).
