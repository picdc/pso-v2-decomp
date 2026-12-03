# Phase 94, lot 3 : reprise des `near` proches (jeu, mwshc)

Spec : `specs/093-near-1/`. Worktree `phase94-3`. Mission « reprendre les near proches » :
24 `near` du jeu à 32 octets d'écart au plus (selon le brief), 12 fichiers d'unités.
Compilateur `r3ide`, `-O4`. Aucun script Ghidra. Aucune valeur de dump utilisée.

## 0. Résumé

- **6 `near` deviennent `@addr`** (2 604 octets) : 3 dans `TObjEneSlimeOne`, 1 dans `TBoss4Type2`,
  1 dans `TBoss4Type1`, 1 dans `TObjTombstone`. Aucune unité ne devient complète.
- **2 `near` réduites** hors brief : `TObjEneSlimeOne::init_enemy_params` 34 → 20 octets,
  `TBoss4Type1::update_move_stand_pos` (écart non chiffré) → 38 octets.
- 18 `near` restent ; leurs commentaires portent les formes essayées en phase 94.
- docs/45 : **P8.1940 à P8.1943** (4 patterns), 4 lignes d'index après celle de P8.1924.
- `symbols/proofs.csv` non touché.

## 1. Bilan par unité

| Unité (fichier) | Preuves avant → après | Octets levés | `near` restants (écart) |
|---|---|---:|---|
| TObjEneSlimeOne | 66 → 69 | 1 172 | init_enemy_params (20), ctor de TObjEneSlimeTailAttack (42) |
| TBoss4Type2 | 38 → 39 | 664 | draw_model (registre constant) |
| TBoss4Type1 | 33 → 34 | 440 | update_move_stand_pos (38) |
| TObjTombstone | 80 → 81 | 328 | build_text_lines (217 pour la source gardée) |
| TObjAction_8C043774 | 77 | 0 | 10 du brief, inchangées |
| TObjEneDubchik, TObjEneMe1Canadin, TBoss3VoloptP02, TOAttackableCol, TPlayerBattleCtrl, TObjEneRe4Bit, TWindowDD | inchangées | 0 | 1 chacun |

## 2. Fonctions prouvées

| Adresse | Fonction | Octets | Forme nouvelle |
|---|---|---:|---|
| 8C0FBB18 | `TObjEneSlimeTailAttack::run_task` | 276 | test d'inactivité du parent écrit en place au lieu de l'aide `is_inactive()` (P8.1943) |
| 8C0F9894 | `TObjEneSlimeOne::update_search` | 728 | `float step = (njSin(a) + 0.5f) * 0.5f * 0.25f;` avant `if ((crawl_speed += step) > 2.5f)` (P8.1940) |
| 8C0F9DA4 | `TObjEneSlimeOne::enter_chase` | 168 | `long p = …; crawl_wave_phase = p;` (P8.1941) |
| 8C1B2600 | `TBoss4Type2::update_move` | 664 | aide inline `turn_ease(t)` qui rend `(1 - njCos) * 0.5f` (P8.1942, cas de P6.15) |
| 8C1B56AC | `TBoss4Type1::update_appear` | 440 | même aide (`move_ease`) (P8.1942) |
| 8C251B5C | `TObjTombstone` (constructeur) | 328 | accesseurs inline `texlist(k)` / `object(k)` sur `TBinModel` (P8.168, P8.221) |

Remarques :
- L'aide `is_inactive()` reste dans la classe : le `run_task` de la bombe (prouvé) l'appelle
  toujours. Changer son corps (`h = r`, locale de l'état) ne corrige pas la queue.
- `move_ease` sert aussi à `update_move_stand_pos` : son `fmul` est réglé, l'écart restant est
  l'ordre des deux angles (§3).
- Les accesseurs P8.168 ajoutés à `SlimeBinModel` ne règlent pas le constructeur de la queue
  (42 octets, inchangé) mais réduisent `init_enemy_params` à 20 octets.

## 3. `near` restants : formes nouvelles essayées

| Adresse | Fonction | Écart | Essais phase 94 (sans gain) |
|---|---|---:|---|
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | `root = new …`, bloc `NodePointTable *t`, `i = (long)new …` |
| 8C047558 et famille P8.1121 (8C0470C8, 8C045A00, 8C0460C8, 8C045D34, 8C0475C4) | `TObjAction` | 6 à 26 | `-1.0f * m`, `0.0f - m`, `m = -m` (21), `short d`, locales `b`/`m`, `float m = -mult`, sans cast, `const float &`, `StatusSlot *s` (68). Impasse confirmée |
| 8C093D80 | `TObjEneMe1Canadin::state_strafe` | 6 | non retenté (ordre des temporaires de constantes ; 3 001 essais avant) |
| 8C15231C | `TBoss3VoloptP02_load_assets` | 7 (le commentaire disait 12) | `parts[i]` direct, `root` réutilisé (8), `PartModel *m` (8), indice propre (11), déclarer puis affecter ; permute.py 3 002 essais : 7 |
| 8C043774 | constructeur de `TObjAction` | 14 | non retenté (ordre des arguments de `__construct_array` généré) |
| 8C2630E4 | `sub6x91_handler` | 16 | la source gardée donnait 172 (fonction plus courte de 2 octets) ; `o->hits_left > cmd->hits` redonne 16 et est gardé ; `long *h` en bloc : 14 octets mais un `add` en plus ; copies `long h`/`unsigned short c` |
| 8C0473EC, 8C047288 | `apply_defense_status`, `apply_attack_status` | 17, 18 | `p` avant `m`, déclarer puis affecter (244), aide `def_mult(type, p)` (17), ternaire (17), `if` inversé (45). Le renvoi à P8.1125 du commentaire est faux (P8.1125 traite d'une chaîne) |
| 8C24D7A8 | `battle_target_chain_returns_to` | 138 (brief : 18, valeur de permute.py à boucles cassées) | non retenté |
| 8C0C901C | `TObjEneRe4Sorcerer::init_enemy_params` | 21 | non retenté (756 variantes ciblées avant) |
| 8C20B6C0 | `word_select_layout_func_quads` | 25 | locale `top` (25), `hh` avant `step` (43), `y +=` (28), aide `scaled_top(p)` (25 à 61) |
| 8C048F80 | `TObjAction::receive_player_attack` | 28 | `float fa`, `short n`, `float lv`, casts explicites, `(float)(100 - s_1CA)`, `long r` (28) ; `atk.type` après (54) ; produit commuté (34). Forme ordinaire non trouvée |
| 8C252058 | `TObjTombstone::build_text_lines` | 217 (source gardée) | non retenté ; les 29 octets du commentaire sont la meilleure variante de permute.py, non reprise |
| 8C0F88D0 | `TObjEneSlimeOne::init_enemy_params` (hors brief) | 34 → 20 | accesseurs P8.168 ; reste `fldi0` de `velocity` avant la copie de `center` : `float z`, ordre z/y/x (34), pointeurs `Vec3f *c`/`*v`, `center = *p` (370) |
| 8C1B5A54 | `TBoss4Type1::update_move_stand_pos` (hors brief) | 38 | l'image calcule l'angle d'arrivée (r5) avant celui de départ (r14) : locale `to` avant `from`, déclarer puis affecter, `from + (…)` (38) ; `from` affecté dans l'argument (31, non gardé : forme peu naturelle) ; permute.py 2 285 essais : 38 |

## 4. permute.py

Deux appels (`--jobs 2 --max-minutes 3`, sous `timeout`) :
- 8C15231C (`TBoss3VoloptP02_load_assets`) : 3 002 essais, 7 octets, rien.
- 8C1B5A54 (`update_move_stand_pos`) : 2 285 essais, 38 octets, rien (arrêté à la main après le délai).

## 5. Points à vérifier par l'agent principal

- Les écarts du brief sont parfois faux : 8C24D7A8 fait 138 octets (18 = variante cassée),
  8C252058 fait 217 pour la source gardée (29 = variante non reprise), 8C15231C fait 7 (pas 12),
  8C2630E4 faisait 172 avec la source du dépôt (16 avec la forme `>` remise).
- `proofs.csv` : six nouvelles lignes à générer (8C0FBB18, 8C0F9894, 8C0F9DA4, 8C1B2600, 8C1B56AC,
  8C251B5C).
- Aides inline nouvelles dans les preuves (`turn_ease`, `move_ease`, accesseurs `texlist(k)` /
  `object(k)` de `TBinModel` et `SlimeBinModel`) : noms de preuve, pas de symboles.
- Domaine patché : `TObjTombstone` (mort) et `sub6x91_handler` (réseau) ; rien n'a été tiré des dumps.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 26 fonctions de §2 et §3,
recompilées une à une (`mw_compare.py`, la fonction seule en `@addr`) et confrontées à l'écart
écrit ici. **19/20 conformes.** Écart : 8C252058, attendu 29 d'après l'ancien commentaire, obtenu
217 ; le commentaire est corrigé (les 29 octets venaient d'une variante de permute.py). La valeur
de ce document (217) est la bonne.
