# Phase 68 — lot 5 : unités sans fichier d'unité

**Point d'étape (fin de lot)** : 85 fonctions prouvées à l'octet (10 192 octets), 6 fichiers
d'unité créés, 4 unités complétées (`player_attack`, `THunterGuildSeqOnline_Server`,
`TPhotonBlastBase`, `TBoss2DeRolLe_8C1761C0`). `TTcpSocket` est à 29/30, `TObjEneMe1CanadinLeader`
à 10/16. Suite complète : 1 098 fichiers, 0 échec. `check_proofs_symbols` : 0 contradiction.
Rien n'est commité. Les identifiants P8.295 à P8.303 sont versés dans docs/45.

Compilateur : `r3ide` pour les six fichiers, `-O4`. Aucun autre compilateur n'a servi. La
bibliothèque réseau (`TTcpSocket`) passe aussi en `r3ide`.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| player_attack | 1/14 | 13 | 14/14 (complète) | `tests/mwshc/units/player_attack.cpp` |
| THunterGuildSeqOnline_Server | 2/20 | 18 | 20/20 (complète) | `tests/mwshc/units/THunterGuildSeqOnline_Server.cpp` |
| TPhotonBlastBase | 2/16 | 14 | 16/16 (complète) | `tests/mwshc/units/TPhotonBlastBase.cpp` |
| TBoss2DeRolLe_8C1761C0 | 6/17 | 11 | 17/17 (complète) | `tests/mwshc/units/TBoss2DeRolLe_8C1761C0.cpp` |
| TTcpSocket | 6/30 | 23 | 29/30 | `tests/mwshc/units/TTcpSocket.cpp` |
| TObjEneMe1CanadinLeader | 4/16 | 6 | 10/16 | `tests/mwshc/units/TObjEneMe1CanadinLeader.cpp` |

Les quatre unités complètes portent `// @unit`. Les deux autres portent `// @unit-partial`.

## Notes par unité

- **player_attack** : structure d'attaque du joueur (`TObjPlayer` +0x754). Les trois lecteurs bornés
  (8C1AB024..64) passent par une inline à deux retours (`if (v < 0 || v >= 3) return 0; return 1;`).
  8C1AAF44 passe en appelant une inline du décompte (`if (on) return attack_tick(a);`). 8C1AAF70
  utilise une inline `(f & 0x20) == 0` (variante de P8.109).
- **THunterGuildSeqOnline_Server** : jumelle du fichier `THunterGuildSeqOnline_Client.cpp`. Les
  déclarations sont reprises. Ordre des `case` de `update_state` : 0, 1, 3, 8, 4, 5, 6, 7, 9, 10, 12,
  13. Dans `open_quest_list`, `state = 14` n'est écrit que si la liste est créée.
- **TPhotonBlastBase** : les quatre vecteurs de caméra sont des globales séparées (P8.297). Une
  écriture morte reste (`b.x` écrit deux fois, P8.296). Les locales sont placées sur la pile dans
  l'ordre inverse de leur déclaration (P8.30). Rotation : le cas non nul est écrit en premier, et
  `ang.y = 0` est répété dans les deux branches.
- **TBoss2DeRolLe_8C1761C0** : débris de De Rol Le. Les bornes de l'arène sont quatre `float`
  séparés. Dans les constructeurs, des temporaires de bloc gardent l'ordre de calcul (P8.299). Dans
  les rendus, on écrit `o = racine; o = o->child;` (P8.298). Ajout de `TBoss2FallingPart`
  (`run_task`, `render`).
- **TTcpSocket** : socket AT du modem. Le drapeau 8C472CA8 est `volatile` (P8.300). `on_send_complete`
  est un `switch` case 0 / default (P8.301). Le résultat de `stat()` déplié est rangé dans un `long`
  (P8.302). Le tampon est en `char` signé (`next` rend un `char`). `TTcpSocket::send` prend un `long`
  pour la taille. `TUdpSocket::open` rend un `long`. Le destructeur inline de `TSocket` est défini
  dans la classe.
- **TObjEneMe1CanadinLeader** : le constructeur de `TObjEneMe1Canadin` est déplié. Ses deux méthodes
  `init_*` sont écrites à la main (P8.303). La numérotation des slots virtuels commence à 6, sans
  redéclarer les slots 3 à 5 de `TObject`.

## Impasses

- **TSocket::resolve_domain** (8C0105B4, 264 octets) : l'image fait `exts.b` sur le premier
  caractère avant l'indice de `_ctype`. C'est l'impasse connue de `str_prime_prs.cpp` et de docs/98
  §4.2. L'image garde aussi le tampon dans r11 et le domaine dans r12. Formes essayées :
  `_ctype[(unsigned char)buf[0]]`, inline `(long)`, inline `(char)`, locale `long`, pointeur `p` sur
  le tampon. Avec ce pointeur, `this` passe bien en r14, mais l'écart reste. La meilleure forme est
  gardée sans `@addr`.
- **TObjEneMe1CanadinLeader::can_attack_target** (8C095BD4, 110 octets) : seuls les registres
  diffèrent. L'image met les constantes hissées dans r13..r11 et les variables dans r1..r7. mwshc
  fait l'inverse. Formes essayées : ternaire local, accesseur inline `locked_target`, borne `n`
  locale, retour par ternaire. La meilleure forme est gardée sans `@addr`.
- **Non abordées (Canadin Leader)** : `spawn_members` 8C095850 (446), `update_orders` 8C095C8C
  (302), `v115` 8C096238 (638), `v116` 8C09655C (304), `state_dead` 8C0966F0 (174). Ces cinq
  fonctions sont arrêtées par économie d'usage, pas par impasse. La classe et les slots du fichier
  servent de base.

## Patterns versés dans docs/45

P8.295 à P8.303 (neuf patterns, tous prouvés) :

| Id | Pattern |
|---|---|
| P8.295 | copie de liste par une inline à destination éclatée |
| P8.296 | écriture morte d'une locale gardée |
| P8.297 | un littéral par élément : des globales distinctes, pas un tableau |
| P8.298 | `o = racine; o = o->child` et priorité des registres |
| P8.299 | un temporaire de bloc garde le calcul à sa place |
| P8.300 | drapeau `volatile` autour d'un appel |
| P8.301 | `switch` case 0 / default |
| P8.302 | résultat `short` inline rangé dans un `long` |
| P8.303 | profondeur d'inline dans un constructeur parent déplié |

## Contrôles

- `tools/run_proofs.sh` sur chaque fichier : conforme. La suite complète donne 1 098 fichiers
  conformes, 0 échec et 8 785 fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction. Aucune ligne « À RELIRE » ne vient
  de ces six fichiers.
- Aucun fichier partagé n'est modifié. Rien n'est régénéré dans `symbols/` ou `build/`.

## Auto-contrôle (graine 2026)

20 fonctions sont tirées parmi les 85 (`random.Random(2026).sample`). Pour chacune, `mw_compare` donne
MATCH. Les commentaires d'hypothèse ont été relus contre le code. Résultat : **20/20 conformes**.
Fonctions tirées : 8C2089EC, 8C13F260, 8C010934, 8C0109C8, 8C2088F8, 8C209134, 8C0110A0, 8C010E54,
8C176B28, 8C010F34, 8C010DE0, 8C0107B4, 8C010514, 8C209194, 8C1AAD64, 8C1AB064, 8C208950, 8C13EFF0,
8C1AB098, 8C0106F8.

## Points à vérifier par l'agent principal

- `proofs.csv` : il faut ajouter les lignes `@confirms` des six fichiers (85 fonctions).
- Plusieurs noms de globales sont donnés par `@sym` seulement, sans ligne dans `globals.csv` :
  `photon_camera_vector_b/c/d` (8C32005C/68/74), `photon_particle_direction` (8C320080),
  `photon_node_offset` (8C32008C), `boss2_bounce_y_8C2917B8`, `boss2_arena_*_8C2917C0/C4/C8`,
  `boss2_parts_scale_vec_8C324D38`, `boss2_falling_shadow_size_8C324D54`, `sock_status_names`
  (8C2EDBD0) et `boss2_node_points_owner5` (8C4EC184). On peut les verser dans les globales.
- `boss2_arena_bounds` (8C2917BC) est typée `f32[4]` dans `globals.csv`. Le code montre quatre
  symboles distincts (P8.297). Le type est à revoir.
- `TPhotonBlastBase_camera_vector_table` est typée `u32[6][3]` : même remarque.
- `TProtocol_wait_send_drain` (8C010A1C) est prouvée en fonction `extern "C"` qui prend un
  `TTcpSocket *`. Le nom garde le préfixe `TProtocol` de `functions.csv`.
- Usage : environ 300 appels d'outils pour ce lot. Les jetons et la durée ne sont pas mesurables
  depuis le sous-agent.
