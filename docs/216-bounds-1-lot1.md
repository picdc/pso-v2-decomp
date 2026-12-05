# 216 : débuts de fonction manquants, lot 1 (phase 112, trous de code au-delà de 8C1F3000)

Le lot classe les 9 trous du brief (fin de la fonction connue précédente, début de la suivante).
Pour chaque trou : octets classés, débuts de fonction et leur preuve, fonctions écrites.
Méthode : désassemblage (`sh-elf-objdump`), recherche des cibles de `bsr` et des pointeurs
dans toute l'image, compilation SHC 5.1r13 et `tools/mw_compare.py`. Pas de Ghidra.

## Bilan

| Mesure | Valeur |
|---|---:|
| Trous classés | 9 sur 9 |
| Débuts nouveaux prouvés par `@addr` (trous du brief) | 7 |
| `@addr` posées en plus, mêmes fichiers, hors brief | 5 |
| Fonctions `near` | 2 (8C238FEA, 8C2300D4) |
| Trous sans fonction nouvelle (fin d'une fonction connue) | 4 |
| `run_proofs.sh` | 1 380 fichiers, 0 échec |
| Patterns | P9.985 à P9.992 |

Aucune cible de `bsr` réelle ni aucun pointeur de l'image ne vise un début de trou. Les « appels »
trouvés par la recherche de `bsr` dans 8C20E92A-8C20FAD8 et 8C238FDE-8C239576 sont des moitiés
basses de mots de pool (adresses 8C20Bxxx, 8C12Bxxx). Les débuts se prouvent donc par la fin de la
fonction précédente (`rts` et son créneau, ou pool) et par la recompilation de l'objet dans l'ordre
de l'image.

## 1. Trous

### 1.1 8C1F4634-8C1F465E (42 octets) : une fonction

- 8C1F4634-8C1F465D : code, `ask_next_candidate_wrap`. Début juste après le `rts` de
  `ask_prev_page` (8C1F4630, créneau 8C1F4632). Le prologue détecté (8C1F4638) vient après deux
  chargements de pool. Fin : `rts` en 8C1F465A, créneau 8C1F465C. Pool partagé en 8C1F46A8/AC.
- C déjà écrit sans étiquette dans `ask_candidates.c` (3 octets d'écart). `else` explicite devant
  `ask_candidate_cursor++` : **@addr** (P9.992).

### 1.2 8C1FF050-8C1FF0B8 (104 octets) : fin de `ppp_proc`

- Code de `ppp_proc` (8C1FECC0). `functions.csv` lui donne 912 octets ; la fonction va jusqu'au
  `rts` de 8C1FF0B4 (créneau 8C1FF0B6), soit 1 016 octets. Le `bra 0x8C1FF098` de 8C1FF042 y entre.
- L'entrée de prologue 8C1FF09C est un empilement d'argument (`mov.l r13,@-r15` avant `jsr @r11`).
- Pas de fonction nouvelle. `ppp_proc` est `near` dans `ppp_ppp.c` (« taille juste »).
  À corriger : taille 1 016.

### 1.3 8C2004C2-8C2004F8 (54 octets) : fin et pool de `PP_GoScript`

- 8C2004C2-8C2004E7 : code de `PP_GoScript` (8C20032C, `rts` en 8C2004E4).
- 8C2004E8-8C2004F7 : pool (mots 0x00B7, 0x00BA, 0x0224, bourrage 0x0000, longs 8C2EC4C0 et
  8C23C6FA).
- L'entrée 8C2004C8 est un empilement d'argument. `PP_GoScript` est déjà prouvée sur 460 octets
  (`ppp_pppcon.c`), trou compris ; `functions.csv` dit 406. Pas de fonction nouvelle.

### 1.4 8C205EC2-8C205F1E (92 octets) : deux fonctions

- 8C205EC2-8C205EEF : `mdmRxFreeSize_8C205EC2` (46 octets), après le `rts` de
  `mdmRxAvailSize_8C205E94` (8C205EBE, créneau 8C205EC0).
- 8C205EF0-8C205F1D : `mdmTxAvailSize_8C205EF0` (46 octets), après le `rts` de 8C205EEC.
- Le pool est commun à l'objet (8C206030-8C20608F). Le C existait dans `mdm_switch.c` sans
  étiquette et correspond : **@addr** pour les deux. Les prologues détectés (8C205EC8, 8C205EF6)
  sont des `sts.l pr` placés après le chargement de `mdm_port_state`.

### 1.5 8C206004-8C2060AC (168 octets) : une fonction avec son pool au milieu

- 8C206004-8C20602D : code de `mdmSetCommState_8C206004` (premier cas et `bra` vers la fin).
- 8C20602E-8C20602F : bourrage (0x0000) ; 8C206030-8C20608F : pool de tout l'objet (24 longs).
- 8C206090-8C2060AB : second cas et épilogue (`rts` en 8C2060A8).
- Début après le `rts` de `mdmWrite` (8C206000, créneau 8C206002). Écart de 2 octets
  (`mov.l lit,r3 ; mov.l @r3,r0` au lieu de `mov.l lit,r0 ; mov.l @r0,r0`) levé par
  `switch (mdm_port_state[1])` (P9.785, comme `mdm_switch_get_comm_state`) : **@addr**.

### 1.6 8C20E92A-8C20FAD8 (4 526 octets) : fin de `word_select_build_text_de` (jeu, mwshc)

- Ce trou n'est pas dans un îlot SHC : il est dans l'unité `TWindowDD` du jeu.
- `word_select_build_text_de` (8C20E8B4) s'arrête dans `functions.csv` à sa table de sauts
  (8C20E914-8C20E92B, six cas). Le reste est son code : cas du `switch`, sortie commune
  8C20FAA8/8C20FAB6, un seul `rts` (8C20FAC6, créneau 8C20FAC8), pool final 8C20FACA-8C20FAD7.
- Les entrées 8C20EEFC et 8C20F5C2 sont des empilements d'arguments (`mov.l r12,@-r15` avant
  `jsr`). Les 27 « `bsr` » vers le trou sont des mots de pool.
- Pas de fonction nouvelle. À corriger : taille de `word_select_build_text_de`, 4 644 octets
  (8C20E8B4-8C20FAD7). `word_select_build_text_es` (8C20D7D0) et `_fr` (8C20FAD8), elles aussi à
  118 octets, ont sans doute le même défaut. Le C (4,6 Ko, mwshc) n'est pas écrit : hors du lot SHC.

### 1.7 8C2300C4-8C230124 (96 octets) : pool puis une fonction

- 8C2300C4-8C2300D3 : pool de l'objet des décalages (`ssl_bn_init`, `ssl_bn_copy`, `ssl_bn_free`,
  `ssl_bn_fix_top`), fin de `dricas_bn_shift.c`.
- 8C2300D4-8C230123 : `ssl_bn_sub_word` (80 octets), début d'objet après ce pool, `rts` en
  8C230120. Déjà écrite dans `dricas_bn_sub.c`, **near** à 12 octets (ordonnancement du
  prologue : 72 et 1, chargement de `a->d`). 12 formes de plus sans gain (§2).

### 1.8 8C23306A-8C2330EC (130 octets) : pool puis deux fonctions

- 8C23306A-8C23307F : pool de `ssl_des_cbc_cipher` (mots 0x0088, 0x0090, 0x0080, bourrage,
  longs FF000000, 00FF0000, 0000FF00, 8C2389FE `waveMail_memcpy`).
- 8C233080-8C233093 : `ssl_des_cbc_restart` (20 octets, feuille : `jmp` vers `waveMail_memcpy`).
- 8C233094-8C2330EB : `ssl_des3_cbc_init` (88 octets), après le `jmp` et son créneau.
- Le C existait dans `dricas_des.c` sans étiquette et correspond : **@addr** pour les deux.

### 1.9 8C238FDE-8C239576 (1 432 octets) : pool puis une fonction

- 8C238FDE-8C238FE9 : pool des tests kanji (0x80, 0xA0, 0xDF, 0xF0, 0xFD, 0xFF), déjà compté
  avec `waveMail_kanji_second_byte` (16 octets, prouvée).
- 8C238FEA-8C239575 : une seule fonction de 1 420 octets (un `rts`, 8C239572 ; pools internes
  8C2390B0, 8C239184, 8C23923E, 8C23930A, 8C2393FE, 8C2394A0). Nom de R10.1 :
  `waveMail_convert_to_internal_text` (1 484 octets dans R10.1, version différente). Aucun appelant.
- Écrite en fin de `dricas_miniwave.c` (même objet, `-size`) : **near**, taille juste, 19 octets
  faux (1 401 sur 1 420 en place). Nom C raccourci en `waveMail_convert_to_internal` (P9.985).
- Les 34 preuves du fichier restent justes.

## 2. Essais

| Fonction | Essais | Résultat |
|---|---:|---|
| `waveMail_convert_to_internal` | ~75 | 1 454 → 1 428 → 1 420 octets ; 19 octets faux. Restes : drapeau `kanji`/`c2` échangés r6/r7 (P9.991), deux r2/r3 |
| `ask_next_candidate_wrap` | 5 | `else` : juste |
| `mdmSetCommState_8C206004` | 1 | `mdm_port_state[1]` : juste |
| `ssl_bn_sub_word` | 12 | borne en locale, `do/while`, `while`, `w` modifié, initialisations en déclaration, `register`, `else`, virgule : 12 à 60 octets |

Formes de `waveMail_convert_to_internal` qui ont compté : `end` décalé à la main (P9.986),
`end = p + len` (P9.987), fins en `*d = …; d++;` et `return` dans la branche EUC (P9.988),
`if (c != 27)` (P9.989), incrément dans la branche vraie et test vide (P9.990), `d++; p++;` (P9.362).

## 3. Miniwave : réunir les fichiers (point à trancher)

Essai au brouillon : `dricas_miniwave.c` + la nouvelle fonction + `dricas_kanji_code.c` (sans
`#pragma section`) + `dricas_miniwave_str.c`, en `-size`.

- `waveMail_strcmp_nocase` (80 octets), `waveMail_safe_mod` et `waveMail_isalnum` prennent leur
  taille ; il ne reste que les déplacements des `bsr` vers `waveMail_tolower`/`waveMail_isdigit`
  et des chargements de pool (10 octets de décalage).
- Cause : en `-size`, `waveMail_guess_kanji_code` fait 440 octets (444 dans l'image) et
  `waveMail_convert_kanji_code` 110 (108 + pool de 8 dans l'image), et son pool passe après
  `waveMail_isalpha`.
- Il faudrait donc remettre ces deux `near` à la bonne taille en `-size`. Non fait.

## 4. Contrôles

- `tools/run_proofs.sh` complet : 1 380 fichiers, 0 échec, 14 969 fonctions identiques, 30 contre-épreuves.
- `check_proofs_symbols.py -v` : 0 contradiction ; les 12 nouvelles `@addr` sont « À RELIRE » (pas de ligne
  dans `functions.csv`), comme les 7 preuves de la phase 109.
- Fichiers modifiés : `tests/mwshc/shc/ask_candidates.c`, `mdm_switch.c`, `dricas_des.c`,
  `dricas_bn_sub.c`, `dricas_miniwave.c` ; `docs/45-codegen-patterns.md` ; ce document.

## 5. Débuts pour `functions.csv`

Prouvés par `@addr` (règle `proof`) :

- trous du brief : 8C1F4634, 8C205EC2, 8C205EF0, 8C206004, 8C233080, 8C233094 ;
- mêmes fichiers, hors brief : 8C205E4C, 8C205E70, 8C206146, 8C20616A, 8C2061C0, 8C233230.

Non prouvés (pour une ligne `manual`) :

- 8C238FEA `waveMail_convert_to_internal_text`, 1 420 octets (near) ;
- 8C2300D4 `ssl_bn_sub_word`, 80 octets (near).

Tailles à corriger (pas de début nouveau) : `ppp_proc` 1 016, `PP_GoScript` 460,
`word_select_build_text_de` 4 644.

## 6. Auto-contrôle (graine 2026)

Tirage de 20 éléments parmi 23 (12 `@addr`, 2 `near`, 9 trous), `random.seed(2026)`,
`random.sample`. Contrôle : `@addr` juste sous `mw_compare.py` ; `near` présente avec son écart ;
classement du trou relu contre le désassemblage.

| # | Élément | Résultat |
|---:|---|---|
| 1 | `@addr` 8C205EC2 | juste |
| 2 | `@addr` 8C233094 | juste |
| 3 | trou 3 (fin de `PP_GoScript`) | conforme |
| 4 | trou 7 (pool + `ssl_bn_sub_word`) | conforme |
| 5 | trou 9 (miniwave) | conforme |
| 6 | `@addr` 8C20616A | juste |
| 7 | `near` 8C2300D4 | 12 octets, commentaire à jour |
| 8 | trou 2 (fin de `ppp_proc`) | conforme |
| 9 | `near` 8C238FEA | 19 octets, commentaire à jour |
| 10 | trou 1 | conforme |
| 11 | `@addr` 8C233080 | juste |
| 12 | trou 4 | conforme |
| 13 | trou 5 | conforme |
| 14 | `@addr` 8C1F4634 | juste |
| 15 | `@addr` 8C205E4C | juste |
| 16 | `@addr` 8C2061C0 | juste |
| 17 | `@addr` 8C205E70 | juste |
| 18 | trou 6 (fin de `word_select_build_text_de`) | conforme |
| 19 | trou 8 | conforme |
| 20 | `@addr` 8C206004 | juste |

20 sur 20.

## 7. Écarts aux consignes

- Six `@addr` posées hors des trous du brief, dans les fichiers touchés : fonctions déjà écrites,
  justes telles quelles, absentes de `functions.csv` (trous non détectés par le brief).
- Variantes de `waveMail_convert_to_internal` produites par de petits scripts de remplacement
  ciblés (une variante à la fois), pas de balayage.
