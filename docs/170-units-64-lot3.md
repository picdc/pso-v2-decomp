# Phase 67 — unités, lot 3 (sous-agent, worktree phase67-units-3)

Spec : specs/066-units-72/. Départ : phase 66 close et ddf7e3ee. Une fonction ajoutée, neuf impasses
confirmées avec des formes nouvelles. Identifiant ajouté dans docs/45 : P8.205.

## 1. Résultat par unité

| Unité | Avant | Après | Détail |
|---|---|---|---|
| TObjCamera | 11/12 | **12/12 (complète)** | `render` 8C2558B8 prouvé par P8.205 |
| TOTrap | 66/68 | 66/68 | 8C140128, 8C140734 en impasse |
| TWindowShortListCtrl | 12/13 | 12/13 | 8C2403FC en impasse |
| subcommand_handlers_8C1951DC | 16/18 | 16/18 | 8C19547C, 8C1957F4 en impasse |
| TOHealGeneral | 12/13 | 12/13 | 8C1A08B4 en impasse |
| TObjPlayerEnding | 10/11 | 10/11 | 8C21F124 en impasse |
| TBoss3VoloptHiraisin | 13/14 | 13/14 | 8C150810 non retravaillé (formes déjà épuisées) |
| TWindowChallengeResult | 3/4 | 3/4 | 8C259390 en impasse (écart réduit de 34 à 32 octets, non versé) |
| TObjNpcBase | 49/50 | 49/50 | 8C120550 non retravaillé (formes déjà épuisées) |

`tools/match_units.py` : 955 unités complètes (954 + TObjCamera).

## 2. Fonction ajoutée

- `TObjCamera::render` 8C2558B8 (186 octets) : le prototype de l'unité déclare
  `njCnkEasyDrawMotion(void *o, float frame, NjMotion *m)` (flottant au milieu). L'ordre du SDK
  `(o, m, frame)` laisse 21 octets d'écart ; `(frame, o, m)` 12 octets ; une aide inline `(o, frame, m)`
  qui appelle le prototype du SDK 18 octets. Voir P8.205.

## 3. Impasses (formes nouvelles de cette passe)

- `find_afs_index` 8C140128 (TObjCMLoadAfsTextureReq.cpp, 2 octets : -1 en r0 au lieu de r7) :
  `int name_cmp`, `(long)c1 - (long)c2`, `unsigned long c1, c2` (162 octets), `long d;` séparé,
  `count <= mid`, compilateur r3 (85 octets). Le fichier est déjà en r3ide.
- `state_request_textures` 8C140734 (TObjCMLoadPlDataReq.cpp, 15 octets : résultat du `new` en r10
  au lieu de r12) : `operator new` de classe avec locale, `new` de placement (pire), trois ordres des
  paramètres du constructeur inline `(parent, flags, list, …)`, `(parent, afs, list, flags, bit)`,
  `(parent, flags, bit, list, afs)` : sans effet.
- `TWindowShortListCtrl::run_task` 8C2403FC (20 octets : `mov #-1 ; exts.w` sur la constante) :
  `const short NONE`, `(short)(long)-1`, `(long)(short)` des deux côtés, `-1L`, inline `none_item()`
  rendant `short` (sans effet) ; inlines `is_none(short)`, `is_none(long)`, `eq_s(long, short)` rendant
  `long` : 366 octets.
- `item_id_from_set_or_new` 8C1957F4 (3 octets : compteur en r0 au lieu de r3) : `0x4010000 + c++`
  (8 octets), `c++` séparé, affectation dans l'expression, locale `m`, `1 + n`, `unsigned long n`,
  `n = c++`, `n += 0x4010000`, double locale.
- `sub6x60_handler` 8C19547C (3 octets : lecture de l'étage par la copie de `cmd`) : `*(char *)(cmd + 1)`,
  pointeur `p++`, `((char *)cmd)[20]`, lectures inversées (10 octets).
- `heal_in_range_and_send` 8C1A08B4 (constante 0xFFFF étendue par `extu.w` dans l'image) : champ
  comparé directement, accesseur inline `client_id()` (trois formes), locale `unsigned short`,
  `(unsigned short)` sur le champ ; pragmas `opt_propagation off` (pire), `opt_common_subs off`,
  `opt_lifetimes off`, `optimization_level 2/3`, `opt_dead_assignments off`. Banc d'essai hors dépôt :
  énumération, `static const`, `(unsigned short)~0`, `(unsigned short)-1L`, locale u16, inlines à
  paramètres `unsigned short` (cinq formes) : mwshc n'étend jamais le littéral. Même phénomène que
  8C2403FC (constante étendue) : piste commune non trouvée.
- `TObjPlayerEnding` constructeur 8C21F124 (6 octets) : membre inline `place_at(long r, Vec3f *v)`
  (deux appels, 187 et 265 octets), locales `v` et `r` avant la copie (187 octets).
- `TWindowChallengeResult` constructeur 8C259390 (34 octets : registres r10..r14 des paramètres et des
  temporaires) : quatre ordres de déclaration de `l` / `i` (sans effet) ; `lines()[i << 1]` ou
  `[(long)(i * 2)]` remet `shll ; shll2` dans l'ordre de l'image (32 octets) ; `[i + i]` 44 octets ;
  aide inline du temps : les registres des paramètres deviennent ceux de l'image, mais l'aide imbriquée
  n'est plus développée (appel, 125 octets) ; aide aplatie : 252 octets ; aide du nombre : 165 octets.
- `TBoss3VoloptHiraisin::init` 8C150810 et `TObjNpcBase` constructeur 8C120550 : écarts relus
  (registres du bloc PV / de `use_second_vm`) ; aucun pattern P8.160..P8.174 ne s'applique (pas
  d'accesseur de modèle ni d'appel mixte dans la zone) ; non retravaillés.

## 4. Points à vérifier

- P8.205 prouve un prototype de `njCnkEasyDrawMotion` différent de celui du SDK Ninja (ordre des
  paramètres) ; le relocalisé est vérifié par `@sym` (fonction C). À décider : prototype local de l'unité
  ou correction des autres unités (elles passent avec l'ordre du SDK).
- docs/45 contenait déjà P8.173 et P8.174 non commités dans cette copie (sous-agent précédent).

## 5. Contrôles finaux et auto-contrôle

- `tools/run_proofs.sh tests/mwshc/units/TObjCamera.cpp` : 1 fichier, 0 échec.
- Suite complète `tools/run_proofs.sh` : 1092 fichiers, 0 échec, 0 erreur ; 8 688 fonctions
  recompilées à l'octet.
- `tools/check_proofs_symbols.py -v` : 0 contradiction ouverte.
- Auto-contrôle (graine 2026) : voir ci-dessous.

Auto-contrôle (graine 2026) : 26 affirmations numérotées (1 TObjCamera 11/11 MATCH ; 2 SDK : écart ;
3 P8.205 dans l'index ; 4 `(frame, o, m)` 12 octets ; 5 aide inline 18 octets ; 6 955 unités ; 7 suite
0 échec ; 8 8C140128 2 octets ; 9 `int name_cmp` 2 octets ; 10 `unsigned long c` 162 ; 11 r3 85 ;
12 8C140734 15 ; 13 `operator new` 15 ; 14 ordre `(parent, afs, …)` 15 ; 15 8C2403FC 20 ;
16 `is_none(short)` 366 ; 17 `0x4010000 + c++` 8 ; 18 `unsigned long n` 3 ; 19 lectures inversées 10 ;
20 accesseur `client_id()` 187 ; 21 `place_at(pl->rot_y…)` 265 ; 22 locales `v`/`r` 187 ;
23 `[i + i]` 44 ; 24 `[(long)(i * 2)]` 32 ; 25 aide du temps 125 ; 26 aide du nombre 165).
Tirage `random.sample(range(1, 27), 20)` : 1 2 4 5 8 10 11 12 14 15 16 17 18 19 20 21 22 24 25 26,
relus par `mw_compare.py`. Résultat : **19/20** au premier passage. L'item 2 était faux (« 10 mots »
repris de docs/166 ; mesuré : 21 octets), corrigé ici et dans P8.205. L'item 16 a été recompilé dans un
répertoire neuf (le fichier d'essai du scratchpad avait été écrasé) : 366 octets, conforme.
