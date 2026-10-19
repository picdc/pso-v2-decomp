# 84 — Dumps pris sous newserv avec des patchs client : portée et limites

_2026-10-19. Précision de l'utilisateur : « les ram dump ont été faits sur un serveur newserv avec
des patchs activés, ça peut donc fausser certains résultats ou non résultats »._

## Ce qui était déjà su ([01], [15])

- **Code** : seul `pso-ram.bin` a un code vierge. C'est lui qui fait la baserom, et il est
  identique à l'image décodée depuis le disque, sans aucune différence inexpliquée ([15]).
  L'analyse statique (Ghidra, preuves `mwshc`, signatures, noms) ne lit donc pas de code patché.
- `tools/memory_map.py` exclut les sites de patch connus : une instruction patchée ne devient pas
  une variable.
- `tools/data_tables.py` accepte une différence avec un dump seulement si elle porte sur les mots
  qu'écrit `UltimateMapFix.s`, avec les valeurs du patch.

## Mesure (2026-10-19)

**22 dumps sur 23 portent des patchs.** Huit sites témoins ont été testés : ExpShare, ItemLossPrevention, NoWeaponDrop,
RareDropNotifications, UltimateMapFix, NpcInfiniteItems, NpcRevive et le site de 8C01B6A4 :

| Dumps | Sites patchés |
|---|---|
| `pso-ram.bin` | 0 |
| `pso-ram-death-no-bp`, `pso-ram-human-plus-npc`, `pso-ram-npc-tag` | 2 |
| les 16 autres `pso-ram-*`, `inv-T0..2` | 6 ou 7 |

Patchs `2OEF` présents dans `../pso-solo-enhancement/newserv/system/client-functions/` :
- `ExpShare`, `ItemLossPrevention`, `NoWeaponDrop` ;
- `RareDropNotificationsDC`, `RaresInQuests` ;
- `NpcInfiniteItems`, `RestockNpcsDC`, `NpcRevive`, `ReviveNpcsDC` ;
- `UltimateMapFix`, `ExitAnywhere`, `FastTekker`, `InvisibleMag`, `DisableIdleDisconnect` ;
- `Get/SetExtendedPlayerInfoDC`, `VersionDetect`.

Écritures hors du code :
- `UltimateMapFix` réécrit `map_variations_ultimate` (8C32FED0…, quatre entrées) et place de
  nouvelles tables en 8C008100–8C0081BF (19 dumps sur 23 ; `pso-ram.bin` vierge) ;
- `ExitAnywhere` remet à zéro `is_in_quest`, `dat_source_type`, etc. ;
- `SetExtendedPlayerInfoDC` écrit un personnage fourni par le serveur dans les tampons
  `char_file_part1/2` ;
- les trampolines vont dans le bourrage 8C296BA0–8C299673 (zéros dans `pso-ram.bin`).

## Ce qui peut être faussé

L'état d'exécution des dumps (tas, `.data`, `.bss`) vient d'une partie **en ligne sur un serveur
modifié**, avec des patchs qui changent le comportement :
- expérience partagée ;
- objets non perdus ;
- consommables des PNJ infinis ;
- réanimation des PNJ ;
- objets rares en quête ;
- sortie de quête partout ;
- personnage injecté par le serveur.

1. **Résultats** : un nom ou un type de champ ou de globale tiré **d'une valeur** des dumps dans
   ces domaines peut refléter le patch, et non le jeu.
   Exemples à risque :
   - quantités d'objets des PNJ ;
   - compteurs d'expérience ;
   - drapeaux de mort et de réanimation ;
   - état de quête ;
   - contenu du fichier de personnage.
2. **Non-résultats** : « 0 dans les 23 dumps », « jamais écrit », « vtable jamais vivante »
   reflètent le **contexte** (en ligne, newserv, scènes jouées), pas le jeu. Les modes hors ligne
   et les écrans que newserv court-circuite n'apparaissent pas.

Volume concerné, d'après les notes des lignes :

| Fichier | Lignes | Notes citant les dumps | Remarque |
|---|---:|---:|---|
| `globals.csv` | 450 | 432 | `check_globals.py` vérifie tout sur les 23 dumps ; 41 notes concluent sur une valeur nulle ou constante |
| `field-names.csv` | 3 821 | 134 | passe des objets vivants de `field_names.py` / `class_layouts.py` |
| `class-hierarchy.csv` | 1 148 | 150 | noms lus à l'exécution (`m_name`), peu sensibles aux patchs |
| `data-tables.csv` | 78 | 77 | déjà protégé contre `UltimateMapFix` |

Les noms de fonctions (`analysis-names.csv`, 16 notes citent les dumps) et les signatures ne
reposent presque pas sur les dumps.

## Suite

- **Phase 19** : audit des faits tirés des dumps.
  - Séparer `pso-ram.bin` des dumps patchés dans `check_globals.py` et dans la passe des
    objets vivants.
  - Relire les 41 conclusions « nul ou constant » et les champs du domaine des patchs.
  - Marquer `dumps-patched` dans la note quand un fait ne tient que par des dumps patchés.
- **Dumps propres** : à la prochaine séance Flycast ([51], [66]), prendre des dumps **hors
  ligne, sans serveur**, avec l'image d'origine si possible. Ils serviraient de référence pour
  l'état, comme `pso-ram.bin` l'est pour le code.
- **Consigne aux sous-agents** : tout fait tiré des valeurs des dumps dans les domaines
  ci-dessus exige un indice de code indépendant ; une absence dans les dumps n'est jamais une
  preuve.
