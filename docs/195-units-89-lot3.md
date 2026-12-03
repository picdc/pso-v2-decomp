# Phase 92, lot 3 : unités ciblées (fonctions jamais tentées)

Spécification : `specs/091-target-2/`. Choix « ciblé » : seulement des fonctions jamais tentées,
de la plus petite à la plus grande, sans reprise d'impasse. Travail non correspondant mais
documenté. Motifs nouveaux : P8.1860 à P8.1866 (docs/45).

## 1. Bilan par unité

Tailles : octets de code selon `symbols/functions.csv` ; entre parenthèses, la taille compilée
selon mw_compare (pool compris).

| Unité | Fichier | Nouvelles preuves | Octets | Nouveaux near | Statut de l'unité |
|---|---|---|---|---|---|
| gap_8C26B124 | `units/gap_8C26B124.cpp` (nouveau) | 1 | 44 (52) | 0 | `@unit-partial` |
| gap_8C23FCA0 | `shc/ntinf_inf.c`, `shc/sg_dpldr.c` (nouveau) | 3 | 242 (296) | 0 | `@unit-partial` |
| TItemDrop / gap_8C21A2E8 | `units/TItemDrop.cpp` | 2 | 712 (840) | 0 | `@unit-partial` |
| TQuestThread | `units/TQuestThread.cpp` | 2 | 974 (1256) | 0 | inchangé |
| TChallenge | `units/TChallenge.cpp` | 0 | 0 | 3 (858 octets) | inchangé |
| TWindowSubItem | `units/TWindowSubItem.cpp` | 1 | 1512 (1992) | 0 | **`@unit`** (complète) |
| **Total** | | **9** | **3484 (4436)** | **3** | |

## 2. Statut par fonction

| Adresse | Nom | Taille | Statut | Remarque |
|---|---|---|---|---|
| 8C26B4AC | lobby_name_received | 44 | MATCH | boucle de mise à zéro, `strncpy` 16, octet 16 à 0 |
| 8C23FCDC | str_split_comma_space | 122 | MATCH | SHC 5.1r13 ; casts `(Sint32)` (P8.1864) |
| 8C23FD5C | boot_external_binary | 112 | MATCH | SHC 5.1r13, premier essai |
| 8C23FDCC | ntLDBrowser | 8 | MATCH | SHC 5.1r13, appel terminal |
| 8C21A0E8 | item_drop_generate_unit | 310 | MATCH | `break` de sortie (P8.1860) |
| 8C21A2E8 | item_drop_apply_mode_restrictions | 402 | MATCH | `inline_depth(2)` (P8.1861), `%=` (P8.1862) |
| 8C173C68 | TQuestThread::run_task | 440 | MATCH | `parent = m_up` hissé (P8.1865) |
| 8C174030 | TQuestThreadBoard::run_task | 534 | MATCH | aide inline à retour précoce (P8.1863) |
| 8C1A343C | TWindowSubItem::run_task | 1512 | MATCH | 1992 octets compilés ; `return` en état 19 (P8.1866) |
| 8C244134 | cmode_update_total_best_time | 206 | near, 6 octets | clé décalée dans un temporaire |
| 8C243AA4 | cmode_validate_saved_record | 312 | near, 12 octets | même cause |
| 8C243FBC | cmode_update_stage_best_time | 340 | near, 18 octets | même cause |

La fonction existante item_drop_rare_allowed (8C21A284) passe à « déclarer puis initialiser ».
Sa preuve correspond toujours. cmode_decode_obfuscated_value_raw (near 8C2438C4) prend la forme
`lo16l` du fichier, sans changer d'état.

## 3. Fonctions écartées

- program_entry_start 8C010000 : assembleur écrit à la main (nop, réglage du CCR, jmp).
- tm_format_asctime 8C23A0D4 : déjà tentée (docs/147), bibliothèque d'un autre compilateur.
- TWindowKeyBoardSoft 8C1E0158 et 8C1E01F8 : near connus (docs/173, 174, 191, 193).
- game_mode_offline_init 8C0E7AB4 : impasse de docs/87.
- word_select_data_load 8C20AD64 (1228 octets, TWindowDD.cpp) : non tentée, faute de budget.
- TWindowSubComCard_run_task 8C1D2C04 (3418 octets) : non tentée, faute de budget.

## 4. Impasses et formes essayées

- **Clé cmode (8C243AA4, 8C244134, 8C243FBC)** : même écart que P8.425. L'image décale la clé
  dans le registre final ; mwshc la décale dans un temporaire. Formes essayées : `lo16l` inline
  (meilleure, gardée), masque `& 0xFFFF` direct, `(unsigned short)`, `(short)` puis masque,
  `make_obfuscation_key` dépliée (308 octets, rejetée) ou appelée. `inline_depth(3)` placé
  avant make_obfuscation_key pour qu'elle reste appelée.
- **TWindowSubItem::run_task, état 19** : `switch (n)`, ternaire, variable d'état temporaire,
  `else if (n < 1)`, `return` dans chaque branche : tous à 120..265 octets d'écart. Seul `return`
  après le `if/else` correspond.
- **TWindowSubItem::run_task, aides** : sans `auto_inline off` autour de 8C1A3200..8C1A32A8, ces
  aides sont dépliées (2400 octets). L'image les appelle par `jsr`.
- **str_split_comma_space** : sans casts, `p - s` va dans un temporaire de pile ; sans copie
  locale de `str`, le prologue est dans le mauvais ordre. strnchr reste near (pool après elle).

## 5. Exécutions de permute.py

Toutes en `--jobs 2 --max-minutes 3`, sous `timeout`.

| Fonction | Départ | Fin | Résultat |
|---|---|---|---|
| 8C21A2E8 | 1 octet | 1 octet (3000 essais) | rien ; correspondance trouvée ensuite à la main |
| 8C244134 | 6 octets | 6 octets (3000 essais) | rien |
| 8C1A343C | 252 octets | arrêtée avant la fin | correspondance trouvée à la main pendant l'exécution |

## 6. Points à vérifier

- globals.csv nomme 8C34D6B4 `lobby_name_received_flag`. Le code l'atteint comme
  `lobby_name_buffer[16]` : même octet, deux noms.
- L'unité gap_8C23FCA0 mêle la fin de l'objet ntInf (strnchr, str_split_comma_space) et l'objet
  sg_dpldr (boot_external_binary, ntLDBrowser). La frontière est à revoir.
- 8C21A2E8 est rangée dans l'unité gap_8C21A2E8, contiguë à TItemDrop ; elle est prouvée dans
  `units/TItemDrop.cpp` (note d'hypothèse dans l'en-tête).
- TWindowSubItem_run_task : 1512 octets selon functions.csv, 0x7CC (1996) selon l'image.
  La taille de functions.csv est à corriger (non fait : symbols/ hors périmètre).
- TWindowSubItem : `state` passe en `unsigned char` (extu.b de l'image). TItem gagne un virtuel
  en +0x90 (nombre d'objets d'une pile), nommé `get_stack_count` par hypothèse.
- L'item du test « area < 0x84 » de 8C21A0E8 est toujours vrai dans l'image ; gardé tel quel.

## 7. Auto-contrôle (20 entrées tirées, graine 2026)

Tirage `random.seed(2026)` puis `random.sample` parmi les 193 étiquettes `@addr` et `near` des
sept fichiers touchés. Contrôle : mw_compare doit dire MATCH pour un `@addr`, et pas MATCH pour un
`near`.

| Adresse | Nom | Fichier | Étiquette | mw_compare | Bilan |
|---|---|---|---|---|---|
| 8C23F396 | ntInfGetNetworkAccessInfo2 | ntinf_inf.c | @addr | MATCH | OK |
| 8C219EF4 | item_drop_unit_star_tables_free | TItemDrop.cpp | @addr | MATCH | OK |
| 8C1748C8 | TObjItemOKWindow ctor | TQuestThread.cpp | @addr | MATCH | OK |
| 8C242E20 | TChallenge ctor | TChallenge.cpp | @addr | MATCH | OK |
| 8C2443E4 | cmode_mark_retry_closed | TChallenge.cpp | @addr | MATCH | OK |
| 8C23F18C | ntInfGetPopPasswd | ntinf_inf.c | @addr | MATCH | OK |
| 8C23FCA0 | strnchr | ntinf_inf.c | near | non compilée | OK |
| 8C2439D4 | cmode_encode_string | TChallenge.cpp | @addr | MATCH | OK |
| 8C2437D4 | cmode_make_obfuscation_key | TChallenge.cpp | @addr | MATCH | OK |
| 8C243310 | TChallenge::refresh_stage_records | TChallenge.cpp | @addr | MATCH | OK |
| 8C173954 | TQuestThread ctor | TQuestThread.cpp | @addr | MATCH | OK |
| 8C2434B8 | cmode_spawn_tombstones | TChallenge.cpp | @addr | MATCH | OK |
| 8C2431D4 | TChallenge::sync_records | TChallenge.cpp | @addr | MATCH | OK |
| 8C1A4078 | TWindowSubItem_apply_purpose_choice | TWindowSubItem.cpp | @addr | MATCH | OK |
| 8C174B68 | TQuestThread_is_list_confirmed | TQuestThread.cpp | @addr | MATCH | OK |
| 8C1A434C | TWindowSubItem_sync_help_item | TWindowSubItem.cpp | @addr | MATCH | OK |
| 8C2437B4 | cmode_mark_solo_window_closed | TChallenge.cpp | @addr | MATCH | OK |
| 8C173FB4 | TQuestThreadBoard dtor | TQuestThread.cpp | @addr | MATCH | OK |
| 8C218DCC | TItemDrop_create | TItemDrop.cpp | @addr | MATCH | OK |
| 8C26B4AC | lobby_name_received | gap_8C26B124.cpp | @addr | MATCH | OK |

20/20 conformes.

## 8. Vérifications finales

- `tools/run_proofs.sh` complet depuis le worktree : 1332 fichiers, 0 échec, 0 erreur.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction, 0 exception périmée.
- symbols/ non modifié ; symbols/proofs.csv non mis à jour (à faire à l'intégration).
