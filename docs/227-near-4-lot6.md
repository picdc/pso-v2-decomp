# 227 — Phase 123, lot 6 : `sdk_text` prouvé par les bibliothèques du kit (US2)

_Lot outilleur de la phase 123. Worktree `wt/p123-6`, branche `phase123-6`, base `81bf7380`.
2026-12-06. Brouillon : `scratch-6/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Fonctions de `sdk_text` (hors MAINANA) | 4 881 (642 904 octets) |
| Prouvées par la bibliothèque (`@library katana:`) | **3 462** (516 030 octets, 80,27 %) |
| Fichiers de preuve | 13, dans `tests/mwshc/sdk/` |
| Relocations vérifiées par `@sym` ou par l'adresse | 9 855 sur 12 370 (le reste masqué) |
| Rejetées | 482 (454 trop courtes, 18 noms différents, 7 relocations, 3 bornes) |
| Sans occurrence au début exact | 937 (dont 903 de 8 octets ou plus) |
| Contradictions de nom (`@sym` laissé masqué) | 1 (`_log10`) |
| `matched` | 13 874 → 13 874 (inchangé) |
| `shc_matched` | 1 115/1 176 → 1 115/1 176 (inchangé) |
| `sdk_matched` (nouveau) | 0/4 881 → **3 462/4 881**, octets 80,27 % |
| `handwritten_asm` (nouveau) | 3 |
| `matched_writable_pct` (nouveau) | 99,63 % (13 874 / 13 926) ; octets 98,62 % (98,60 % sans la liste) |
| `check_proofs_symbols.py` | 0 contradiction (18 446 fonctions ; `sdk/` : 1 798 identiques, 1 597 même rôle, 67 génériques) |
| Temps ajouté à la suite | ~4 s (13 fichiers) ; génération ~22 s, hors suite |
| Patterns versés dans docs/45 | aucun (pas de séquence de compilateur) |

## 1. Méthode

Outil versé : `tools/sdk_library_proofs.py`.

1. Lit chaque membre ELF des 43 archives et des objets `.obj` de `$KATANA_SDK_DIR/Gnu`
   (`mw_compare.parse_object(local_relocs=True)`, le même lecteur que la preuve).
2. Pour chaque fonction de `symbols/functions.csv` dans `8C34D000-8C418C84` hors
   `8C407A58-8C40B4FC` : cherche les fonctions de membre identiques au début exact. Comparaison
   de `mw_compare.py` : code, pool et bourrage jusqu'au symbole suivant de la section ; mots relogés
   masqués.
3. Garde seulement le **même nom** (préfixes `rNN.libX.a.` et `_` de tête ignorés). Un nom
   différent est signalé, jamais forcé.
4. Seuils : 8 octets au moins ; longueur du membre au moins égale à la taille de
   `functions.csv` (sinon borne à revoir). Fonctions courtes (< 32 octets) : la règle « unicité ou
   même nom » est tenue par le même nom ; 693 courtes prouvées, 627 à occurrence unique, 66 à deux
   occurrences ou plus (acceptées par le nom).
5. Plusieurs membres du même nom (versions, `libX` et `libX_d`, `libsofdec` et `libsofdecfx`) :
   on garde celui dont les relocations s'accordent avec l'image.
6. Relocations nommées vers un nom de `functions.csv` ou `globals.csv` (une seule adresse) :
   `@sym` (adresse du CSV, jamais de l'image). L'outil rejoue la comparaison de `mw_compare.py`
   en mémoire. Un `@sym` contredit par l'image est retiré et signalé. Une fonction qui diffère
   encore n'est pas prouvée.
7. Fichiers : un par bibliothèque (`katana_<lib>.c`), découpé quand un symbole étiqueté est
   défini par deux membres (`katana_libninja_2.c` : seconde copie statique de
   `_njCnkInterpolatesF3`). Contenu : `@library`, `@sym`, `@addr` ; aucun octet du kit.

Commande : `python3 tools/sdk_library_proofs.py --write [--report DIR] [--rows FICHIER]`. Sans
`--write`, comptes seulement. Les fichiers sont régénérés à l'identique (tri déterministe).

## 2. Changements d'outils

- `tools/mw_compare.py` :
  - `@library katana:Gnu/strt2.obj strt2.obj` : un objet simple est son propre membre.
  - Relocation nommée `R_SH_DIR32` d'un membre du kit : le mot en place s'ajoute à l'addend
    (GNU as pour SH le garde en place, comme pour les relocations de section). Sans ce
    correctif, 37 `@sym` étaient faussement contredits (`_CMD_BUF+2`, `__nj_screen_+k`…). Les
    5 fichiers `@library katana:` existants passent encore (31 fonctions).
- `tools/run_proofs.sh` : liste aussi `tests/mwshc/sdk/*.c`. Sans le kit, ces fichiers sont
  SKIPPED (code 0 vérifié avec `KATANA_SDK_DIR=/nonexistent`).
- `tools/coverage.py` : colonnes `sdk_matched`, `sdk_matched_bytes_pct`, `handwritten_asm`,
  `matched_writable_pct`, `matched_writable_bytes_pct`. Les colonnes existantes sont inchangées.
- `tools/match_units.py` : docstring de `not_counted()` seulement. Aucun changement de logique :
  les fonctions de `sdk_text` ne sont ni des fonctions du jeu (`match_candidates`) ni des îlots
  SHC, donc `matched`, `shc_matched` et `units_complete` ne bougent pas.
- `check_proofs_symbols.py`, `translation_units.py` : rien à changer (0 contradiction).
  `function_bounds.proof_starts()` ne lit pas `tests/mwshc/sdk/` : aucun début nouveau.
- `symbols/handwritten-asm.csv` (nouveau, `address,name,note`) : `program_entry_start`
  8C010000, `prs_decompress` 8C078B28, `system_restore_bios_vectors_disabled` 8C21A4C0.
  `coverage.py` les sort du dénominateur de `matched_writable_*` seulement.

## 3. Par bibliothèque

| Bibliothèque | Prouvées |
|---|---:|
| libninja | 912 (dont 1 dans `katana_libninja_2.c`) |
| libsofdec | 677 |
| libmodem | 565 |
| libshinobi | 543 |
| libsg_mw | 213 |
| libtcp | 210 |
| libcri_adxs | 187 |
| libsg_sd | 146 |
| libsofdecfx | 4 |
| strt2.obj | 3 |
| libdmcast | 1 |
| libkamui2 | 1 |

Écart avec le recensement de la phase 122 (3 417 dont 3 400 du même nom) : celui-ci ignorait le
bourrage final et un membre plus court ; ici le bourrage compte et le choix entre versions suit
les relocations. Les deux `FUN_` du recensement (`njFadeDisable`, `njFadeEnable`) ont été renommés
en phase 122 : ils sont prouvés ici.

## 4. Rejetées

- **Trop courtes** (454) : même nom mais moins de 8 octets (`rts ; nop`, retours de constante).
  Dont `njCnkSetSimpleMultiLightVector` 8C3A6804 et `njCnkSetEasyMultiLightVector` 8C3D0FB0
  (membre de 4 octets contre 56 : borne à revoir, phase 122).
- **Bornes** (3) : `pdVmsLcdBlt` 8C37ECB0 (membre 60 contre 208), `njTexMemCopy` 8C38F3A0
  (10 contre 160), `njLoadTextureLN` 8C391DCC (40 contre 3 138). Débuts manquants : docs/226 lot 7.
- **Relocations** (7) :
  - autre version du membre (relocation interne différente) : `mwSfdExecDecSvrHndl` 8C34EB30,
    `mwPlySetCompoMode` 8C34F4CA ;
  - pool dans un autre ordre (autre version) : `gdFsGetGdDcf` 8C375430 (l'image appelle
    `gdGdcReqCmd` 8C385550 là où le membre attend `gdGdcGetDrvStat`), `buUnmountDisk` 8C380070
    (`vmsfs_c_setparam` à la place de `vmsfs_c_setfunc`) ;
  - copie statique en double : `njCnkEasyShapeLinearPoint` 8C3A4C54,
    `njCnkEasyMultiShapeLinearPoint` 8C3A50C8, `njCnkSimpleShapeLinearPoint` 8C3A5AE4 appellent
    la copie 8C396A92 de `_njCnkInterpolatesF3` ; l'étiquette du fichier vise 8C3A63E6.
- **Noms différents** (18 ; 17 au recensement de la phase 122). Aucun n'est renommé. Tous sont
  des hasards de code court ou générique :

| Adresse | Nom de functions.csv | Symbole du membre | Cause |
|---|---|---|---|
| 8C34F818 | mwPlySfdFinish | `_SFMPS_Finish` (14 o.) | appel de queue masqué, code générique |
| 8C35AC74 | mwGscStop | `_mwGscStart` (14 o.) | même forme, constante différente masquée |
| 8C35ACAE | mwGscExecServer | `_mdmCountryCodeClose` (32 o.) | `rts ; nop` puis mots masqués (hasard de masquage) |
| 8C35DAAA | ADXT_SetDrctLvl | `_ADXT_SetTranspose` (10 o.) | accesseur de champ, même forme |
| 8C35DAC0 | ADXT_SetFx | `_ADXT_SetTranspose` (10 o.) | idem |
| 8C35DACA | ADXT_GetFx | `_ADXT_SetFilter` (10 o.) | idem |
| 8C35DADE | ADXT_GetFilter | `_ADXT_SetTranspose` (10 o.) | idem |
| 8C35F9B6 | gdCiTell | `_ADXSJD_GetTotalNumSmpl` (12 o.) | accesseur, même forme |
| 8C35FA9E | gdCiGetNumTr | `_ADXSJD_GetOutBps` (12 o.) | idem |
| 8C35FC86 | gdci_clear_handle | `_MPSLIB_InitErrInf` (10 o.) | mise à zéro, même forme |
| 8C36B654 | mwMngPreInit_wrap | `_njSetFogDensity` (12 o.) | enveloppe, cible masquée |
| 8C37300C | sfh_clear_buffer | `_MPSLIB_InitErrInf` (10 o.) | mise à zéro, même forme |
| 8C373020 | sfh_clear_entry | `_SFHDS_InitFhd` (12 o.) | idem |
| 8C379C60 | malloc9 | `_malloc` (10 o.) | enveloppe `jmp`, cible masquée |
| 8C38B6E8 | njSetFadeColor | `_mdmCountryCodeClose` (32 o.) | hasard de masquage |
| 8C391198 | modff_wrap | `_njFraction` (20 o.) | enveloppe `jmp`, cible masquée |
| 8C3C34D0 | kmcalbac_null_callback | `_mdmCountryCodeClose` (32 o.) | hasard de masquage |
| 8C3F6A16 | _target_set_earth_relay__FUc | `_mdmCountryCodeClose` (32 o.) | hasard de masquage |

- **Sans occurrence** (937) : autre version du membre, code hors `Gnu/` (MAINANA voisin, code
  propre au jeu), ou bornes de `functions.csv` qui ne tombent pas sur un symbole du membre.

## 5. Contradiction de nom

- `_log10` (libsg_sd, `sdPstmCalcHzToBaseNote` 8C350A74) : l'image appelle 8C12BA18, nommé
  `log10f` dans `functions.csv` ; `_log10` y est 8C12F050. Le `@sym` est retiré (relocation
  masquée) ; la fonction reste prouvée par ses autres octets. À trancher : 8C12BA18 est
  probablement le `_log10` de la libc SHC (double = simple précision avec `-fpu=single`).

## 6. Débuts internes couverts

93 fonctions prouvées ont un membre plus long que leur fonction de `functions.csv` : leur étendue
couvre 324 autres débuts de `functions.csv` (fonctions statiques sans symbole dans le membre ; SHC
ne donne pas de taille). Exemple : `_at_commands__Fv` 8C3DE398 couvre `atcom_parse_command`
8C3DE3BC. Par bibliothèque : libmodem 37, libshinobi 17, libninja 15, libtcp 13, libsofdec 8,
libsg_sd 3. Ces 324 fonctions sont identiques à l'octet mais **non comptées** (aucune étiquette :
pas de symbole à nommer).

## 7. Suite et temps

- `tools/run_proofs.sh tests/mwshc/sdk/*.c` : 13 fichiers, 3 462/3 462, 0 échec, 3,7 s.
- Suite complète : 4 min 27 s, 0 échec (§ 9). Le temps ajouté (~4 s) est très en dessous de 2 minutes : aucune
  option d'exclusion n'est nécessaire.
- `KATANA_SDK_DIR=/nonexistent` : fichiers SKIPPED, code 0.

## 8. Points à trancher

1. Intégrer les 3 462 lignes de `scratch/p123/lot6-rows.csv` dans `symbols/proofs.csv` (format
   des lignes `@library` de la phase 122).
2. `_log10` / `log10f` 8C12BA18 (§ 5).
3. Débuts internes (§ 6) : les compter un jour exigerait une étiquette sans symbole (par exemple
   `// @covers ADDR`) ; non fait.
4. `handwritten-asm.csv` : autres candidats ? `fabsf` 8C12CAF8 est déjà prouvé par la bibliothèque
   (îlot SHC). Le startup `strt1.obj` du kit ne contient aucun code (8C010000 reste à part).
5. Faut-il régénérer `tests/mwshc/sdk/` à chaque passe ? Non proposé : la génération demande le
   kit, la suite le vérifie déjà.

## 9. Auto-contrôle et suite complète

Auto-contrôle (graine 2026, 20 fonctions tirées parmi les 3 462) : extraction indépendante
(`sh-elf-ar x`, `sh-elf-objdump -t/-r`, `sh-elf-objcopy -j SECTION`), comparaison à l'image sur
la taille de `functions.csv`, mots relogés exclus : **20/20 identiques**.

Suite complète (`tools/run_proofs.sh`, outils finaux) : 1 399 fichiers, 1 399 conformes,
**0 échec**, 0 erreur ; recompilées 15 032, bibliothèque 3 537 (3 462 de `sdk/` + 75 déjà là) ;
relocations 82 445 sur 86 677 vérifiées. Durée 4 min 27 s (machine chargée par les autres lots),
dont ~4 s pour `tests/mwshc/sdk/`.
