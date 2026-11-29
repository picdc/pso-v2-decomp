# Phase 83, lot 2 : access_ppp_tcp, première moitié (8C1F30F8-8C1FC1D7)

Spec : `specs/082-shc-2/` (US2). Worktree `phase83-2`.

## 0. Résumé

- **52 fonctions prouvées** à l'octet dans 7 fichiers de `tests/mwshc/shc/`, plus 7 `near`.
  48 par SHC 5.1r13, 4 par **mwshc** (`askdic.c`, P9.49).
- Options des îlots : `-fpu=single -macsave=0 -size` (P9.40, P9.41). `-macsave=0` est
  indispensable : sans lui, SHC sauve MACL dans chaque fonction qui fait `mul.l`.
- `dns.obj` (ntDns de `dns.lib` R10.1) : le texte de l'image est **celui de la bibliothèque** aux
  relocations près (0 mot différent hors relocations, 29 relocations). 14/18 prouvées.
- Le reste (ASK 8C1F30F8..8C1FA3F7, DHCP 8C1FA4CC..8C1FBB37) n'a pas de bibliothèque. Les bornes
  d'objet ont été trouvées par recherche de coupures (P9.48).
- docs/45 : P9.40 à P9.52 et 13 lignes d'index.
- `tools/run_proofs.sh` complet : 1 243 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.

## 1. Fichiers créés

| Fichier | Objet (adresses) | Prouvées | near |
|---|---|---|---|
| `dns.c` | `dns.obj` 8C1FBB38-8C1FC1D7 | 14 | 4 |
| `askdic.c` | `askdic.c` (mwshc) 8C1FA3F8-8C1FA4CB | 4 | 0 |
| `ask_api.c` | commandes ASK 8C1F5820-8C1F5AB7 | 22 | 0 |
| `ask_kana.c` | conversions de caractères 8C1F384C-8C1F3A83 | 6 | 2 |
| `ask_seg.c` | table des segments 8C1F9578-8C1F9673 | 3 | 1 |
| `ask_phrase.c` | `ask_phrase_freq` 8C1F3834 | 1 | 0 |
| `ask_width.c` | `ask_get_page_width`, `ask_get_line_width` 8C1F46B0 | 2 | 0 |
| **Total** | | **52** | **7** |

Tous portent `@unit-partial access_ppp_tcp`, `@addr` et `@sym` (noms de `symbols/globals.csv`
quand ils existent). Noms de fonctions : ceux de `symbols/functions.csv`, sans renommage.
`symbols/proofs.csv` n'est pas touché.

## 2. Objets de la moitié

Coupures (`cuts.py`, brouillon) : une adresse alignée sur 4 que ne franchit ni `bsr` vers un début
de fonction, ni branchement interne, ni référence au pool. Résultat :

| Plage | Octets | Fonctions | Contenu | État |
|---|---:|---:|---|---|
| 8C1F30F8-8C1F3833 | 1852 | 11 | scores de phrases | non tenté |
| 8C1F3834-8C1F384B | 24 | 1 | `ask_phrase_freq` | prouvé |
| 8C1F384C-8C1F3A83 | 568 | 8 | conversions JIS/demi-chasse | 6/8 |
| 8C1F3A84-8C1F46AF | 3116 | 29 | candidats | non tenté |
| 8C1F46B0, 8C1F46B4 | 4+4 | 2 | largeurs (rend 72) | prouvé |
| 8C1F46B8-8C1F4B0F | 1112 | 5 | lecture | non tenté |
| 8C1F4B10-8C1F50AF | 1440 | 12 | affichage, apprentissage | non tenté |
| 8C1F50B0-8C1F55AF | 1280 | 6 | romaji | non tenté |
| 8C1F55B0-8C1F581F | 624 | 4 | connexions | non tenté |
| 8C1F5820-8C1F5AB7 | 664 | 22 | API (`ask_dispatch`) | 22/22 |
| 8C1F5AB8-8C1F5D53 | 668 | 14 | nœuds, `ask_dispatch` + `caseD_f` | non tenté |
| 8C1F5D54-8C1F6673 | 2336 | 17 | cas du `switch` de `ask_dispatch` | voir §5 |
| 8C1F6674-8C1F775B | 4328 | 62 | dictionnaire utilisateur | non tenté |
| 8C1F775C-8C1F7B63 | 1032 | 14 | codes SJIS/JIS | impasse (§5) |
| 8C1F7B64-8C1F8F63 | 5120 | 32 | dictionnaire système | non tenté |
| 8C1F8F64-8C1F9577 | 1556 | 9 | `comkan_*` (API ask.pdf) | non tenté |
| 8C1F9578-8C1F9673 | 252 | 4 | segments | 3/4 |
| 8C1F9674-8C1FA3F7 | 3460 | 19 | analyse | non tenté |
| 8C1FA3F8-8C1FA4CB | 212 | 4 | `FAskRom_*` (mwshc) | 4/4 |
| 8C1FA4CC-8C1FBB37 | 5740 | 39 | DHCP (ntDhc 1.09) | impasse (§5) |
| 8C1FBB38-8C1FC1D7 | 1696 | 18 | `dns.obj` (ntDns) | 14/18 |

Chaînes de version dans l'image : `ntAsk Ver 1.07 Build:Jun 16 2000`, `ntDhc Ver 1.09 Build:Nov 08
2000`, `ntDns Ver 1.07 Build:Apr 27 2000`, `ntDic Ver 1.05 Build:Jun 27 2001`. Le code DNS est
pourtant identique à `dns.obj` de R10.1 (chaîne « ntDns Ver 1.05 Build:Dec 24 1999 »).

## 3. Version et options (P9.7)

- `dns.c` : 5.1r03, 5.1r04, 5.1r08, 5.1r11, 5.1r13 identiques (14/18). 5.0r26 à 5.1r01 : 1/18.
- `ask_api.c` : 5.0r31 à 5.1r13 identiques (22/22), avec ou sans `-size`.
- `ask_kana.c` : 5.0r31 à 5.1r13 identiques (6/8).
- Options testées sur `dns.c` : `-size` (retenue, 13 → 14 et 9 → 1 octet sur `ADNS_LookUp`),
  `-speed` (les statiques sont mises en ligne, le fichier ne se compare plus), `-nospeed`,
  `-noinline`, `-loop` (11/18), `-noloop`, `-debug`, `-goptimize`, `-fpu=double`, `-case=table`,
  `-division=cpu` (sans effet), `-rtnext` (6/18).
- `askdic.c` est du mwshc (P9.49) : un autre compilateur dans l'îlot.

## 4. Faits établis

- **dns.obj** : huit entrées de 0xC24 octets en .bss+0x400 = 8C503480 (`dns_slots`) : actif +0,
  poignée UDP +2, état 0/1/2 +4, adresse +8, port +0xC, paquet de 0x800 +0xE, longueur reçue +0x810,
  échéance +0x814, nom +0x818 (0x400 octets), identifiant +0xC18, essais +0xC1C, serveur +0xC20.
  Le .bss commence par le domaine par défaut (8C503080, 0x400 octets), puis requête 0x800
  (8C5095A0), serveurs (8C509DA0), état (8C509DA8), serveur courant (8C509DAC). Délais en .data
  8C337E90 : {5000, 15000, 30000, 5000, 15000, 30000}.
- **dns_udp_callback** : nh == 0 demande le tampon (`prm->usrbuff = p->packet` si l'état est 1 et
  si adresse et port concordent) ; nh != 0 signale la réception (état 2, longueur).
- **ADNS_LookUp** : au troisième essai, bascule de serveur (`server = 1 - server`) sauf si un seul
  serveur ; -6 au sixième. Réponse acceptée si identifiant égal, QR=1, opcode 0, rcode 0 ; premier
  enregistrement A/IN copié ; le serveur qui a répondu devient le serveur courant.
- **ASK** : `ask_dispatch` (8C1F5C28) reçoit un tableau de longs {commande, arguments…}, commandes
  15 à 40 (cohérent avec les notes de `sdk-analysis-names.csv` : 0x13, 0x1C, 0x20, 0x25…).
- **Segments** : 80 entrées de 0x1C octets en 8C500AA0 (id, mots, phrases, candidats, compte, six
  octets signés).

## 5. Impasses et formes essayées

- **`dns_udp_callback`** (9 o) : registres r2/r3/r1 de la branche nh != 0. Essais : nh `short`,
  affectation dans le test, ordre des deux écritures, if/else inversé.
- **`dns_encode_label`** (20 o) : r13/r14 échangés. Essais : caractère et résultat séparés ou
  confondus, ordre des déclarations, `while (1)`, `*d++ = *s++`.
- **`ADNS_Initialize`** (34 o) : l'image garde le domaine dans r4 et range le début de boucle en
  @(8,r15). Essais : boucle par pointeur ou indice, pointeur local initialisé ou recalculé.
- **`ADNS_GetTicket`** (11 o) : ordonnancement de l'appel `strcpy` (adresse dans r1, `add r3,r4`
  dans le créneau). Essais : déclarations, test inversé, `dns_slots + t`, prototypes de `strcpy`.
- **`ask_symbol_to_jis`** (26 o, même taille) : r0/r1 échangés. Essais : variable `ch` (char,
  int, avant ou après), while/for, résultat en variable, comparaison inversée, `char` signé.
- **`ask_jis_to_hankaku`** (2 o) : masque 0x4000 en r2 au lieu de r3. Essais : `if` imbriqués,
  accolades, type de `t`, ordre des déclarations.
- **`ask_seg_clear_range`** (9 o) : r6/r7. Essais : fin avant début, indice, ordre des
  déclarations, arithmétique de pointeur.
- **Objet 8C1F775C-8C1F7B63** (codes SJIS) : 7 fonctions écrites, 0 correspondance. `ask_is_sjis_char`
  garde ses variables dans r13/r14 dans l'image, SHC 5.1r13 les range sur la pile, quelles que
  soient les options (P9.52) ; la taille fausse décale tous les pools. `ask_is_sjis_lead` et
  `ask_sjis_row_class` (switch) ne diffèrent plus que par les déplacements de pool. Non versé.
- **DHCP** : `dhc_init` et `dhc_get_mac_address` écrites ; l'image range `mac` et le résultat de
  `DL_GetIfEntry` sur la pile, SHC 5.1r13 les garde dans r13 (5.0r26 à 5.1r13 essayées). Non versé.
- **`caseD_*`** : ce sont des cas du `switch` de `ask_dispatch`, pas des fonctions C. Une preuve
  `@addr` par cas est impossible ; il faudrait prouver `ask_dispatch` entière (8C1F5C28..~8C1F6670).
- Non tentés faute d'usage : scores (8C1F30F8), candidats, lecture, romaji, dictionnaires,
  `comkan_*`, analyse.

## 6. Points à vérifier par l'agent principal

- **askdic.c est du mwshc** dans `tests/mwshc/shc/` (pas de `@compiler`). Le déplacer dans
  `tests/mwshc/` si la convention l'exige ; `run_proofs.sh` le compile déjà avec mwshc.
- **Globales** : `adns_query_id` (8C509DAC) est le serveur courant (0 ou 1), pas un identifiant.
  `adns_init_name` (8C503080) fait 0x400 octets, pas 256. `str_excl_excl_sp` (8C294DB0) est une
  table de 45 paires {u16 code, u8 valeur} (`ask_symbol_lookup`), pas une chaîne. `ask_segment_table`
  (8C500AA0) : 80 × 0x1C octets. Noms locaux aux preuves : `ask_hankaku_table` (8C294CF2),
  `ask_rom_data` (8C296274) ; `ask_rom_remaining` (8C501D00) est une structure {reste, position}.
- `functions.csv` : les tailles de l'îlot excluent les pools ; `dhc_build_request` contient des
  cibles `bsr` non listées (8C1FB768, 8C1FB788).
- `@unit-partial` seulement : aucun objet complet sauf `ask_api.c` (22/22), `askdic.c` (4/4),
  `ask_phrase.c` et `ask_width.c`, qui sont des objets entiers ; l'agent principal peut décider de
  les déclarer complets.

## 7. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1243 as expected: 1243 failed: 0
  errors: 0` ; `recompiled 13327` ; 30 contre-épreuves ; relocations 60 463 / 61 840.
- `python3 tools/check_proofs_symbols.py -v` : 13 292 fonctions prouvées, **0 contradiction**,
  0 exception périmée.

## 8. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 52 (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse et nom) et recomparées : **20/20** conformes (nom identique,
`MATCH`). Tirage : `dns_skip_name`, `ask_convert_start`, `ask_extend_segment`,
`ask_seg_table_reset`, `ask_kana_code`, `dns_udp_send`, `FAskRom_Open`, `ask_candidate_hankaku`,
`ask_candidate_zenkaku`, `ask_next_segment`, `ask_select_candidate`, `ask_candidate_katakana`,
`ask_takes_dakuten`, `ask_init_cmd`, `ask_candidate_hiragana`, `ask_dic_close_cmd`,
`FAskRom_Close`, `dns_get_time`, `dns_close`, `ask_seg_entry_clear`. Les numéros de commande
d'`ask_api.c` concordent avec les notes de `sdk-analysis-names.csv`.

## 9. Usage

Environ 0,6 M jetons (estimation), dominés par les essais de formes et la lecture des
désassemblages.
