# Phase 92, lot 2 : SHC, `access_ppp_tcp` (ASK, DHCP) et `hitachi_libc` jamais tentés

Spec : `specs/091-target-2/`. Worktree `phase92-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -size` (`-macsave=0` pour les fichiers ASK). Choix de l'utilisateur : « ciblé »,
seulement des fonctions jamais tentées, pas de reprise d'impasse. Aucun script Ghidra.

## 0. Résumé

- **13 fonctions prouvées à l'octet** dans 4 fichiers nouveaux de `tests/mwshc/shc/`
  (`@unit-partial access_ppp_tcp`) : 12 du brief et `dhc_get_lease_times` (8C1FAAAE, même îlot,
  hors brief car citée en `@sym` dans `units/str_0.cpp`).
- **2 near** : `ask_score_rule_attached` (3 octets), `dhc_build_discover` (P9.346).
- `hitachi_libc` : 0 sur 15. Huit sont de l'assembleur ou des fragments (§3.2), les autres sont des
  objets flottants ou longs non tentés.
- Méthode : recherche des **îlots de pool** (P9.446) : une suite de fonctions dont les pools et les
  `bsr` restent internes se prouve hors du reste de l'objet.
- docs/45 : **P9.440 à P9.446** et 7 lignes d'index (après la ligne P9.410).

## 1. Fichiers et chiffres

| Fichier | Plage | Prouvées | near |
|---|---|---:|---:|
| `ppp_dhc.c` | DHCP 8C1FA9F4-8C1FAAFB + 8C1FB4A0 | 6 | 1 |
| `ask_candnew.c` | candidats 8C1F3E08-8C1F3F5B | 3 | 0 |
| `ask_score_rules.c` | scores 8C1F3574-8C1F3833 | 1 | 1 |
| `ask_analysis.c` | analyse 8C1F9F64, 8C1FA31C-8C1FA3F7 | 3 | 0 |
| **Total** | | **13** | **2** |

Prouvées : `dhc_ifconfig_up`, `dhc_ifconfig_down`, `dhc_udp_open`, `dhc_udp_send`,
`dhc_udp_close`, `dhc_get_lease_times` ; `ask_raw_candidate`, `ask_new_candidate`,
`ask_copy_sjis_n` ; `ask_score_rule_affix` ; `ask_phrase_insert`, `ask_is_split_char`,
`ask_is_punct_byte`.

Par objet du brief : `access_ppp_tcp` 12/96 (+1 hors brief) ; `hitachi_libc` 0/15.

`ask_score_rules.c` recopie `ask_score_rule_nouns` (prouvée dans `ask_score_leaf.c`) sans étiquette :
l'îlot commence à 2 mod 4. `symbols/proofs.csv` n'est pas touché.

## 2. Faits établis

- **Îlots** (calcul au brouillon sur le flot de contrôle, pools visés par `mov.l/mov.w @(disp,pc)`
  et cibles `bsr`) : sans `bsr` externe, seuls restent 8C1F35F6-8C1F3833, 8C1F3E08-8C1F3F5B,
  8C1FA31C, 8C1FA3A8, 8C1FA9F4-8C1FAAFB, 8C1FB4A0, 8C1FB63C-8C1FB947, 8C1FA4CC-8C1FA647 et
  les `caseD_*` (cas du switch de `ask_dispatch`, non prouvables seuls). Tout le reste du brief
  dépend d'un objet entier (pools partagés et `bsr` lointains).
- **DHCP** : enveloppes de `AT_apiCall` avec les structures de `at_api.h` (IFCONFIG 0x4105, IFDOWN
  0x4106, UDP_OPEN 0x4120, UDP_SEND 0x4121, UDP_CLOSE 0x4113), sortie NULL. Signatures :
  `dhc_udp_open(addr, yport, mport, receiver)`, `dhc_udp_send(nh, addr, port, len, buf)` (5e
  argument en pile), `dhc_get_lease_times(&lease, &timeout, &rebind)` rend 0 en état 3, 4 ou 5,
  sinon -1. `dhc_state` est relu à chaque test (P9.445).
- **Candidats** : nœud de 20 octets (drapeau +0, texte +1 sur 5 octets, longueur +6, classe +7,
  référence +8, mots +12/+14, suivant +16). Le mot source a deux mots +0/+2, une classe +4 et le
  texte en +5. `ask_new_candidate` découpe le texte en 4 puis 14 octets, bit 0 = suite ; échec :
  `ask_free_list_10(*first)` et 0. `ask_copy_sjis_n` ne coupe pas un caractère SJIS.
- **Affixe** : bonus selon la classe 0..8 et la classe suivante, 15 ou 20, ajouté avec le 5e
  argument (`bonus + s + k`). Le pool 8C1F3782 au milieu de l'affixe contient les littéraux de
  l'attache.
- **Analyse** : liste de phrases triée par longueur décroissante (suivant +12) ; caractères de
  coupure (13 seconds octets, désactivés si `ask_analyze_mode` vaut 1 ou 2) ; ponctuation ASCII et
  0x98/0x9B/0x9C sous 0xA0.

## 3. Impasses et formes essayées

### 3.1 access_ppp_tcp

- **`ask_score_rule_attached`** (near, 296 octets contre 296) : seul le retour `s` du groupe C1/E1
  diffère (`bra 8C1F3714 ; mov r7,r0` dans l'image, `bra 8C1F3712 ; nop` ici). Essais : `return`
  ou `s +=`, ternaire du cas C8 (retenu), `goto plus5`, `else if` (retenu sur C8 et C4), deux `if`
  pour `s + 18` (retenu), `goto out`, `if/else` autour du `return s`, ordre et `register` des
  locales.
- **`dhc_build_discover`** (near, 408 contre 416) : l'image garde l'adresse de `dhc_mac_address`
  en pile entre les deux `memcpy` ; SHC 5.1r13 recharge le littéral, ou donne r10 à un pointeur
  local. Même famille que P9.346/P9.52. Essais : pointeur local (quatre ordres), `register p`.
- **Non tentés, raisons** : `dhc_build_request`/`dhc_build_release` (îlot 8C1FB63C) ont le même
  rangement en pile de l'adresse MAC (`mov.l r5,@(4,r15)` en 8C1FB68E, `mov.l r5,@r15` en
  8C1FB874) ; `dhc_get_mac_address` (îlot avec `dhc_init`, P9.52) ; `dhc_start` à
  `dhc_parse_ack` dépendent de `dhc_poll` par `bsr` et du pool en 8C1FA778/8C1FA99E ; objets des
  candidats, du dictionnaire et des segments : pools partagés et `bsr` vers 8C1F7FB2, 8C1F332C… ;
  `ask_word_list_insert` porte un pool d'autres fonctions après son premier `bra` ;
  `ask_pos_from_user` partage son pool avec une adresse de `caseD_1e` ; `ask_seg_bracket_span`
  ferme un objet dont le pool est commun.

### 3.2 hitachi_libc

- **Assembleur** (registres d'appel r0/r1/r2 non C) : `__bfsbu`, `__bfslu`, `__bfswu`, `_bfxbu`
  (aides de champs de bits), `_setjmp`, `longjmp`, `_quick_strcpy1`. Non compilables par SHC.
- **Fragment** : `xtostr_round_digits` (8C13064E) est dans `_xtostr` (membre de 0x768 octets,
  8C12FF50-8C1306B7) : pas une fonction.
- **Non tentés** (taille, flottants) : `_in_fmods` (unions flottant/long en pile, 244 octets avec
  le pool), `__in_coss`, `_in_exps`, `_log10` et ses deux statiques `FUN_8c12f09a`/`FUN_8c12f218`
  (objet `__log10` de 744 octets, `bsr` internes), `_xti` (724).

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 13 preuves nouvelles (adresses du §1).
- `dhc_get_lease_times` (8C1FAAAE) n'était pas dans le brief : prouvée car dans le même îlot.
- `globals.csv` : `dhc_state` (8C501D20) est relu comme une `volatile` ; 8C503028
  `dhc_last_tick` reçoit `TIMER_GetCounter()` puis sert d'identifiant de transaction
  (`dhc_xid` = valeur octets inversés) : le nom « last_tick » est à relire.
- Signatures : `ask_raw_candidate(int len)`, `ask_new_candidate(word, ref, len, first, last)` rend le
  premier nœud ou 0, `ask_copy_sjis_n(dst, src, n)` rend le nombre copié,
  `ask_score_rule_affix(a, b, c, s, bonus)`, `ask_phrase_insert(list, ph)` rend la tête.
- `functions.csv` : `xtostr_round_digits` est un morceau de `_xtostr`.
- P9.442 n'est observé que sur une near.

## 5. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1334 as expected: 1334 failed: 0
  errors: 0` ; `recompiled 14013` ; 30 contre-épreuves ; relocations 64 205 / 65 654.
- `python3 tools/check_proofs_symbols.py -v` : 13 972 fonctions prouvées, **0 contradiction**,
  0 exception périmée.
- Aucun processus laissé en cours ; brouillon hors du dépôt.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés parmi les 35 `@addr`, `near` et `@sym` des quatre fichiers (`random.seed(2026)`,
`random.sample`), relus contre `functions.csv` et `globals.csv` : **20/20 conformes** (`memcpy`
nommé `r11.libsh4nlfzn.a._memcpy`, préfixe retiré par le comparateur).

## 7. Usage

Environ 0,5 M jetons (estimation), ~120 appels d'outils, ~1 h 30. Coût dominé par
`ask_score_rule_attached` (sept tours de variantes au brouillon, au plus 32 compilations chacun).
