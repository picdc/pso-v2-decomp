# Phase 70, lot 1 : TItemLoad, TChallenge, TBoss4Uro, TObjCMSprCharSelBG

## Point d'étape (fin du lot)

- **TItemLoad** : `tests/mwshc/units/TItemLoad.cpp` neuf, **+33 fonctions**, unité à **36/38**.
- **TChallenge** : `tests/mwshc/units/TChallenge.cpp` neuf, **+33 fonctions**, unité à **35/47**.
- **TBoss4Uro** et **TObjCMSprCharSelBG** : non commencées (reprise possible au lot suivant).
- Total : **+66 fonctions**. Suite complète : 1 163 fichiers, 0 échec. `check_proofs_symbols` :
  0 contradiction (deux « à relire » attendus : `load_prs_file` et `prs_file_free` sont le
  constructeur et le destructeur de `PrsFile`).
- Patterns : P8.420 à P8.428 dans docs/45.
- Une interruption pour limite d'usage au milieu de TItemLoad ; reprise sans perte.

## TItemLoad (8C193468-8C194584)

- Classes : `AfsReader` (vptr +0x14, vtable 8C27DD44), `AfsReaderBuffered` (8C27DD38),
  `TItemAfsReader` (8C27DD28), `TItemTextureAfs` (8C27DD18), `TItemModelAfs` (8C27DD08),
  `TItemTextureRequest` (TObject, 0x48 octets, 8C27DCEC), `PrsFile` (P8.422).
- Réglage de fichier : `#pragma inline_depth(4)` (destructeurs sur trois niveaux, P4.24).
  `start` et `poll` définis après `item_texture_afs_update` (P8.420).
- Formes : prédicats inline `(m_flags & N) != 0` (P3.2) ; `finished() == 1` (P5.12) ; bornes `!=`
  (P7.4) ; ordre des `case` (P7.13) ; `begin()` inline qui rend 1 ou 0, puis `== 1`.
- `tools/permute.py` : 8C194004 MATCH en 58 essais (borne copiée, P8.421, intégrée sans pragma
  après simplification) ; 8C193D60 MATCH seulement avec `opt_propagation off` +
  `opt_strength_reduction off` (non retenu) ; 8C194428 : rien en 3 127 essais.
- Impasses : 8C193D60 (5 octets) et 8C194428 (8 octets), P8.423.

## TChallenge (8C242D34-8C2444F4)

- État global `CModeStage` 8C346BE0 (0x514 octets, quatre fiches de 0xA4 octets en +0x274 ;
  `CModeRecordData` : couleur +0x02, titre +0x04, drapeaux +0x10, mort +0x30, temps +0x78).
  Tâche `TChallenge` (0x78 octets) : les fonctions qui reçoivent `this` dans r4 sont écrites en
  méthodes.
- `cmode_make_obfuscation_key` défini après `cmode_encode_obfuscated_value` (P8.420, même cause).
  Chaîne « Area00 » = 8C34721C + 11 (pool de chaînes de l'unité). `SysRtcDate` local de 12
  octets (cadre de `save_death_record`).
- Formes : `switch` à deux cas pour les tests de séquence ; retour `0xFFFFFFFC` (P8.424) ;
  pointeurs de membres statiques (P8.427) ; ancienne valeur gardée (P8.428).
- Impasses (sans `@addr`) : clé `shlr16 ; exts.w ; and` (8C2438C4, 8C243900, 8C24397C, 8C244410,
  P8.425) ; retours précoces (8C2443E4, 8C243A78, P8.426) ; 8C24346C (4 octets). Non écrites :
  8C243AA4, 8C243C0C, 8C243DB0, 8C243FBC, 8C244134 (les trois dernières et 8C243AA4 déplient la
  clé de P8.425).
- `tools/permute.py` : 8C24346C rien (2 755 essais) ; 8C2443E4 4 octets par une variante fausse
  (n'écrit plus la globale, rejetée) ; 8C2438C4 lancé en fin de lot (38 octets au départ).

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 66 `@addr` du lot, recompilées et relues contre leur nom de
  `functions.csv` : **20/20 conformes** (MATCH, rôle cohérent avec le nom).
