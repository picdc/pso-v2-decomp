# 229 — `near` SHC à petit écart, lot 3 (phase 125)

_Chantier de `specs/124-near-6/`, US1, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Cibles : les `near` SHC à 10 octets ou moins de `shc.txt`, plus `pp_ipcp_check` et
`waveMail_convert_to_internal` (2 octets). 16 fonctions dans 13 fichiers (`lot3.txt`).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **1** : 8C2048D4 `mdmOpen` (2 → MATCH, `mdm_api.c` 18/18) |
| `near` en baisse | 0 |
| Preuves perdues | 0 (`tools/run_proofs.sh` : voir l'auto-contrôle) |
| Recherches `permute.py` (`--jobs 2`, deux au plus en même temps) | 11 (154 min : `ssl3_mac_md5` 2 × 15, `mdmOpen` 4, 15 chacune pour `ask_analyze`, `ask_phrase_candidates`, `pp_ipcp_check`, `ask_sjis_to_jis`, `waveMail_convert_to_internal`, `ssl3_mac_sha`, `comkan_kouho_kind`, `caseD_14`) ; les sept dernières avec `--no-scope` (P9.1280) |
| Variantes écrites à la main | 87 (détail par fonction ci-dessous) ; balayage d'options : 5 (`mdmOpen`) |
| Patterns versés | P9.1320 (prouvé) |
| Début de fonction nouveau | aucun (8C2048D4 est dans `functions.csv`) |

## Méthode

- Mesure : chaque `near` passée en `@addr` dans une copie (brouillon), `tools/mw_compare.py`.
- Lecture alignée de l'écart : petit script de brouillon (`dd.py`) qui compile par `mw_compare.compile_source`
  et désassemble la fonction compilée et l'image à la même adresse, instruction par instruction (l'option
  `--diff` de `mw_compare.py` décale la colonne de l'image après un pool masqué : trompeur pour un écart de
  1 ou 2 octets).
- Hypothèse nommée, puis essai ciblé ; `permute.py` depuis une forme de départ nouvelle quand il y en a une.
- Diagnostic nouveau (P9.1320) : remplacer une constante par une autre valeur dans un essai jetable montre
  quels usages SHC met en commun dans un registre sauvé.

## Gain

### 8C2048D4 `mdmOpen` (2 → MATCH)

- Écart lu : l'image charge `mov #1,r4` après l'appel de `mdmSetCommState` ; la forme gardée relisait
  `mdmOpenStatus` (`mov.b @r11,r4`). Avec `ret = 1;`, SHC garde 1 dans un registre sauvé (r11) et tout glisse
  (215 octets).
- Hypothèse 1 (compte des usages de 1 : `mdmDcb.dtr = 1`, `mdmOpenStatus = 1`, `ret = 1`) : diagnostic
  par constantes jetables. `mdmDcb.dtr = 5` : 215 (rien ne change) ; `mdmOpenStatus = 5` : 1 octet (la constante
  seule). Le partage est donc entre `mdmOpenStatus = 1` (avant l'appel) et `ret = 1` (après), pas un compte.
- Hypothèse 2 (types des deux usages) : `unsigned char ret` coupait déjà le partage (phase 122) mais rend 255.
  `signed char ret`, `char ret` : 216 ; casts de constante (`(unsigned char)1`, `1U`), aide en ligne qui pose la
  globale ou rend 1, locale `unsigned char` : repliés, 215. Globale `unsigned char` et `ret = 1` : le partage
  disparaît, reste le seul `extu.b` du test d'entrée (`mdmOpenStatus != 1`), qui décale tout (250).
- Forme gagnante : `extern unsigned char mdmOpenStatus;`, `ret = 1;`, et le test d'entrée lu en
  `(signed char)mdmOpenStatus != 1` (même sens : seule la valeur 1 donne 1 ; l'image fait `mov.b` puis
  `cmp/eq #1` sans extension). 18/18 fonctions du fichier, les autres lectures (`!= 0`, `== 0`) inchangées.
- Membre du kit R10.1 (`libmdmapi.a mdmAPI_.obj.elf`) : la globale `_mdmOpenStatus` est un octet de `.bss`
  (+0x2C) ; pas de type dans le membre ni dans `Hitachi/mdmapi.lib` (pas d'information de débogage). Rien copié.
- Variantes : 22 écrites (dont 2 de diagnostic), 5 options (`-debug`, `-goptimize`, `-nospeed`, `-inline=0`,
  `-abs16=run`) sans effet ; `permute.py` 4 min depuis `ret = 1` (graine 1254) : 8 octets par `unsigned char ret`
  (rejeté, rend 255), arrêtée au gain.

## Impasses

Écart mesuré au début de la phase (copie, `near` passée en `@addr`). « Var. » : variantes écrites à la main ;
« Perm. » : minutes de `permute.py` (`--jobs 2`) et forme de départ. Cause : registres, délai, ordre, constante, autre.

| Adresse | Nom | Avant → après | Var. | Perm. | Cause de l'impasse |
|---|---|---|---:|---|---|
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 17 | 15 (forme gardée, graine 1251) + 15 (forme `q[1]`, 1252) | registres : `&seq.lo` tiré de r12 au lieu de la copie r6 |
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 0 | 15 (forme gardée, 1258, sans portée) | même octet que `ssl3_mac_md5` |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 2 | 15 (forme gardée, 1255) | registres : r2 au lieu de r3 pour relire `first` |
| 8C2048D4 | `mdmOpen` | 2 → **MATCH** | 22 (+5 options) | 4 (`ret = 1`, 1254) | constante partagée (P9.1320) : levée |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 0 | 0 | ordre : l'image copie `t.len` (r2 → r5) avant l'écriture morte de `n` en pile ; ici l'écriture vient avant et SHC relit `t.len` |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 0 | 0 | registres : `len` et l'octet `p[2]` étendu échangés (r8/r9) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 4 | 0 | ordre du prologue : `mov r4,r12` après les rangements de paramètres |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 0 | 0 | ordre du prologue : `mov #0,r11` et `mov r5,r10` échangés (créneau du `bt.s`) |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 0 | 15 (forme gardée, 1261, sans portée) | registres : r1 au lieu de r2 (`b`, `cursor--`, `cursor++`) |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 → 7 | 20 | 15 (forme nouvelle à 19, 1259, sans portée) : 7 en revenant à la copie `w` | registres ; forme nouvelle à structure juste (19) |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 4 | 15 (sans `e`, 1253) | registres et délai : la copie `e = end` met `sg->words` en r3 mais remplit le créneau du `bf` |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 → 7 | 5 | 0 | registres : `n` et `end` échangés (r9/r10) |
| 8C1F9034 | `comkan_kouho_kind` | 8 → 8 | 0 | 15 (forme gardée, 1260, sans portée) | registres et délai : adresse de la globale en r0 (ici r3), `add #6,r7` avant le test |
| 8C232CEE | `des_pc2` | 9 → 9 | 8 | 0 | registres : l'image saute r13 et r10 (28 dans r12, 0 dans r1) |
| 8C201A6E | `pp_ipcp_check` | 2 → 2 | 3 | 15 (forme gardée, 1256, sans portée) | registres : r3 au lieu de r2 pour l'adresse de l'octet de `pullchar` |
| 8C238FEA | `waveMail_convert_to_internal` | 2 → 2 | 0 | 15 (forme gardée, 1257, sans portée) | registres : 0x80 en r2 (image r3) |

### Détail des hypothèses

- **`ssl3_mac_md5`** (1, +0x9C : `mov r12,r5` contre `mov r6,r5`). L'image copie `&seq` (r12) dans r6 pour `q`, puis
  calcule `q + 1` depuis la copie. SHC calcule `&seq.lo` depuis la base commune r12. Hypothèses : (a) `q2` tiré de
  `q` (`q2 = q + 1`, `q2 = q; q2++`, `q2++` après `p[3]`, `q = q2 - 1`, `q2 = q` tôt puis `q2++` avant `p[4]`, `q++;` entre les deux mots) : SHC propage la copie et revient à r12
  (5 à 247 octets) ; (b) aide en ligne qui reçoit `q` et `p` (trois formes) : 46 octets, comme `q2 = q + 1` ;
  (c) `q` affecté dans les deux branches de `dir` ou en tête, pour que la valeur ne soit plus connue : 313 et 354 ;
  (d) `*p++`, `*q++` : taille changée. `permute.py` : rien de neuf (depuis `q[1]` : 22 par la temporaire
  `unsigned char *` déjà rejetée, qui lit un octet au lieu d'un mot). Lecture : la copie existe dans l'image et
  SHC ne s'en sert que si la valeur de `q` lui est inconnue ; aucune forme ordinaire trouvée.
- **`ssl3_mac_sha`** : même octet (+0xA4, `mov r13,r5` contre `mov r6,r5`). Rien d'autre à essayer que la
  forme de md5.
- **`ask_phrase_candidates`** (2) : `tail->next = first` relit `first` dans r2 (image r3). Test inversé (`head != 0`)
  : 10 ; `*(head ? &tail->next : &head) = first` : 192.
- **`ask_sjis_to_jis`** (7) : l'image copie `c` (r4 → r6), prend `lo` dans la copie et `h` dans `c` ; SHC propage la
  copie `w = c` dans `lo`. Formes : `lo` dans la condition (79 à 93), `int w`, `register w`, `lo = w & 0xFF`
  (7) ; **forme nouvelle** : sans `w`, le paramètre `c` modifié à sa place (`c -= 0x7E`…), `h = (unsigned
  short)c >> 8; lo = c;` : SHC copie alors `c` dans un registre, `lo` vient de la copie et `h` de r4, comme
  l'image ; restent les noms de registres (copie r5, `h` r6, `h2` r5 ; image r6, r5, r4) : 19 octets. Ordre et
  `register` des déclarations, type de `h` : 16 à 55 ; second paramètre factice (diagnostic, pour libérer r5) : 19, sans effet.
- **`mdmOpen`** : voir « Gain ».
- **`ask_analyze`** (7) : deux écarts. La copie `e = end` (P9.1000) met `sg->words` en r3 comme l'image, mais SHC
  remplit alors le créneau du `bf` avec `mov.l @(4,r15),r5` (`bf.s`) ; l'image ne le remplit pas. Sans `e` : le
  `bf` est juste mais `sg->words` revient en r2 (13). `e` dans le second appel ou les deux : 82. `permute.py`
  depuis la forme sans `e` retrouve la copie (7). Reste aussi r12/r11 pour le résultat d'`ask_select_phrase`.
- **`ask_codes_to_sjis`** (6) : l'image fait `mov r4,r12` (`s = src`) avant les rangements de `dst` et `n` en pile.
  `src` utilisé directement (sans `s`) : 20 (la copie reste après, `i` et `p` échangés) ; sans `&n; &dst;` : 152 ; `s = src` en initialiseur de déclaration : 6.
- **`des_pc2`** (9) : l'image garde i, 28, 1, a, b dans r14, r12, r11, r9, r8 (r13 et r10 libres) et 0 dans r1. Essais :
  `bit &= 1` à part (112), copies de `c` et `d` (114), `register` sur `c`, `d` (134), borne 48 en locale (124),
  `i` ou `t` non signés, `a`, `b`, `bit` signés (9 à 11), `bit` en `unsigned char` (109).
- **`pp_ipcp_check`** (2) : l'adresse de l'octet lu par `pullchar` en r3 (image r2). Ternaire inversé : 11 ;
  `(byte_t)` ou `*&` : 2.
- **`wave_strstr_nocase_substring`** (7) : `n` (r10 dans l'image) et `end` (r9) échangés. `end` en `unsigned char *`,
  `n` calculé d'abord, `end > p` : 7 ; `plen--` à sa place : 113.
- **`x509_parse_attribute`** (4) : lecture seule. La case `@(4,r15)` est écrite et jamais relue dans l'image (écriture
  morte de `n`, gardée par `&n;`). L'image copie `t.len` dans r5 avant l'écriture ; ici l'écriture vient d'abord et
  SHC relit `t.len` (son adresse est prise). Les formes « `n = t.len` dans l'appel » sont déjà notées (36).
- **`comkan_kouho_kind`**, **`ask_sysdic_lookup_exact`**, **`ask_seg_find_phrases`**, **`caseD_14`**,
  **`waveMail_convert_to_internal`** : écart relu (tableau), aucune hypothèse neuve hors de celles déjà notées dans
  les fichiers ; `permute.py` seulement là où le tableau l'indique.

## Points à trancher

1. `mdmOpen` : le cast `(signed char)` dans le test d'entrée est la seule forme trouvée pour garder un test
   sans `extu.b` avec une globale `unsigned char`. Même sens ; à garder ou à refuser selon le goût de la
   relecture (pas de pragma, pas de `volatile`, pas de structure).
2. `mdm_api.c` n'a plus de `near` : l'en-tête reste `@unit-partial` ; à passer en unité complète si l'objet
   8C2047FC-8C20502F est entier dans le fichier.
3. Type de `mdmOpenStatus` passé de `char` à `unsigned char` dans la preuve : si un outil (`check_types`,
   `proof_signatures`) lit les `extern` des preuves SHC, la globale 8C51530C change de type.
4. `mw_compare.py --diff` aligne mal la colonne de l'image après un pool masqué (deux listes décalées) : un
   diff aligné par adresse aiderait les lots SHC (le script de brouillon `dd.py` le fait).

## Écarts aux consignes

- `ask_phrase_candidates` : une variante jetable qui changeait le sens (écriture ajoutée dans `last`) a été compilée
  par erreur de saisie ; non comptée, non retenue.
- Variantes de diagnostic (constantes changées dans `mdmOpen`, second paramètre dans `ask_sjis_to_jis`) : comptées,
  jamais proposées comme preuve.
- Les fonctions relues sans essai neuf (`x509_parse_attribute`, `ask_sysdic_lookup_exact`, `ask_seg_find_phrases`) n'ont
  pas eu de `permute.py` : leurs recherches passées (5 à 6 × 10 min) étaient déjà sans gain, le temps est allé aux
  formes de départ nouvelles.
- Plafonds tenus : au plus 22 variantes et 30 minutes de `permute.py` par fonction, deux recherches en même temps.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 13 fichiers du lot (après le gain) : 13/13 comme attendu, 248 fonctions identiques,
  0 échec. `mdm_api.c` : 18/18.
- `tools/check_proofs_symbols.py -v` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 248 des 13 fichiers, chacune repassée dans
  `mw_compare.py` : **20/20 MATCH**.
- Relecture du sens de la forme gagnante de `mdmOpen` : `(signed char)x != 1` et `x != 1` donnent le même
  résultat pour tout `x` de 0 à 255 ; `ret = 1` remplace `ret = mdmOpenStatus` juste après `mdmOpenStatus = 1`
  et un appel qui ne remet pas la globale à une autre valeur que 0 ou 1 (`mdmSetCommState` ne l'écrit pas).
