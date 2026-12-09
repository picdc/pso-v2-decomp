# 234 — `near` SHC restantes : copies converties, NETSDK104, lot 3 (phase 130)

_Chantier de `specs/129-near-11/`, US2, lot 3. Sous-agent SHC (5.1r13) ; l'agent principal intègre. 2026-12-09._

Cibles : les 24 fichiers de `tests/mwshc/shc/` qui portent une `// near` (29 `near`). Mesure : copie du fichier où
la `near` devient `@addr`, `tools/mw_compare.py` (pool compris). Les mesures de départ sont égales aux en-têtes.
Essais dans le brouillon ; scripts, notes et meilleures formes dans
`../scratch/p130/lot3/` (hors dépôt).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| Artifices retirés (écart ou MATCH gardé) | **3** : `&n;` (`waveMail_format_substring`, `@addr`, MATCH), `&v;` (`ssl2_get_server_hello`, 4), `&keylen;` (`ssl2_write_record`, 30, remplacé par une copie avant l'appel, P9.1500) |
| `near` en baisse | **1** : `ssl2_write_record` 30 → **22** (copies chaînées `k2 = keylen; kl = k2;` à la place de `&keylen;`) |
| Preuves perdues | 0 (`run_proofs.sh` sur les 8 fichiers touchés : 0 échec) |
| Preuve de bibliothèque NETSDK104 | aucune : `ppp_is_abort` a le code de `_ppp_is_abort`, mais deux mots du pool diffèrent (numéros de ligne, P9.1501) |
| Balayage des copies converties (`csweep.py`) | 906 essais sur 21 `near` (~270 compilés, le reste : arguments pointeurs refusés par le compilateur) : aucun gain |
| Patterns versés | P9.1500 (observé, gain partiel), P9.1501 (lecture) |
| Balayage des copies chaînées (`CHAIN=1 csweep.py`) | 459 essais sur 22 `near` : aucun gain |

## Tableau

« Var. » : variantes écrites à la main (ou par petite liste) ; « Script » : essais de `csweep.py` (copie `int` ou
`unsigned int` de chaque argument d'appel, posée juste avant l'instruction) ; « Perm. » : minutes de `permute.py`.

| Adresse | Fonction | Avant | Après | Var. | Script | Perm. | Cause lue |
|---|---|---:|---:|---:|---:|---:|---|
| 8C238A60 | `waveMail_format_substring` (`@addr`) | MATCH | MATCH | 8 | — | 0 | `&n;` superflu : `n` reste en pile sans lui (P9.1461) |
| 8C2356B8 | `ssl2_get_server_hello` | 4 | 4 | 1 | 44 | 6 | `&v;` superflu (déjà noté en phase 129) ; reste `add #72,r4` hors du créneau du `jsr` |
| 8C237B76 | `ssl2_write_record` | 30 | **22** | 56 | 44 | 10 | `&keylen;` remplacé par `kl = keylen;` juste avant `ssl2_compute_mac` (30, P9.1500), puis `permute.py` : copies chaînées `k2 = keylen; kl = k2;` (22) |
| 8C1FF362 | `ppp_is_abort` | 8 | 8 | 42 | 0 | 0 | code = `_ppp_is_abort` (NETSDK104) ; écart interne à la fonction (compilée seule : même écart) ; r1/r3 après l'appel |
| 8C236EFA | `ssl3_mac_md5` | 1 | 1 | 8 | 56 | 0 | `&seq.lo` tiré de r12 au lieu de la copie r6 de `q` ; copies converties de `q` : 1 à 366 |
| 8C237098 | `ssl3_mac_sha` | 1 | 1 | 0 | 46 | 0 | même octet |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 | 6 | 22 | 2 | 0 | `mov r4,r12` après les rangements ; types des paramètres : 6 ; copies `m`, `d` sans `&` : 152 à 182 |
| 8C1FA75C | `dhc_udp_callback` | 5 | 5 | 0 | 54 | 0 | cas 4 : r1/r0 au lieu de r0/r1 (cas 5 juste) ; aucune copie ne touche ce bloc |
| 8C22FE70 | `ssl_bn_mul_word` | 6 | 6 | 15 | 22 | 0 | `mov #0,r14` après `add #1,r3` et deux rangements de tête ; types de `len`, `i`, copie `n = an` : 6 à 131 |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 | 7 | 24 | 0 | 0 | `n` et `end` échangés ; copies de `r` ou `*r` avant `waveMail_tolower` à la place de `&r;` : 43 à 97 |
| 8C237968 | `ssl_read_data` | 7 | 7 | 18 | 58 | 0 | forme à 5 réduite à deux copies (voir Points à trancher) ; reste `s->rbuf` de fin dans r11 (image r10) |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | 16 | 9 | 104 | 0 | ordre du chargement de 0x80 après l'empilement ; copies `k = ctx->ks[1]`, `v = ctx->iv` : 17 à 24 |
| 8C22F7D8 | `ssl_bn_div_word` | 31 | 31 | 6 | 22 | 0 | copies dans la boucle (`*p--`, `hi`, `w`) : 91 à 122 |
| 8C238B0C | `waveMail_strstr_substring` (`@addr`) | MATCH | MATCH | 7 | — | 0 | `&r;` nécessaire : sans lui 71 (aucune copie ne le remplace, pas d'appel) |
| 8C20594C | `mdm_scif_hangup` (`@addr`) | MATCH | MATCH | 1 | — | 0 | `&dummy;` nécessaire : sans lui 490 (les lectures `dummy = SCFTDR2` disparaissent) |
| autres | 14 `near` (`dhc_parse_ack`, `mdm_scif_get_comm_state(2)`, `ssl_bn_lshift`, `ssl_bn_rshift`, `ssl_dw_div_word`, `ssl_verify_cert_chain`, `ssl_md5_transform`, `ssl_send_client_hello`, `ssl3_generate_key_block`, `ssl3_send_change_cipher_spec`, `mp_add`, `mp_add_word`, `ssl_word_mul`, `asn1_time_to_seconds`, `des_pc2`) | — | inchangés | 0 | 0 à 242 | 0 | balayage seul (ou aucun appel à argument simple) |
| — | `ssl2_send_client_master_key` (236), `UA_Query` (137), `_xtostr` (347), `ppp_open_sub` (622) | — | — | 0 | 0 | 0 | non reprises (grands écarts ; `ppp_open_sub` : autre version que NETSDK104) |

## Artifices retirés

1. **`waveMail_format_substring`** (`@addr 8C238A60`, `dricas_miniwave.c`) : `&n;` retiré ; MATCH, 45/45. `n` reste
   en pile (`mov.l r6,@r15` dans le créneau du `bsr`) sans lui. Même lecture que P9.1461.
2. **`ssl2_get_server_hello`** (`near`, `dricas_ssl2.c`) : `&v;` retiré ; 4 octets avec ou sans.
3. **`ssl2_write_record`** (`near`, `dricas_ssl2_rec.c`) : `&keylen;` remplacé par `int kl; … kl = keylen;` juste
   avant `ssl2_compute_mac(s, p, total, kl, pad)`. 30 octets, `keylen` reste en pile (case @8) comme l'image. Sans
   la copie ni `&keylen;` : 111. Type de `kl` (`int`, `unsigned int`, `long`) et place de sa déclaration (10
   places) : 30 partout. P9.1500. Puis `permute.py` 6 min (graine 13001, 3 002 essais) depuis cette forme : 22
   octets par une seconde copie ; réduite à `int k2; … k2 = keylen; kl = k2;` (k2 `unsigned int` : 30 ; copie
   placée avant `h = hdr` : 150). Forme versée : 22.

Essayés sans succès (artifice nécessaire) : `&r;` de `waveMail_strstr_substring` (71 sans lui ; types de `r`,
indice entier, copie de `p` : 71), `&dummy;` de `mdm_scif_hangup` (490 : les rangements des lectures du registre
matériel disparaissent ; aucune forme ordinaire ne garde une écriture morte en pile), lecture morte `ssl_dw_add;` de
`ssl_bn_mul_word` (10 sans elle), `&n; &dst;` d'`ask_codes_to_sjis` (152 à 182 avec des copies), `&r;` de
`wave_strstr_nocase_substring` (43 à 97).

## Formes acceptées et leur sens

- `k2 = keylen; kl = k2;` juste avant l'appel (`ssl2_write_record`) : deux copies de même valeur et de même type,
  lues avant l'appel ; formes ordinaires (copies dans des locales, comme `r0 = r; rr = r0;` de `ssl_bn_mul_word`) à
  la place d'une lecture morte `&keylen;`.
- Retraits de `&n;` et `&v;` : moins de code, aucun changement de sens.
- Aucun pragma, aucun `volatile`, aucune structure locale, aucun `@flags` changé, aucune écriture morte ajoutée.

## NETSDK104 (mission 2)

- **`ppp_is_abort` contre `_ppp_is_abort`** (`PPP.LIB`, module `pppapi`, lu par `tools/sysrof.py`) : les 62
  octets de code sont identiques. Seuls deux demi-mots du pool qui suit diffèrent : +0x3E et +0x40, image
  `0x008E`/`0x00AE`, bibliothèque `0x0085`/`0x00A2`. Ils ne servent pas à `ppp_is_abort` : `pppcall` les lit
  (8C1FF294 `mov.w …,r3` et 8C1FF342 `mov.w …,r2`) pour ses `DBG(142)` et `DBG(174)` (numéros de ligne passés à
  `dbPrint`). La bibliothèque a 133 et 162 : même code, autre révision de `pppapi.c` (lignes décalées). P9.1501.
- **Preuve de bibliothèque** : pas possible en l'état. `mw_compare.py` n'a pas de masque d'octets ; une tranche
  `_ppp_is_abort[0x0:0x3E]` laisserait 112 octets de pool hors preuve et compterait toute la fonction. Aucun
  fichier `netsdk104_ppp2.c` écrit. Forme possible si l'agent principal l'accepte : une étiquette de masque
  explicite des deux mots (outil à changer, hors de mon lot).
- **Source C** : la fonction compilée seule (contexte minimal, `iso_abort.py`) garde l'écart r1/r3 : la cause est
  dans la fonction. 14 écritures de la comparaison (casts, parenthèses, `1000UL`, `(int16)1000`, `-(a - b)`),
  20 copies (`now`, `el`, `lim`, `to`, `st` en quatre types) et 8 jeux d'options : 8 au mieux.
- **`.data` de `pppapi`** (NETSDK104, 0x20 octets, `_PPP_ConnectionStatus` en D+0 = 8C337F48) : D+0x10
  `_PPP_LastError` (8C337F58, nom appliqué `ppp_ctx_state`), D+0x18 `_PPP_GeneralTimeOut` (8C337F60, appliqué
  `ppp_open_start_time`), D+0x1C `_PPP_TcpUped` (8C337F64, appliqué `ppp_open_active`). Les usages lus dans l'image
  (état passé à `PP_fsm_reset`, heure de départ, drapeau d'ouverture) ne suivent pas tous ces noms : à vérifier
  par le lot des noms (relocations des autres modules) avant tout renommage.
- **Autres `near` voisines d'un module NETSDK104** : `ppp_open_sub` (`_ppp_open_sub` : 1 016 octets contre 1 012,
  451 octets faux, registres et cadre différents : autre version) ; `ask_codes_to_sjis` (`_meantosjis`, autre
  version, P9.1482) ; `mdm_scif_get_comm_state(2)` (`_mdmGetCommState(2)` de MDMAPI : autre code) ; `dhc_*` (aucun
  module) ; `wave_*` de `dricas_miniwave.c` : `IRC.LIB` `miniutil` est une autre version (`_wave_format_substring`
  46 octets contre 18) ; aucun module SSL dans NETSDK104.

## Copies converties (mission 1)

- **Méthode** : `csweep.py` cherche chaque appel d'une instruction simple du corps (non gardée par un `if` sans
  accolades), et chaque argument sans effet de bord ; il pose `T cv;` en tête, `cv = ARG;` juste avant
  l'instruction et passe `cv` (T : `int`, `unsigned int`). 906 essais ; les arguments pointeurs ne compilent pas
  (~640, sans coût). Puis listes à la main sur les `near` proches (types du paramètre de l'appelé, copie de la
  valeur avant l'appel, copies de pointeurs pour `ssl_des3_cbc_cipher`).
- **Résultat** : aucune baisse d'écart. Le seul effet utile est le remplacement de `&keylen;` (P9.1500). P9.1460
  agit quand l'image range une copie dans sa propre case de pile et la passe à l'appel ; aucune autre `near` de
  mes fichiers n'a cette forme (relu sur les diffs alignés).

## Impasses (lectures nouvelles)

- **`ssl3_mac_md5`** : `q` en `long *`, `unsigned int *`, adresse en `int` ou `unsigned long`, `SEQ *`, `void *`
  : 1 au mieux (SHC replie toujours `q2` sur r12 dès qu'il est tiré de `q` ; 46 à 366).
- **`ssl_read_data`** : la forme à 5 de `permute.py` (phases 119 à 129) se réduit à deux copies : `t0 = s->nread`
  avant le premier test et `u = len` avant `s->nread = n - u` (u `int` suffit : ce n'est pas une conversion).
  Chacune seule : 21 et 7. Les trois octets de fin (`s->rbuf` dans r11) restent dans toutes les formes.
- **`ppp_is_abort`** : voir NETSDK104.
- **`ask_codes_to_sjis`** : `src` en `short *`, `void *`, `char *`, `unsigned char *`, `int`, `long`, `unsigned
  long` ; `dst` `unsigned char *` ; `n` `long` : 6 ; `n` `unsigned` 7, `short` 150.
- **`dhc_udp_callback`** : le cas 4 seul prend r1/r0 ; le cas 5, de même corps, prend r0/r1 comme l'image.
  Aucune copie d'argument n'atteint ce bloc (54 essais : 436 au mieux, la copie de `up->len` décale tout).
- **`des_pc2`** : aucun appel ; l'image laisse r13 et r10 libres (variables éliminées). Non repris (phase 129 :
  cinq variables éliminables ajoutées, 9 à 118).

## Dépassements

- Variantes écrites à la main : au plus 51 par fonction (`ssl2_write_record`, dont 30 places de déclaration
  générées). Balayages : au plus 242 essais pour une fonction (`ssl3_generate_key_block`, dont 190 non compilés).
  Aucun dépassement.
- `permute.py` : 10 min sur `ssl2_write_record`, 6 min sur `ssl2_get_server_hello`. Aucun dépassement.

## Points à trancher

1. **`ssl2_write_record`** : `k2 = keylen; kl = k2;` avant l'appel au lieu de `&keylen;` (30 → 22). Copies chaînées
   trouvées par `permute.py`, même sens. À relire.
2. **`&n;`** (`waveMail_format_substring`, `@addr`) et **`&v;`** (`ssl2_get_server_hello`) retirés. À accepter.
3. **`ppp_is_abort`** : code identique à NETSDK104 hors deux numéros de ligne d'une voisine. Une preuve de
   bibliothèque demanderait un masque de mots dans `mw_compare.py` (non fait). À décider.
4. **Noms de `.data` PPP** (pour le lot 5) : `_PPP_LastError`, `_PPP_GeneralTimeOut`, `_PPP_TcpUped` aux
   adresses 8C337F58, 8C337F60, 8C337F64 selon NETSDK104 ; les noms appliqués suivent les usages. À vérifier.
5. **`ssl_read_data`** : forme à 5 réduite à deux copies simples (`t0 = s->nread`, `u = len`), même sens. Les
   règles de la phase 130 admettent les copies qui orientent les registres ; la famille avait été refusée aux
   phases 119 à 129. Non versée ; à trancher.

## Derniers permute

- `ssl2_write_record` : 6 min depuis la forme `kl = keylen` (graine 13001, 3 002 essais) : 22 (copie chaînée, versée) ;
  puis 4 min depuis la forme à 22 (graine 13003, 3 004 essais) : 22.
- `ssl2_get_server_hello` : 6 min depuis la forme sans `&v;` (graine 13002, 3 001 essais) : 4.
- Les recherches s'arrêtent d'elles-mêmes vers 3 000 essais (machine chargée, charge 40 sur 16 cœurs).

## Auto-contrôle

- `tools/run_proofs.sh` sur les 8 fichiers touchés (`ask_code.c` 12, `dricas_bn_mul.c` 1, `dricas_miniwave.c` 45,
  `dricas_ssl2.c` 4, `dricas_ssl2_rec.c` 9, `dricas_ssl3_rec.c` 15, `dricas_ssl_io.c` 2, `ppp_pppapi.c` 8) : 0 échec ;
  aucune `@addr` perdue. Six de ces fichiers ne changent que par des lignes de commentaire (en-têtes des `near`).
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 96 des fichiers touchés, chacune lue dans la
  sortie de `mw_compare.py` : **20/20 MATCH**.
- `near` remesurées après modification : `ssl2_write_record` 22, `ssl2_get_server_hello` 4,
  `ssl2_send_client_master_key` 236, `wave_strstr_nocase_substring` 7 ; en-têtes à jour.
- Sens relu : `k2 = keylen; kl = k2;` (copies de même type, lues avant l'appel, `keylen` n'est plus écrite
  ensuite) ; retraits de `&n;` et `&v;` (lectures mortes).
- Lignes pour `proofs.csv` : aucune (aucune preuve nouvelle).
