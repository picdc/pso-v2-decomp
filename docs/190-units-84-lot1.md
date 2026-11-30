# Phase 87, lot 1 : access_ppp_tcp, objets ppp et mdmAPI_ ; leviers de pppchap et pppcon

Spec : `specs/086-mix-4/`. Worktree `phase87-1`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single
-size` (docs/45 P9.1, P9.41, P9.62). Aucun des deux objets ne multiplie : pas de `-macsave=0`.

## 0. Résumé

- **19 fonctions prouvées à l'octet**, en **2 fichiers** `tests/mwshc/shc/` (`@unit-partial
  access_ppp_tcp`) : `ppp_ppp.c` (objet `ppp`, 7/10) et `mdm_api.c` (objet `mdmAPI_`, 12/18).
  Les deux objets sont écrits en entier. 9 fonctions restent `// near`, chacune avec son écart.
- **Leviers** (mission 1) : aucune des cinq impasses de `ppp_pppchap.c` et `ppp_pppcon.c` n'est
  levée. Ces deux fichiers ne sont pas modifiés. Formes essayées au §4.1.
- **docs/45** : P9.220 à P9.228, et 9 lignes d'index après la ligne P9.204.
- **Non tentés** (usage) : `pppapi`, `pk_drv`, le reste de `mdm_scif_*`.
- `mdmAPI_` : l'objet de l'image est le membre R10.1 sans quatre boucles d'arrêt (P9.228).

## 1. Méthode

- On désassemble au brouillon les membres R10.1 `ppp.obj` (`ppp.elf.lib`) et `mdmAPI_.obj`
  (`mdmapi.elf.lib`) avec `sh-elf-objdump -dr` (P9.112). On y lit les bornes, les relocations
  nommées, `.data`, `.rodata` et les symboles. Rien de ces sorties n'est versé.
- Les adresses des sections sont lues dans les pools de l'image. Les noms viennent de
  `functions.csv` et de `globals.csv`, ou de la table de symboles du membre.
- Outils du brouillon (aucun dans le dépôt) :
  - `v.py`, `rv.py` : une variante textuelle d'une fonction, une compilation.
  - `sd.py` : diff aligné de notre listing et de l'image, avec registres masqués au besoin.
  - `md.py` : diff membre contre image.
- `tools/permute.py` a tourné une fois sur `ppp_proc` (3 minutes, 3 000 essais). Il reste à 12 octets.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | near (code identique) | near (écart réel) |
|---|---|---:|---|---|
| `ppp_ppp.c` | `ppp` 8C1FE510-8C1FF207 | 7/10 | — | `pp_hdlc_encode`, `ppp_recv`, `ppp_proc` |
| `mdm_api.c` | `mdmAPI_` 8C2047FC-8C20502F | 12/18 | `mdmFinish_8C204FFE` (pool) | `mdmOpen`, `mdmSetCommState`, `mdmSetCommState2`, `mdmPurgeTxBuffer`, `mdmPurgeRxBuffer` |
| **Total** | | **19/28** | 1 | 8 |

Prouvées :
- `ppp_ppp.c` : `DumpPacket`, `pp_htonppp`, `ppp_send`, `ppp_output`, `ppp_ini_recv_buff`,
  `ppp_iostatus`, `ppp_init`.
- `mdm_api.c` : `mdmDropDtr`, `mdmEnableDtr`, `mdmRxAvailSize`, `mdmRxFreeSize`, `mdmTxAvailSize`,
  `mdmTxFreeSize`, `mdmInit`, `mdmRead`, `mdmWrite_8C204B02`, `mdmGetCommState2`,
  `mdmGetCommState`, `mdmClose`.

Toutes les relocations des fonctions prouvées sont vérifiées (`@sym`), sauf les chaînes de la
section C, qui sont masquées.

Noms : ceux de `symbols/functions.csv`, sans renommage. Le comparateur retire le préfixe
`r10.libppp.a._`. `mdmWrite_8C204B02` et `mdmFinish_8C204FFE` portent leur suffixe dans le C.
`symbols/proofs.csv` n'est pas touché.

Noms locaux aux preuves (`@sym`) :
- Noms du membre : `txTraceBuf`, `rxTraceBuf`, `dteOpen`, `mdmDdalApi`.
- Noms de rôle : `ppp_recv_rp` et `ppp_recv_end` (8C337F38, 8C337F3C), `pp_hdlc_tx` (8C511510,
  mbuf d'émission et trame), `ppp_recv_frame` (8C5125C0).
- Les autres viennent de `globals.csv`.

## 3. Faits de source

- **ppp** (`kernel\ppp.c`, traces `dbPrint(1, "DEBUG: %s(%d)\n", "kernel\\ppp.c", ligne)`) :
  `ppp.c` de KA9Q NOS, avec une seule interface (`PP_ppp_str`, 0x10C octets).
  - `ppp_send(bp)` compresse par `PP_slhc_compress` si IPCP l'a négocié, puis passe la main à
    `ppp_output(0, 0, protocole, bp)`. Cette fonction ajoute l'en-tête par `pp_htonppp`, puis
    encode en HDLC asynchrone (`pp_hdlc_encode` : ACCM, ACFC, PFC, FCS-16, échappement 0x7D).
  - La trame d'émission est statique (.bss+0x4028, 0x1000 octets). Elle est écrite par
    `PP_ComWrite(cnt, data)` et recopiée dans la trace `txTraceBuf` (0x2000) tant qu'il y a de la place.
  - `ppp_recv()` lit 0x100 octets par `PP_ComRead` et désencode octet par octet (trame de 0x800
    octets au plus). Il appelle `ppp_proc` si le FCS vaut 0xF0B8 et rend 1. Sur une erreur de lecture,
    il passe `PPP_ConnectionStatus` de 3 ou 4 à 5 quand `PP_ComLineSence()` rend 0.
  - `ppp_proc` : un protocole inconnu reçoit un Protocol-Reject (`PP_fsm_send(…, 8, 0, …)`) après
    `pull16` de l'en-tête. PAP et CHAP hors des phases 2 et 3 lancent `lcp_opening` si la phase
    vaut 0.
  - `ppp_iostatus(0x82)` démarre LCP dans tous les cas (P9.222). `0x81` l'arrête.
  - `DumpPacket(titre, uint16 len, buf)` passe `i` en trop au format « [ ».
  - Les compteurs de `ppp_s` sont : u32 +0xDC (octets) et +0xE0 (trames), u16 +0xEC (erreurs
    d'émission), +0xEE (mémoire), +0xF8/+0xFA/+0xFC/+0xFE (LCP, PAP, IPCP, CHAP reçus), +0x100
    (inconnus), +0x106 (erreurs de réception), +0x108 (mémoire).
- **mdmAPI_** (« mdmAPI Ver. 3.04 Build:Feb 03 2000 ») :
  - Tampons circulaires de `mdmDDAL_`.
  - DCB de 12 octets, passé par valeur à `mdmSetCommState` (copie par `_slow_mvn`).
  - Registres DTE de contrôle et d'état. Les champs du DCB gardent les bits masqués, sans décalage
    (`c3` = bits 3..5, `c6` est un `char` écrit en u16).
  - Événements en champs de bits (P9.224) envoyés par `PmdmDteApi->setevent`.
  - `mdmOpen` remplit `dteOpen` (paramètre, cinq zéros, `mdmDdalApi`, `mdmOptInit()`) et appelle
    `dteGetApi()->open`.
  - Dans `mdmRead`, `mdmWrite`, `mdmSetCommState2` et `mdmPurgeRxBuffer`, imask est restauré même si
    l'événement est masqué. Dans `mdmSetCommState` et `mdmPurgeTxBuffer`, le code reste bloqué dans
    une boucle (`for (;;)`, forme du membre).

## 4. Impasses et formes essayées

### 4.1 Leviers de pppchap et pppcon (aucun levé)

- **`WaitNstrRecv`** : la meilleure forme fait 62 octets d'écart au lieu de 110 :
  `char c; char *p = &c;`, puis `buf[i] = *p` et `int i`. Elle n'est pas versée, la fonction reste
  « near ». L'image garde `&c` dans r8 et `buf` en pile. Elle met aussi en cache `pk_stat`, `Yield`
  et `Lock`, pas `PPP_CloseRequest`.
  - Essais : `c[1]` et `c[4]` avec `int`, `register` ou int16 ; `p` passé à `pk_recv` ; tests
    inversés avec `continue` ; copie locale `b = buf` ; copie de `n`.
  - Versions 5.1r03 et 5.0r31.
- **`WaitStringConnect`** : l'image ne sort pas `PP_strnicmp` de la boucle. Elle le recharge dans r13
  à chaque tour, après `memmove`. SHC, lui, le sort de la boucle.
  - Essais : boucle par `goto` (plus rien ne sort de la boucle, 295 octets) ; `goto connected` ;
    `while (1)` et `do … while (1)` ; `&buf[0]`.
  - Options `-loop`, `-noinline`, `-speed` et sans `-size` ; versions 5.0r26 à 5.1r11 (130 octets
    partout, sauf 5.0r26).
- **`PP_GoScript`** : l'image garde le format dans r8 et recharge le nom de fichier. SHC garde
  celui des deux qui est poussé le premier.
  - Essais : deux littéraux (51 octets au lieu de 59) ; tableau statique pour le fichier ;
    littéral casté ; bloc avec une locale ; `__FILE__`.
  - Prototypes de `dbPrint` : sans prototype, à arguments fixes, `char *` non const.
- **`pp_chap_recv_challenge`**, **`pp_chap_recv_response`** : non repris (usage), après les essais
  de docs/189 §4.

### 4.2 Objet ppp

- **`pp_hdlc_encode`** a la taille de l'image (764 octets) et 58 octets d'écart. L'image a deux
  variables à 4 : r8 sert à la comparaison `bp->cnt < 4` puis à `4 - hdr_len`. SHC remplace la
  seconde par la constante (`mov #4,r2`), et les registres sauvés se décalent.
  - Essais : `len`/`hdr_len` en int16, int, `register`, unsigned, int32 ; `hdr_len = len = 4` ;
    ordre des déclarations (quatre ordres) ; `len -= hdr_len` avant ou après ; deux soustractions.
  - Acquis en route : `*cp++ = c ^ 0x20` dans un `else` (P9.220) et la trame comme membre d'une
    structure (`pp_hdlc_tx.frame`, adresse = mbuf + 24).
- **`ppp_recv`** : 576 octets au lieu de 580. L'image sort de la boucle `&ppp_recv_rp` (r11) et
  l'adresse de la trame (rangée en pile). Elle garde 1 dans r9 pour les écritures, mais recharge
  `mov #1,r3` pour `len < 1`.
  - Essais : `c` en int, `register int` (588 octets, rp sorti de la boucle), char ou unsigned char.
  - `len == 0`, `<= 0`, `(int16)`, `< 1u`.
  - mbuf de réception en structure ; types de `ppp_recv_escape` et d'`initializeTraceFlag`.
  - Versions 5.0r26 à 5.1r08.
- **`ppp_proc`** : même taille, 12 octets d'écart. Dans les blocs PAP et IPCP, le compteur est dans
  r1 et la fonction est chargée avant lui. Le bloc CHAP, de même forme, correspond.
  - Essais : `++x`, `x += 1`, `fsm + Pap`, pointeur `fsm_p`, expression à virgule (14 octets).
  - `permute.py` : 3 minutes, sans gain.

### 4.3 Objet mdmAPI_

- **`mdmOpen`** : 372 octets au lieu de 376. SHC garde 1 dans r11 pour `dtr`, `mdmOpenStatus` et le
  résultat. L'image recharge `mov #1` à chaque usage et ne sauve que r10..r14.
  - Essais : `ret` en short ou `register` ; casts `(char)1` et `(unsigned char)1` ; `mask` en int.
  - Option `-speed` ; versions 5.0r31 et 5.1r03.
- **`mdmSetCommState`**, **`mdmPurgeTxBuffer`** : même taille. Dans la forme avec boucle d'arrêt,
  SHC charge 0xFF0F avant l'écriture qui précède, ce que l'image ne fait pas (P9.226).
- **`mdmSetCommState2`**, **`mdmPurgeRxBuffer`** : même taille, 3 octets. Le test de `mdmOpenStatus`
  se fait dans r2 au lieu de r1. `mdmClose`, qui commence de la même façon, correspond.
  - Essais : `if (!st)`, bloc `if` avec `else` vide, `goto`, copie dans une locale.
- **`mdmFinish_8C204FFE`** : code identique, pool final réordonné par les fonctions « near ».

## 5. Points à vérifier par l'agent principal

- `globals.csv` :
  - 8C50D505 `ppp_tx_trace_buffer` est `txTraceBuf` du membre (symbole global) ; 8C50F505
    `ppp_trace_buffer` est `rxTraceBuf`.
  - 8C511510 `pp_hdlc_tx_start` est le mbuf d'émission {data, cnt} (cnt = 8C511514 `pp_hdlc_tx_len`) de 24 octets, suivi de la trame
    en 8C511528, de 0x1000 octets et non 256.
  - 8C512528 `ppp_recv_mbuf_storage` est le mbuf de réception (structure, pas u32[2]).
  - 8C5125C0 (trame reçue, 0x800 octets) et 8C337F38/8C337F3C (pointeurs de lecture rp/rend) n'ont
    pas de nom.
  - 8C5152F0 `mdm_open_params` est `dteOpen` du membre, et 8C2EC9C4 est `mdmDdalApi`.
  - 8C51530C `mdmOpenStatus` est un `char` (`mov.b` sans `extu.b`).
- Signatures :
  - `ppp_send`, `ppp_output` et `pp_hdlc_encode` rendent int16.
  - `ppp_recv`, `ppp_iostatus(int16)` et `mdmOpen` rendent int ; `ppp_init` rend 0 et ne lit pas
    r4 ; `ppp_proc(struct mbuf *)` ne rend rien.
  - `PP_slhc_compress`, `PP_slhc_uncompress` et `PP_slhc_remember` sont lus en int16 par l'appelant
    (`exts.w`) ; `ppp_slhc.c` déclare `PP_slhc_compress` en int.
  - `mdmRead` et `mdmWrite_8C204B02(port, buf, len)` rendent le nombre d'octets copiés.
  - `mdmSetCommState(MDMDCB)` reçoit le DCB par valeur, sur la pile.
- P9.112 dit que `mdmAPI_` diffère du membre. Le détail est donné par P9.228 : quatre boucles
  d'arrêt en moins.
- `ppp_pppchap.c` et `ppp_pppcon.c` ne sont pas modifiés.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : voir §8.
- `python3 tools/check_proofs_symbols.py -v` : voir §8.

## 7. Auto-contrôle (graine 2026)

On tire 20 éléments parmi les 89 `@addr` et `@sym` des deux fichiers (`random.seed(2026)`,
`random.sample`). Chacun est relu contre `functions.csv` et `globals.csv`, et contre le pool de
l'image quand le comparateur le vérifie.

Résultat : **20/20 conformes**.
- 18 noms sont identiques aux csv, avec ou sans préfixe de bibliothèque.
- `rxTraceBuf` (8C50F505) est le nom du membre ; le csv dit `ppp_trace_buffer` (point de §5).
- `ppp_recv_rp` (8C337F38) est absent du csv. Son adresse se recalcule : .data du membre + 8.

## 8. Résultats des contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1298 as expected: 1298 failed: 0
  errors: 0` ; `recompiled 13780` ; 30 contre-épreuves ; relocations 62 329 / 63 769.
- `python3 tools/check_proofs_symbols.py -v` : 13 745 fonctions prouvées, **0 contradiction**,
  0 exception périmée.

## 9. Usage

Environ 1,1 M jetons (estimation). L'essentiel est allé à la lecture des désassemblages et aux
essais de formes : quelques variantes par fonction, pas de balayage massif.
