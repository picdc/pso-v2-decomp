# 237 — Lectures mortes hors des lots 1 et 2, et SHC, lot 4 (phase 133)

_Chantier de `specs/132-near-14/`, US4, lot 4. Worktree `wt/p133-4`, branche `phase133-4`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p133/lot4/`
(`tryfn.py` remplace une définition et mesure, `shcv.py` variantes SHC, `m.sh` mesure d'une `near` SHC,
`autocontrole.py`, `formes/`, `perm_dr*/`, `notes.txt`)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Artifices retirés (partie A) | **12 lectures mortes** dans **10 fonctions** `@addr`, 8 fichiers |
| Artifice gardé | 1 : `(void)a->flags` de 8C259A58 (`TWindowDuelResult`), 24 octets sans elle |
| `@addr` tombées | **0** (9 fichiers, 134 fonctions identiques, comme avant) |
| `near` SHC passées | **0** sur 29 ; aucun écart en baisse |
| Patterns versés | P8.3100 à P8.3102 ; lignes « Phase 133 » à P8.2240 et P8.2241 ; 3 lignes d'index |
| `check_proofs_symbols.py` | 0 contradiction |
| Auto-contrôle | 20/20 |

Trois formes ordinaires remplacent les lectures mortes :

- **Copie chaînée** (P8.3102, suite de P8.2961 et P8.3040) : `o2 = champ; o = o2;`. Les variables sont relues.
  5 fonctions.
- **Locale réutilisée** (P8.3101) : la locale qui porte l'opérande reçoit la seconde valeur (`r = r % 60;`). 2 fonctions.
- **Affectation dans la condition ou dans l'argument** (P8.3100) : `if ((f = s->factor) < factor)`. La locale n'est
  pas relue ensuite : c'est une écriture sans lecteur. Le commentaire le dit. 3 fonctions. **Point à trancher**
  (voir plus bas).

## Partie A : tableau des artifices

« Sans » : écart (octets, `tools/mw_compare.py`) sans l'artifice ni autre changement. « Var. » : variantes écrites.

| Fichier | Adresse | Artifice | Forme | Sans | Résultat | Var. |
|---|---|---|---|---:|---|---:|
| `TItemProUnit.cpp` | 8C17BAE0 `update_equipped` | `(void)f;` | `float f; if ((f = s->factor) < factor) s->factor = factor;` (P8.3100) | 5 | **MATCH** | 30 (+16 diagnostics à pragma) |
| `TWindowChallengeResult.cpp` | 8C259390 (constructeur, `append_time` en ligne) | `(void)m; (void)s;` | `long m = r / 60; r = r % 60;` puis `r` pour les secondes (P8.3101) | 167 | **MATCH** | 16 |
| `lobby_sync_clock_from_rtc.cpp` | 8C088000 | `(void)base;` | `k = (long)((float)k * 30.0f);` puis `v - k` (P8.3101) | 228 | **MATCH** | 4 |
| `TOAttackableCol.cpp` | 8C2630E4 `sub6x91_handler` | `(void)o->hits_left;` | `h2 = o->hits_left; h = h2; if (h > cmd->hits)` (P8.3102) | 16 | **MATCH** | 6 |
| `TOVS2Wall01.cpp` | 8C25809C `sub6x86_handler` | `(void)e->wall_hp;` | `hp2 = e->wall_hp; hp = hp2; if (hp > cmd->hp)` (P8.3102) | 16 | **MATCH** | 2 |
| `TTcpSocket.cpp` | 8C0105B4 `resolve_domain` | `(void)c0;` | `long c0;` puis `if (ctype_isalpha(c0 = buf[0]))` (P8.3100) | 218 | **MATCH** | 9 |
| `TItemLoad.cpp` | 8C193D60 `TItemAfsReader::start` | `(void)m_sectors;` | `ADXF_ReadNw32(m_adxf, n = m_sectors, item_texture_buffer);` (P8.3100) | 5 | **MATCH** | 12 |
| `TObjHashiBase.cpp` | 8C11A6C8, 8C11A8CC, 8C11AAF4 (`TObjHashi*_create`, constructeurs en ligne) | `(void)M->entry->object;` (×3) | `NjObject *o2 = M->entry->object; NjObject *o = o2; model = o;` (P8.3102) | 15, 17, 29 | **MATCH** (×3) | 11 |
| `TWindowDuelResult.cpp` | 8C259A58 `page1_build` | `(void)a->flags;` | gardée | 24 | impasse | 37 + `permute.py` |

### 8C17BAE0 et `opt_common_subs` (point du lot 1 de la phase 132)

- L'écart (5) : l'image lit `s->factor` (fr1) puis `this->factor` (fr0) et range fr0. Sans la lecture morte, mwshc lit
  d'abord `factor`.
- Diagnostic (objets en brouillon, 16 compilations à pragma) : sous `#pragma opt_common_subs off`, les formes qui lisent
  `factor` deux fois (test et rangement) passent : `if (s->factor < factor) s->factor = factor;` et la forme à `f`.
  Les formes qui lisent `factor` une fois dans une locale (`float g = factor;`) restent à 5, même sous le pragma.
- Lecture : la passe fusionne les deux lectures de `this->factor` et place la valeur commune en tête, avant
  `s->factor`. Il faut donc que la lecture de `s->factor` forme un nœud à part.
- Forme ordinaire : l'affectation dans la condition. Sans effet : copie chaînée de `s->factor` (5), référence `float &`,
  `OwnerSpeed &`, `raise()` en ligne (18), `if (factor > s->factor)`, pointeur `float *` (24), `else`, `return`.
- Aucun pragma dans le dépôt.

### 8C259A58 (`TWindowDuelResult::page1_build`) : impasse

- L'écart (24) : l'image charge `language_text`, puis `a = list[k + 2]` directement dans r4, puis `t = list[k + 4]`
  dans r14, puis la chaîne (délai du `jsr`). mwshc charge `t` d'abord ; `a` part dans le délai du `jsr`. La lecture
  morte donne à `a` un second usage : mwshc ne le propage plus dans l'argument.
- Essais (37) : ordre de `a` et `t`, copies chaînées de `a`, `t`, `list`, `k`, des deux ; `a`, `t`, `list` déclarés
  en tête ; `k` réutilisé ; chaîne dans une locale avant ou après ; aide `lang_text()` (250) ; aides en ligne à
  paramètres inversés ou à indice ; `void *a` ; `t` lu après l'appel (248) ; `a = list[k + 2]` dans l'argument : **9**.
- `permute.py` : 3 000 essais (160 s) : 19, par une forme sans sens (`short _t = k`) ; puis 1 393 essais : 24.
  **Dépassement** : la seconde course a duré 101 minutes de mur (machine chargée ; `--max-minutes 12` non tenu).
  Total ~104 minutes pour cette fonction, au-delà du plafond de 30. Noté, sans suite.

## Partie B : SHC

Familles épuisées évitées (prototypes, voisines, K&R, ordre des déclarations). Essai des trois familles neuves de la
partie A (copie chaînée, locale réutilisée, affectation dans l'expression) sur les plus petits écarts.

| Adresse | Fonction | Avant | Après | Var. | Essais | Résultat |
|---|---|---:|---:|---:|---|---|
| 8C2330EC | `ssl_des3_cbc_cipher` | 14 | 14 | 15 | `r` réutilisé pour `ctx->encrypt` (14) ; `e` dans la condition (20) ; `n = len` dans l'argument (39) ; `n` aux appels de déchiffrement, seul ou par groupes (18 à 299) ; `e` ou `r` réutilisés pour `len` (267) | sans gain |
| 8C237968 | `ssl_read_data` | 5 | 5 | 5 | `t` dans la condition (7) ; lecture directe (7) ; `total` ou `r` réutilisés à la place de `t` (5) ; `n` (425) | sans gain |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 | 11 | 7 | `p` réutilisé pour `q` (11) ; `q = buf` dans l'argument (23) ; `p - 3` en argument (70) ; `(p = buf + 3)[0]` (23) ; affectations chaînées de `buf[5]` et `p[1]` (23, 24) | sans gain |
| 8C232CEE | `des_pc2` | 9 | 9 | 6 | branches échangées (18), `t < 29` (13), `t` réutilisé (109), `?:` (99), `28 - (t - 28)` (9), tests `i` inversés (16) | sans gain |
| 8C1FA75C | `dhc_udp_callback` | 5 | 5 | 0 | relu : seul le cas 4 charge `dhc_reply_pending` par r1 puis r0 | non tenté |

Lecture commune : dans `ssl_des3_cbc_cipher` et `ssl_read_data`, l'image met la temporaire du premier test de champ
dans r3 ; SHC la met dans r4 (registre de l'argument déjà copié). Aucune des formes essayées ne déplace ce choix. Pas
de pattern P9 nouveau : les essais confirment P9.1560 à P9.1562 (rien ne bouge l'allocation de SHC par la forme de la
source, hors durée de vie).

## Fichiers modifiés

- `tests/mwshc/units/` : `TItemProUnit.cpp`, `TWindowChallengeResult.cpp`, `lobby_sync_clock_from_rtc.cpp` (ligne
  « Phase 133 » au bloc), `TOAttackableCol.cpp`, `TOVS2Wall01.cpp`, `TTcpSocket.cpp`, `TItemLoad.cpp`,
  `TObjHashiBase.cpp`, `TWindowDuelResult.cpp` (commentaire « phase 133 » sur la lecture gardée).
- `docs/45-codegen-patterns.md` : P8.3100 à P8.3102, lignes « Phase 133 » à P8.2240 et P8.2241, 3 lignes d'index.
- Aucun fichier de `symbols/`, de `tests/mwshc/shc/` ni d'outil.

## Points à trancher

- **P8.3100** (8C17BAE0, 8C0105B4, 8C193D60) : la locale affectée dans la condition ou l'argument n'est jamais relue.
  C'est une forme C ordinaire, mais aussi une écriture sans lecteur. Le commentaire le dit (« variable non relue »,
  « n non relu »). Pour ces trois, la copie chaînée ne passe pas (5, 218, 5). À garder comme forme ordinaire, ou à
  compter comme écriture morte admise (règle commune) ? Dans le second cas, le gain réel est de 7 lectures mortes
  retirées par des formes à variables relues (P8.3101, P8.3102), et 3 lectures remplacées par 3 écritures signalées.
- **Copies en tête de fonction** (8C2630E4, 8C25809C) : `h, h2` et `hp, hp2` déclarés en tête, car une déclaration
  avec initialisation dans un `case` suivi d'un autre `case` ne compile pas en C++.
- **Plafond de `permute.py`** : `--max-minutes` n'a pas arrêté la course sous forte charge (101 min pour 1 393 essais).
  À vérifier dans l'outil (contrôle entre deux lots seulement ?).

## Plafonds

- Variantes écrites : 8C17BAE0 30 (plus 16 compilations de diagnostic à pragma, hors dépôt) ; 8C259A58 37 ; les autres
  2 à 16. SHC : 33 en tout (15 au plus par fonction).
- `permute.py` : 8C259A58 seulement, ~104 minutes (dépassement, voir plus haut). Balayages de script : aucun au-delà
  des variantes listées.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026) parmi 34 mesures du tableau et des essais (`autocontrole.py`), remesurés
avec `tools/mw_compare.py` : **20/20** conformes (10 `MATCH` des fichiers du dépôt et des variantes, 10 écarts des
formes sans artifice et des variantes SHC). `tools/run_proofs.sh` sur les 9 fichiers : 9/9, 0 échec, 134 fonctions
identiques. `tools/check_proofs_symbols.py` : 0 contradiction.
