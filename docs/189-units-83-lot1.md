# Phase 86, lot 1 : access_ppp_tcp, objets pppchap et pppcon

Spec : `specs/085-mix-3/`. Worktree `phase86-1`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single
-size` (docs/45 P9.1, P9.41, P9.62) ; `-macsave=0` pour `pppcon` (`muls.w` sans sauvegarde de
macl dans `go_delay`, `WaitString`, `WaitStringConnect`).

## 0. Résumé

- **8 fonctions prouvées à l'octet**, en **2 fichiers** `tests/mwshc/shc/` (`@unit-partial
  access_ppp_tcp`). 19 fonctions restent `// near`, chacune avec son écart.
- Les deux objets sont **écrits en entier** (27 fonctions, 5 260 octets de texte). Sur les 19
  « near », 13 ont le code de l'image à l'octet près : seuls le pool ou une cible de `bsr` sont
  décalés, parce qu'une fonction « near » placée avant change l'endroit où SHC vide le pool (P9.166).
- **docs/45** : P9.180 à P9.189 et 10 lignes d'index (après la ligne P9.166).
- L'objet de `PP_doppp_close` / `PP_doppp_active` est `pppcmd.obj` (8C2002F8-8C20032B). Il est
  déjà prouvé : `ppp_pppcmd.c`, 2/2 (phase 83). L'« objet inconnu » de docs/188 §5 est donc connu.
- **Non tentés** (usage) : `ppp` (identique, 0xCF8 octets), `pppapi`, `pk_drv`, `mdmAPI_` (autre build
  que le membre R10.1 : 1 513, 1 833 et 1 130 octets différents, docs/187 §1), le reste de
  `mdm_scif_*`.

## 1. Méthode

- Membres R10.1 de `ppp.elf.lib` désassemblés au brouillon (`sh-elf-objdump -dr`, P9.112). On y lit
  les bornes, les relocations nommées et leurs addends, les symboles de `.data` et de `.bss`, et
  `.rodata`. Rien de ces sorties n'est versé.
- Adresses des sections, tirées des valeurs du pool de l'image : `pppchap` .bss 8C513860, .rodata
  8C2EC3E8 ; `pppcon` .bss 8C513A00, .data 8C337F68, .rodata 8C2EC460.
- Variantes par `try.py` au brouillon (remplacements textuels, une compilation chacun). Quatre
  passes de `tools/permute.py` de 3 minutes : aucune correspondance.

## 2. Fichiers créés

| Fichier | Objet | Prouvées | near (code identique) | near (écart réel) |
|---|---|---:|---|---|
| `ppp_pppchap.c` | `pppchap` 8C1FFA98-8C2002F7 | 3/12 | `pp_chap_timeout`, `PP_dochap_user`, `PP_chap_proc`, `PP_chap_init`, `PP_chap_local`, `PP_chap_remote`, `PP_chap_monitor` | `pp_chap_recv_challenge`, `pp_chap_recv_response` |
| `ppp_pppcon.c` | `pppcon` 8C20032C-8C200F57 | 5/15 | `pp_flush_direct_recv`, `get_word`, `go_dial`, `go_wait`, `go_delay`, `WaitString`, `get_ppp_info` | `PP_GoScript`, `WaitNstrRecv`, `WaitStringConnect` |
| **Total** | | **8/27** | 14 | 5 |

Prouvées : `pp_chap_make_challenge`, `pp_chap_shutdown`, `pp_chap_done` ; `get_line`, `sp_skip`,
`get_cmdno`, `get_arg`, `go_send`. Toutes les relocations des fonctions prouvées sont vérifiées
(`@sym`), sauf les chaînes de la section C (masquées).

Noms : ceux de `symbols/functions.csv`. Les statiques sans symbole du membre portent le nom du csv
(`pp_chap_*`, `pp_flush_direct_recv`). Noms locaux aux preuves (`@sym`) : `pp_chap_packet`
(8C513868, copie du paquet de défi), `pp_chap_data` (8C5138E8, chap_s), `pp_chap_user_buf`
(8C5138F4), `pp_chap_pass_buf` (8C513974), `pp_script_macro_value` (8C513A08), `scr_command`
(8C337F68), `scr_macro` (8C337F8C), `ArgTypeTbl` (8C2EC460), `pppcon_dbg_fmt` (8C2EC4B0), `argstr`
(8C513A84), `argnum` (8C513E84), `_ppp_info` (8C513A2C). Ces noms viennent de la table de symboles
du membre (`scr_command`, `scr_macro`, `ArgTypeTbl`, `argp`, `argstr`, `argnum`, `_ppp_info`,
`PP_ConnectRate`, `pp_wait_time_*`) ou du rôle lu dans le code. `symbols/proofs.csv` n'est pas touché.

## 3. Faits de source

- **pppchap** : CHAP MD5 d'ACCESS calqué sur `ppppap.c`. C'est `fsm[3]` de `ppp_s`.
  `chap_constants` en .rodata+0 : « Chap », 0xC223, fsmi 3, 1 essai, 5 refus, 60 000 ms, free et
  reset..stopping = `PP_fsm_no_action`, makereq = `pp_chap_make_challenge`, quatre
  `PP_fsm_no_check`.
  - `.bss` : octet de pullchar +4, longueur du défi (u16) +6, copie du paquet de défi +8
    (128 octets), chap_s {username, password, message} +0x88, tampons de 128 octets +0x94 (nom) et
    +0x114 (mot de passe). Taille 0x194.
  - Défi : `_PP_srandom()`, puis longueur `(_PP_random() & 31) + 16`, puis octets `_PP_random()`,
    puis le nom.
  - Réponse calculée : MD5(id ‖ mot de passe ‖ défi reçu). Réponse reçue : comparée par `memcmp`,
    mais les deux branches sont identiques (P9.180). L'image répond toujours SUCCESS (3) avec
    « Wellcome!! » et rend 0 : la réponse du pair n'est **jamais vérifiée**.
  - `pp_chap_done(fsm, int flag)` ne teste que le bit 0x10 et efface 0x20 si `flag == 0x10`.
    `pp_chap_shutdown` ferme `fsm[3]` puis `fsm[Lcp]`.
  - `PP_dochap_user(user, pass, void *)` tronque à 127 caractères et copie dans les tampons
    statiques. `PP_chap_local` et `PP_chap_remote` rendent 0.
- **pppcon** : interprète du script de numérotation (`pppcon\pppcon.c`, traces `dbPrint` aux lignes
  121, 132, 135, 183 et 186).
  - Commandes `scr_command` = {DIAL, dial, SEND, send, WAIT, wait, DELAY, delay} : le numéro de
    commande vaut l'indice / 2.
  - `ArgTypeTbl[4]` = {nombre d'arguments, types[4]} ; type 0 = chaîne (`argstr[4][256]`),
    type 1 = nombre (`argnum[]`, int16). `argp[4]` pointe sur les arguments.
  - Macros `scr_macro` = {%t, %u, %p, %i, %%} : remplacées par les quatre chaînes de la structure
    passée à `PP_GoScript` (+20..+32) et par « % ».
  - `go_dial` envoie ATDT/ATDP + préfixe + numéro + CR, puis attend `WaitStringConnect`.
    `WaitStringConnect` rend 2 sur BUSY, ERROR ou DELAYED, 3 sur NO CARRIER ou NO DIALTONE, 4 sur
    délai dépassé. Sur CONNECT, la vitesse décimale qui suit va dans `PP_ConnectRate`.
  - Dans `get_word`, l'échappement `\xHH` calcule une valeur mais écrit le dernier caractère lu.
    Pour a..f, le calcul retire 38 au lieu de 87. Ce sont des bogues de l'image, reproduits.
  - `get_ppp_info` copie un état de 84 octets (`PP_GetPPPStatus`) dans `_ppp_info` (72 octets) :
    six adresses de 4 octets, puis des mots tronqués en demi-mots.

## 4. Impasses et formes essayées

- **`pp_chap_recv_challenge`** (556 octets dans l'image, 552 ici) et **`pp_chap_recv_response`**
  (584 contre 588). L'image garde le résultat brut de `pullchar` (r11) et sa copie étendue (r14),
  le zéro dans r8, et le pointeur du nom en pile. SHC n'en garde qu'un seul.
  - Essais : `value_size` et `name_len` en int16, int ou register ; variable `c` intermédiaire ;
    `len - (value_size + 1)` ; ordre des déclarations ; permute.py (391 → 214 et 440 → 301 octets,
    formes sans sens).
  - Ces deux écarts décalent les pools des sept fonctions suivantes, dont le code est identique.
- **`WaitNstrRecv`** (même taille). L'image garde `buf` en pile et écrit par `@(r0,r14)`, avec `&c`
  dans r8 ; SHC réduit `buf + i` en pointeur.
  - Essais : `i` en register, int ou int16 ; `c` en tableau ; `while` ; `buf[i++]` ; `continue` ;
    `char buf[]` ; permute.py (110 → 66 octets).
  - Son pool, partagé, est vidé dans `get_word` dans l'image : `pp_flush_direct_recv` et `get_word`
    en sont décalées.
- **`PP_GoScript`** (même taille). Les registres de `info` et de `cmd` diffèrent, et le registre gardé
  pour `dbPrint` aussi : le format dans l'image, le nom de fichier ici.
  - Essais : chaînes extern ou littéraux, prototype `dbPrint(int, ...)` ou sans prototype, `cmd` int
    ou int16, `register` ; permute.py (59 → 50).
- **`WaitStringConnect`** (même taille) : les sept adresses `buf + N` précalculées sont dans d'autres
  registres. permute.py : 130 → 102 octets.
- Pistes non suivies faute d'usage : écrire `ppp.obj` (identique à l'image, 10 fonctions), puis les
  objets d'un autre build (`pppapi`, `pk_drv`, `mdmAPI_`), qui demandent une lecture complète de
  l'image et non du membre.

## 5. Points à vérifier par l'agent principal

- `globals.csv` : 8C513A2C `ppp_info_block` est `_ppp_info` du membre (symbole global). 8C5138E8
  (`r10_libppp_a__PP_chap_init_data_8C5138E8`) est la structure chap_s {username, password,
  message} (12 octets, pas u32[4]). 8C513A08 `ppp_script_params` (u32[5]) contient les remplacements
  des macros (`pp_script_macro_value`). 8C513A78 `pp_go_script_ptr` est `argp[1]`, et 8C513A7C
  (`ppp_script_cursor`) est `argp[2..3]` : c'est `argp[4]` (8C513A74). Pour `scr_command`,
  `scr_macro`, `ArgTypeTbl`, `argstr` et `argnum`, on peut prendre les noms du membre.
- Signatures :
  - `PP_GoScript`, `WaitNstrRecv`, `get_line`, `get_word`, `sp_skip`, `get_cmdno`, `go_*`,
    `WaitString` et `WaitStringConnect` rendent int16.
  - `get_arg(int, int, char *, int *, int *)` ne rend rien.
  - `get_ppp_info` ne rend rien, et sa sortie anticipée laisse r0 tel quel.
  - `PP_direct_pk_stat`, `PP_direct_pk_recv`, `PP_direct_pk_send` et `PP_GetPPPStatus` rendent
    int16 (`exts.w` chez l'appelant).
  - `PP_ntohcnf` rend int16 pour `PP_chap_proc` (P9.107), alors que `ppp_ppppap.c` le déclare int.
- Le format `"DEBUG: %s(%d)\n"` de pppcon est un tableau const de .rodata, placé juste après
  `ArgTypeTbl` (observé, non prouvé : `PP_GoScript` reste « near »). `mw_compare.py` lit
  maintenant les chaînes à `\n` (P9.149).
- `PPP_CloseRequest` (8C337F50) est une variable (lue par `mov.l @r3`), pas une fonction.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : voir §8.
- `python3 tools/check_proofs_symbols.py -v` : voir §8.

## 7. Auto-contrôle (graine 2026)

On tire 20 éléments parmi les `@addr` et `@sym` des deux fichiers (`random.seed(2026)`,
`random.sample`). Chacun est relu contre `functions.csv` et `globals.csv`. Le comparateur vérifie
aussi les valeurs de pool des fonctions prouvées.

Résultat : **20/20 conformes**.
- 16 noms sont identiques aux csv (avec ou sans le préfixe `r10.libppp.a._`).
- `argstr`, `argnum` et `scr_macro` sont absents des csv. Ce sont des symboles du membre, et leur
  adresse se recalcule par section + addend.
- `_ppp_info` correspond à `ppp_info_block` dans `globals.csv` (point de §5).

## 8. Résultats des contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1293 as expected: 1293 failed: 0
  errors: 0` ; `recompiled 13705` ; 30 contre-épreuves ; relocations 61 895 / 63 317.
- `python3 tools/check_proofs_symbols.py -v` : 13 670 fonctions prouvées, **0 contradiction**,
  0 exception périmée. Les « À RELIRE » listés sont antérieurs et hors de ce lot.

## 9. Usage

Environ 0,6 M jetons (estimation), en deux séances (une limite d'usage entre les deux). Le coût
vient surtout de la lecture des membres `pppchap` et `pppcon`, des variantes de registres et de
quatre passes de `permute.py`.
