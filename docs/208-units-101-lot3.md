# 208 — Unités (phase 104), lot 3 : `near` du jeu restantes

_Sous-agent mwshc du lot 3, worktree `phase104-3`. 13 fichiers, 30 `near`. La structure d'abord, puis
les formes des phases 102 et 103, puis les lectures mortes. 2026-12-04._

## Bilan

- **+18 fonctions** recompilées (`near` → `@addr`) sur 30 : 11 484 octets comparés (pool compris).
- **Patterns** : P8.2180 à P8.2192 (13 nouveaux, tous prouvés).
- Trois `near` qui restent ont un écart réduit : 8C062018 et 8C063E68 (27 → 25), 8C0790B4 (45 → 37) ; les
  autres ne bougent pas.
- Toutes les autres preuves des unités touchées restent justes. `tools/run_proofs.sh` (worktree) :
  1 364 fichiers, 0 échec, 14 394 fonctions identiques, 30 contre-épreuves ; `check_proofs_symbols.py -v` :
  0 contradiction.
- Point notable : un diff aligné (sans les littéraux ni les adresses) montre vite qu'un gros écart tient à
  une seule forme. 848, 591, 550 et 335 octets d'écart sont tombés ainsi.

## Par fichier

| Fichier | `near` du lot | Levées | Reste |
|---|---:|---:|---:|
| `TObjWarpBoss_8C1E7C88.cpp` | 6 | 3 | 3 |
| `TObjEneBm5Wolf.cpp` | 5 | 3 | 2 |
| `TProtocol.cpp` | 4 | 3 | 1 |
| `TBoss4Type3.cpp` | 3 | 3 | 0 |
| `TObjEneDubchik.cpp` | 2 | 1 | 1 |
| `TObjTombstone.cpp` | 2 | 1 | 1 |
| `TPlayerBattleCtrl.cpp` | 2 | 2 | 0 |
| `TOMine.cpp` | 1 | 1 | 0 |
| `TBoss3VoloptP02.cpp` | 1 | 1 | 0 |
| `TChallenge.cpp` | 1 | 0 | 1 |
| `TObjEneDarkGunner.cpp` | 1 | 0 | 1 |
| `TObjEneRe7Berura.cpp` | 1 | 0 | 1 |
| `TLobby.cpp` | 1 | 0 | 1 |
| **Total** | **30** | **18** | **12** |

## Tableau des `near` (écart mesuré avant / après)

Écart = octets différents donnés par `tools/mw_compare.py` (relocations masquées).

| Adresse | Fonction | Avant | Après | Forme essayée |
|---|---|---:|---:|---|
| 8C1BA168 | `TBoss4Type3::update_homing_attack` | 848 | **0** | `break` oublié (P8.2180) |
| 8C1B7F50 | `TBoss4Type3::run_task` | 61 | **0** | accesseur `motion(i)` (P8.2182) |
| 8C1B84D8 | `TBoss4Type3::draw` | 43 | **0** | accesseur `motion(i)` (P8.2182) |
| 8C0CDCF0 | `__ct__14TObjEneDubchik` | 591 | **0** | champ lu avant le rangement, ternaires (P8.2181) |
| 8C060CF0 | `__ct__14TObjEneBm5Wolf` | 550 | **0** | membres à constructeur (P8.2186) |
| 8C06219C | `TObjEneBm5Wolf_state_howl` | 8 | **0** | différence en deux temps (P8.2187) |
| 8C0629F8 | `TObjEneBm5Wolf_state_approach` | 8 | **0** | même forme (P8.2187) |
| 8C02EDF8 | `TProtocol::send_chara_data_v2` | 259 | **0** | constructeurs de membres (P8.2190) |
| 8C02EF5C | `TProtocol::send_update_chara_data_v2` | 261 | **0** | même forme (P8.2190) |
| 8C030110 | `TProtocol::cmd_02_handler` | 335 | **0** | membre `MeetUser`, constructeur vide (P8.2190) |
| 8C252058 | `TObjTombstone::build_text_lines` | 217 | **0** | date signée (P8.2183) |
| 8C24FC54 | `battle_send_score_6x7D` | 168 | **0** | accesseurs et `inline_depth(2)` (P8.2184) |
| 8C24D2AC | `TObjHotEyeLine::update` | 21 | **0** | échange sur le vrai type (P8.2185) |
| 8C0FE010 | `__ct__10TOMineTrap` | 116 | **0** | copies depuis `&pos` (4, P8.2189), accesseurs (P8.2182) |
| 8C15231C | `TBoss3VoloptP02_load_assets` | 7 | **0** | compteur et temporaire propres à la boucle (P8.2188) |
| 8C1E7C88 | `TObjWarpBoss_load_assets` | 58 | **0** | accesseurs et globale relue (P8.2182) |
| 8C1ECC64 | `player_phase_technique_update` | 55 | **0** | locale de trop dans la fonction déroulée (P8.2191) |
| 8C1EAADC | `player_phase_attack1_local_update` | 114 | **0** | P8.2191, puis lecture morte `(void)fl` (P8.2192) |
| 8C1EC938 | `sub6x47_handler` | 33 | 33 | lectures mortes à chaque instruction |
| 8C1ED4DC | `sub6x33_handler` | 32 | 32 | méthode `set`, constructeur à liste (96), paire membre, zéro nommé ; un pointeur lu à vide : 26, non gardé |
| 8C1ED880 | `sub6x49_handler` | 26 | 26 | lectures mortes à chaque instruction |
| 8C062018 | `TObjEneBm5Wolf_state_stare` | 27 | 25 | environ 40 formes de l'aide de visée |
| 8C063E68 | `TObjEneBm5Wolf_state_arc_run` | 27 | 25 | mêmes formes |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 | 6 | recherche inline (175), `operator==` à deux niveaux, `switch` (101) |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | 5 | temporaire nommé, partagé ou en bloc, constructeur appelé à la main |
| 8C251E78 | `TObjTombstone::drop_item` | 230 | 230 | environ 45 formes ; un seul écart réel |
| 8C243FBC | `cmode_update_stage_best_time` | 9 | 9 | environ 35 formes du décodage |
| 8C0790B4 | `__ct__17TObjEneDarkGunner` | 45 | 37 | `bp_index` copié dans `k` pour deux index ; environ 90 autres formes |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 | 740 | environ 27 formes ; un seul écart réel |
| 8C016340 | `TLobby_make_team_handle_input` | 29 | 29 | aides inline, cinq types de paramètre, ternaire (110 à 114) |

Les commentaires des 12 `near` restantes ont une entrée « Phase 104 ».

## Bilan forme par forme

| Forme | Gains |
|---|---:|
| Structure relue sur l'image (`break`, ternaires, source des copies) | 3 |
| Accesseurs inline du modèle ou des compteurs (P8.2182, P8.2184) | 4, plus 1 en second |
| Constructeurs de membres (P8.2186, P8.2190) | 4 |
| Vrai type (date signée, structure échangée) | 2 |
| Différence en deux temps (P8.2187) | 2 |
| Compteur et temporaire propres à une boucle (P8.2188) | 1 |
| Source de la fonction déroulée (P8.2191) | 1 |
| Lecture morte (P8.2192) | 1 (en second, après P8.2191) |
| permute.py (3 min) | 0 sur 3 |

permute.py (`--jobs 2`, 3 min) : 8C251E78 (44 octets, code différent), 8C062018 (5 octets, mais avec un
`#pragma opt_propagation` ajouté par l'outil : interdit, non retenu), 8C0790B4 (37 octets, forme reprise
au propre). Les lectures mortes ont été insérées par script à chaque instruction de sept `near` (une
passe chacune) : aucun gain.

## Impasses

- **`this` relu en dernier** (8C0790B4) : limite connue de docs/45 (paragraphe 9). Observé, non expliqué :
  retirer presque n'importe quelle instruction antérieure rend l'ordre de l'image.
- **`mov #-1,r0 ; add r0,rN`** (8C251E78) : vu ailleurs quand la soustraction est dans une boucle. Aucune
  forme ne le donne ici.
- **Créneau de `bra` vide à l'entrée d'une boucle** (8C0D1594, P8.2086) : déclencheur inconnu.
- **Visée `atan2f`** (8C062018, 8C063E68) : l'image charge la cible après le `fadd` de z. La même aide est
  juste dans 8C06219C et 8C0629F8 : la source des deux autres est sans doute un peu différente.
- **Registres permutés** (8C1EC938, 8C1ED880, 8C02DF90, 8C243FBC, 8C0CE0CC, 8C016340) : taille juste, mêmes
  instructions ou presque.

## Points à vérifier par l'agent principal

- `proofs.csv` : +18 lignes, non ajoutées ici (les 18 adresses à « **0** » du tableau).
- Lecture morte signalée par un commentaire : `(void)fl;` (8C1EAADC).
- `player_get_stand_motion` (P8.2191) : la même fonction est aussi appelée dans
  `units/TObjPlayer_8C01E5C0.cpp` (hors de ce lot). Une `near` de ce fichier pourrait en profiter.
- `LoginV2Pkt` (`TProtocol.cpp`) : 8C0303A0, déjà prouvée, est maintenant sous `inline_depth(4)` ; elle
  reste juste.
- Index de docs/45 : les ancres des lignes P8.2126 et P8.2127 ne correspondent pas à leur titre (liens
  morts). Lignes antérieures à ce lot, non modifiées.

## Auto-contrôle (graine 2026)

20 adresses du brief tirées au hasard (`random.seed(2026)`, `random.sample`), chacune recompilée
(`mw_compare.py`, la `near` seule passée en `@addr`) : **20/20 conformes** à la colonne « Après »
(11 `MATCH`, 9 écarts identiques) : 8C1ECC64, 8C063E68, 8C1B84D8, 8C0D1594, 8C251E78, 8C016340, 8C062018,
8C0CE0CC, 8C24D2AC, 8C1BA168, 8C02EF5C, 8C0CDCF0, 8C0790B4, 8C1B7F50, 8C030110, 8C243FBC, 8C1E7C88,
8C0629F8, 8C1EAADC, 8C02DF90.

## Usage

~0,75 M jetons (estimation, hors cache relu), ~170 appels d'outils, ~30 min d'après le journal.
