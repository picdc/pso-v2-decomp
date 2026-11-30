# Phase 85, lot 1 : access_ppp_tcp, objets R10.1 identiques (slhc, ppplcp, pppipcp)

Spec : `specs/084-mix-2/` (US1). Worktree `phase85-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -size` (docs/45 P9.1, P9.41, P9.62) ; `-macsave=0` pour `slhc` (seul objet qui
multiplie, `mulu.w` sans sauvegarde de macl).

## 0. Résumé

- **48 fonctions prouvées à l'octet**, 5 654 octets (pools compris), en **3 fichiers**
  `tests/mwshc/shc/` (`@unit-partial access_ppp_tcp`). 8 fonctions restent `// near`, toutes de même
  taille que l'image ou à deux octets près, avec leur écart.
- **Objet complet** : `slhc` (8/8, 2 288 octets, 41 relocations sur 41).
- **Objets presque complets** : `ppplcp` 19/24, `pppipcp` 21/24.
- **docs/45** : P9.140 à P9.149 et 10 lignes d'index (après la ligne P9.125).
- **Non tentés** (usage) : `pppcon`, `pppchap` (désassemblé et lu en partie, §4), `ppp`, `pppapi`,
  `pk_drv`, `mdmAPI_`, le reste de `mdm_scif_*`. Les objets partiels `pppfsm`, `ppppap`, `tcphdr`,
  `mdmDDAL_` ne sont pas repris.

## 1. Méthode

- Membre R10.1 désassemblé au brouillon (`sh-elf-objdump -dr --adjust-vma=<adresse>`, P9.112) :
  bornes, relocations nommées, sections. `.data` et `.rodata` du membre lus pour les tables
  (`fsm_constant_s`, valeurs par défaut, longueurs d'options). Rien de ces sorties n'est versé.
- Source de départ : KA9Q NOS (`slhc.c`, `ppplcp.c`, `pppipcp.c`), puis adaptations d'ACCESS lues
  dans le code.
- Outils du brouillon : `var.py` (variante textuelle, une compilation) et `sd.py` (diff des deux
  désassemblages avec registres masqués, par `tools/mw_compare.py` importé, sans le modifier).
  `tools/permute.py` lancé trois fois (2 à 4 minutes) : aucun gain retenu.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | Octets | Relocations | near |
|---|---|---:|---:|---:|---|
| `ppp_slhc.c` | `slhc` 8C203724-8C204013 | 8/8 | 2 288 | 41/41 | — |
| `ppp_ppplcp.c` | `ppplcp` 8C2024F4-8C203173 | 19/24 | 1 562 | 27/28 | `pp_lcp_check`, `pp_lcp_request`, `pp_lcp_ack`, `pp_lcp_nak`, `PP_dolcp_open` |
| `ppp_pppipcp.c` | `pppipcp` 8C20188C-8C2024F3 | 21/24 | 1 804 | 30/31 | `pp_ipcp_check`, `pp_ipcp_request`, `pp_ipcp_ack` |
| **Total** | | **48** | **5 654** | **98/100** | 8 |

Noms : ceux de `symbols/functions.csv` (préfixe `r10.libppp.a._` retiré par le comparateur).
`symbols/proofs.csv` n'est pas touché.

Noms locaux aux preuves (`@sym`) : `pp_slhc_comp` (8C514088, slcompress), `pp_slhc_rstate`
(8C5140C0), `pp_slhc_tstate` (8C514980), `pp_lcp_data` (8C513F68, lcp_s), `lcp_default`
(8C337FE0), `lcp_negotiate` (8C337FF8), `option_length` (8C337FFA), `pp_ipcp_data` (8C513EA8,
ipcp_s), `ipcp_negotiate` (8C337FCC), `ipcp_option_length` (8C337FCE). Repris de `globals.csv` :
`slhc_decode_hdr`, `slhc_type_byte`, `pp_slhc_buffer`, `pp_lcp_value`, `pp_lcp_option_type`,
`pp_ipcp_addr`, `pp_ipcp_option_type`, `ppp_ipcp_option_table`.

## 3. Faits de source

- **slhc** : `slhc.c` de KA9Q (Van Jacobson). `slcompress` statique (.bss+8, 56 octets : tstate,
  rstate, tslot_limit +8, rslot_limit +9, xmit_oldest +10, xmit_current +11, recv_current +12,
  flags +13, dix compteurs +16..+52), deux tables de 16 `cstate` de 140 octets {this +0, next +4,
  cs_ip +8, cs_tcp +72} (.bss+0x40 et +0x900), `new_seq` statique (.bss+0x11C0, 16 octets).
  `PP_slhc_init(int16, int16)` sans callocw, `PP_slhc_free` vide. `pull16`/`pullchar` en macros sur
  .bss+0 et +4. `PP_slhc_remember` sans test de longueur. `uncompress`, `remember`, `toss` rendent
  un int16. Dans `struct ip`, `protocol` est non signé (`extu.b`).
- **ppplcp** : `lcp_value_s` de 24 octets {negotiate int16, mru int16, accm, authentication u16,
  quality, magic, reporting_period, chap_alg (char, +20), auth_any (+21)}. `lcp_side_s` de 52 octets
  {will_negotiate +0, want +4, work +28} ; `lcp_s` {local, remote} en .bss+8. Champs de négociation
  signés (masques `mov #-5`, P9.25). Fonctions d'ACCESS `pp_lcp_set_accm/acfc/auth/magic/mru/pfc`
  appelées par `PP_dolcp_open` (paramètres : accm +0, acfc +4, auth +6 (bit 0x80 : côté distant
  seul), magic +8, mru +12, pfc +14). `set_acfc` ne rend rien, les autres rendent 0 (`set_mru` -1 hors
  de 128..4096, `set_auth` 1 si type inconnu). `lcp_option` écrit au bout du dernier mbuf (alloué
  si NULL) et corrige la longueur de l'option d'authentification (4 PAP, 5 CHAP + algorithme). Dans
  `lcp_check`, `auth_any` accepte PAP ou CHAP-MD5 du pair. `nak` et `reject` épargnent le bit
  d'authentification négocié. `magic()` = `PP_Clock()`. `stopping` = `ppp_iostatus_wrap`
  (`ppp_iostatus(0x81)`). `PP_lcp_monitor` attend l'état OPENED (comme `PP_pap_monitor`).
  `.rodata` : `lcp_constants` ("Lcp", 0xC021, 0x0FFE, 20/10/10 essais, 3000 ms).
- **pppipcp** : `ipcp_value_s` de 36 octets {negotiate, address, other, compression, slots,
  slot_compress, dns1 +20, dns2 +24, deux mots +28/+32 recopiés entre local et remote},
  `ipcp_side_s` de 76 octets {will +0, want +4, work +40}, `ipcp_s` {local, remote, slhcp +152}.
  Options DNS 0x81 et 0x83 (bit de négociation = type − 120, macros `IPCP_BIT`/`IPCP_TYPE`). Dans
  `ipcp_check`, l'option DNS2 teste `work.dns1` (et non `work.dns2`) côté requête : forme de
  l'image. `fsm_s` a deux octets en +10 (`nak_count`) et +11 (`ack_count`, incrémenté par
  `pp_ipcp_ack`, remis à 0 par `starting`). `opening` arrête le minuteur et met l'état à OPENED.
  `PP_doipcp_*` reçoivent un `ipcp_side_s *` ; `PP_doipcp_compress(int16 on, side)`.
  `.rodata` : `ipcp_constants` ("IPcp", 0x8021, 0x00FE, 20/10/10, 3000 ms).

## 4. Impasses et formes essayées

- **`pp_lcp_request`**, **`pp_ipcp_request`** (P9.146) : l'image garde le résultat étendu de
  `check` dans r4 ; SHC l'étend deux fois. Essais : `check` int ou int16, `option_result` int, int16,
  `register`, test séparé, `(int16)-1`, `< 0`, `else if` retiré, ordre des déclarations,
  `permute.py` 4 minutes (sans gain).
- **`pp_lcp_nak`** : avec `check` int, deux octets de moins ; avec `check` int16, même taille mais
  la forme de P9.146. Dans `pppipcp`, `check` int16 donne `nak` et `reject` exacts. `ppplcp` garde
  `check` int (19 preuves au lieu de 16 : `reject`, `reset`, `starting` dépendent du décalage).
- **`pp_lcp_check`** (746 octets, même taille) : bpp/option_result r11/r10 au lieu de r10/r11,
  temporaires de `pull16`/`pull32` (P9.100). Essais : ordre des déclarations, types, `register`.
- **`pp_ipcp_check`** (896 octets, même taille, 31 octets) : PP_pullup en r11, option_result en r12
  (inversés). P9.143 et P9.144 ont réduit l'écart de 668 à 31 octets. `permute.py` : 21 octets avec
  des formes sans sens (non retenues).
- **`pp_lcp_ack`** : même code, décalé par les deux octets de `pp_lcp_request`.
- **`pp_ipcp_ack`** : ack_char dans r4/r5 (8 octets).
- **`PP_dolcp_open`** : ordre des copies de paramètres dans le prologue (r12/r14).
- **`pppchap`** (non versé) : lu jusqu'à `pp_chap_recv_response`. Défis/réponses avec
  `_PP_srandom`/`_PP_random`, MD5 (`MD5Init/Update/Final`), cadres de 0x1D4 octets, PULLCHAR sur
  `data` rangé en pile ; non écrit faute d'usage.

## 5. Points à vérifier par l'agent principal

- `globals.csv` : 8C514088 `slhc_tstate` (void *) est le premier champ de la structure `slcompress`
  statique ; 8C51408C..8C514094 en sont des champs. 8C337FA8 `ppp_ipcp_option_table` (u16[49]) est
  `ipcp_default` (36 octets), suivi de `ipcp_negotiate` (int16, 8C337FCC) et de
  `ipcp_option_length` (u8[16], 8C337FCE). `pp_slhc_buffer` (u8[32]) n'a que 16 octets (`new_seq`).
- Signatures : `PP_slhc_init(s16, s16)`, `PP_slhc_uncompress`, `PP_slhc_remember`, `PP_slhc_toss`
  rendent `s16` ; `PP_slhc_compress(comp, bpp, s16 cid)` rend int. `PP_ntohopt` rend un int16 pour
  ses appelants (`exts.w` après l'appel) alors que `ppp_pppfsm.c` le définit `int` (sa preuve tient :
  `r0` n'est pas étendu dans l'appelé) : à harmoniser.
- `pp_lcp_check` rend int dans `ppp_ppplcp.c`, `pp_ipcp_check` int16 dans `ppp_pppipcp.c` (choix
  par nombre de preuves, P9.146) : le source d'origine a sans doute le même type pour les deux.
- `ppp_iostatus_wrap` (8C202EC4) est le `stopping` de LCP (`.rodata`+0x24) ; `pp_ipcp_stop_timer`
  le `stopping` d'IPCP ; `pp_ipcp_clear_counters` son `starting`.
- `PP_doppp_close` (8C2002F8) et `PP_doppp_active` (8C20030A) sont hors de `pppchap.obj` (fin
  8C2002F8) et avant `pppcon` (8C20032C) : un autre objet.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : voir §8.
- `python3 tools/check_proofs_symbols.py -v` : voir §8.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 48 prouvées (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse, nom ou suffixe `._nom`) et recomparées (`MATCH`) : **20/20**
conformes (`PP_slhc_toss`, `ppp_iostatus_wrap`, `pp_ipcp_reset`, `PP_doipcp_compress`,
`PP_doipcp_dns1_address`, `PP_slhc_remember`, `pp_lcp_option`, `PP_doipcp_open`,
`PP_doipcp_address`, `pp_ipcp_opening`, `PP_lcp_monitor`, `pp_ipcp_clear_counters`,
`PP_doipcp_remote_address`, `pp_ipcp_reject`, `pp_ipcp_makeoptions`, `pp_lcp_makeoptions`,
`pp_slhc_encode`, `pp_lcp_starting`, `PP_slhc_init`, `PP_slhc_free`).

## 8. Résultats des contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1287 as expected: 1287 failed: 0
  errors: 0` ; `recompiled 13636` ; 30 contre-épreuves ; relocations 61 250 / 62 652.
- `python3 tools/check_proofs_symbols.py -v` : 13 601 fonctions prouvées, **0 contradiction**,
  0 exception périmée (les 77 « À RELIRE » sont antérieures et hors de ce lot).

## 9. Usage

Environ 0,5 M jetons (estimation), dominés par la lecture des désassemblages des trois membres et
de `pppchap` ; quelques variantes par fonction (`var.py`), trois passes courtes de `permute.py`.
