# Feature Specification: Phase 19 — audit des dumps, classes hors TObject, unités, reliquats

**Feature Branch**: `018-dumps-audit-roots-units`

**Created**: 2026-10-19

**Status**: Ready (phase 18 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; précision de l'utilisateur sur les
dumps : « les ram dump ont été faits sur un serveur newserv avec des patchs activés, ça peut donc
fausser certains résultats ou non résultats » ([84]).

## Contexte (fin de phase 18)

- 22 dumps sur 23 portent des patchs client newserv ; l'état d'exécution vient d'une partie en
  ligne sur un serveur modifié ([84]) ; 432 globales, 134 champs, 150 noms de classes citent les
  dumps ; 41 globales concluent sur une valeur nulle ou constante ;
- `class_layouts.py` ne calcule de disposition que pour la famille `TObject` : 96 signatures
  sur 97 de 27 classes hors `TObject` gardent `void *this` ([82] §3) ;
- zone SDK : 20 faux débuts dans une charge utile recopiée en 8CE08300 ([81]) ; 3 `__sinit` du
  jeu ; modem DSP non nommé ;
- unités : `TFogEditor` 32/34, `TCameraEditor` 13/14, éditeurs de pose ([80], [78]) ;
- 8C0A8D08 / 8C0A8ED8 sont des méthodes de `TParticleEditor` à `this` non lu ([80]).

## User Stories

1. **US1 — Audit des faits tirés des dumps (P1)** : `check_globals.py` et la passe des objets
   vivants distinguent `pso-ram.bin` des dumps patchés ; relecture des conclusions « nul ou
   constant », des champs et des globales des domaines des patchs ; chaque fait qui ne tient
   que par des dumps patchés est marqué, corrigé ou retiré.
2. **US2 — Classes hors `TObject` (P2)** : dispositions pour les racines hors `TObject`
   (`TMaterialFade`, `TWindowPart`, `TDebugEdit*`…), `this` typé, champs.
3. **US3 — Unités (P3)** : +30 unités, ≥ 16 % ; blocages de [80].
4. **US4 — Reliquats (P4)** : charge utile 8CE08300 (données ou recouvrement), `__sinit`,
   méthodes à `this` non lu, derniers `FUN_` du jeu et noms spéculatifs.
5. **US5 — Flycast (conditionnelle)** : dumps hors ligne, sans serveur, pour l'état de référence.

## Success Criteria

- **SC-001** : 100 % des faits « dumps » classés (vierge / patché / indépendant) ; outils séparés ;
  corrections chiffrées ; `check_globals` vert.
- **SC-002** : ≥ 20 classes hors `TObject` avec disposition ; ≥ 80 `this` typés ; `check_types` vert.
- **SC-003** : ≥ 30 unités ; ≥ 16 % des octets recompilés.
- **SC-004** : charge utile traitée ; `named_pct` ≥ 98,3 %.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] (une absence dans les dumps n'est jamais
une preuve).
