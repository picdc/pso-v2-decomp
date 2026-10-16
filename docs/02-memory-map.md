# 02 — Carte mémoire de l'image

_Mis à jour le 2026-10-16. Limites approximatives, à affiner._

Méthode : densité d'instructions `rts` (`0x000B`) et `sts.l pr,@-r15`
(`0x4F22`) par bloc de 64 Kio, plus le pourcentage de zéros, puis
recoupement avec l'analyse Ghidra et les signatures SDK.

| Plage | Contenu | Comment on le sait |
|---|---|---|
| `8C000000–8C010000` | Zone système, IP.BIN, vecteurs. Quelques fonctions Shinobi (`_syCacheSetForm_P2_` en `8C008490`) | signatures SDK |
| `8C010000–8C26C140` | **Code du jeu** (C++ Sonic Team), environ 12 800 fonctions. Démarre par le stub `09 00 …` en `8C010000`. Dernier `rts` en `8C26C13E` | densité d'instructions |
| `8C26C140–8C28E000` | **Vtables** : 1 150 vtables, presque toutes ici (début du `.rodata` du jeu) | `tools/find_vtables.py` |
| `8C28E000–8C34D000` | `.rodata`/`.data` du jeu : chaînes (noms de classes `8C2F…–8C34…`), tables (paramètres NPC `8C31789A`), padding (`8C296BA0`, ~10 Kio de zéros, utilisé par les patchs) | chaînes, notes précédentes |
| `8C34D000–~8C41F000` | **Bibliothèques SDK Katana** : Ninja, Shinobi, Sofdec, modem, PPP, TCP/IP… Environ 3 500 fonctions, dont ~1 170 reconnues par signature. `malloc9`/`free9` (`8C379C6A`/`8C379D38`) sont ici | signatures dc-re-ghidra, chaînes `custom\main0.c`, `kernel\ppp.c` |
| `~8C41F000–8C490000` | Données SDK et `.bss` (majoritairement des zéros) | densité de zéros |
| `8C490000–8C4B0000` | Données non nulles (buffers ou tables chargées) | à identifier |
| `8C4B0000–8C5DDC20` | `.bss` du jeu : `player_array` `8C42D92C`, `difficulty` `8C480EC0`, globals heap `8C578230` | notes précédentes |
| `8C5DDC20–8D000000` | Heap `malloc9` (hors baserom) | globals `8C578230..38` |

## Compilateur : question ouverte

Les signatures de dc-re-ghidra correspondent aux versions **GNU** des
bibliothèques du SDK R11. Les bibliothèques liées sont donc au moins en
partie des builds GCC. Le compilateur du code du jeu lui-même (GCC Cygnus du
SDK, ou Hitachi SHC) **n'est pas encore déterminé**. C'est une question
centrale si l'on vise un jour une décompilation *matching*. Pistes :
signatures de prologue/épilogue, conventions d'appel des méthodes C++
(`this` dans `r4`), mangling des noms de méthodes dans les rares symboles
résiduels, présence des helpers de division (`__sdivsi3` GCC contre les
`_div1` de SHC).

## Blocs et permissions dans Ghidra (phase 2, fondation)

Avant la phase 2, l'image était chargée comme **un seul bloc inscriptible**. Le
décompilateur ne pouvait donc pas considérer les literal pools comme constants
(`DAT_8c01ec1c` au lieu de `0x3b0`, `(*(code *)PTR_FUN_8c01ec14)(…)` au lieu d'un appel
direct). En plus, l'état FPU était inconnu, ce qui produisait des
`if (in_FPSCR_SZ == '\0')` autour de chaque accès flottant.

Correctifs, appliqués **avant** l'auto-analyse :

- `tools/memory_map.py` génère `symbols/memory-map.csv` à partir des plages ci-dessus :
  `game_text` et `sdk_text` en `r-x`, `game_vtables` en `r--`, le reste en `rw-`.
  Garde-fou : tout mot qui diffère entre les 23 dumps dans une plage en lecture seule est
  découpé en petit îlot `rw-` (31 îlots, presque tous dans le SDK : données embarquées vers
  `8C379B74` près de `malloc9`, et nombreuses vers `8C40B000–8C411000`). Les sites de patchs
  newserv connus sont exclus de ce test : ce sont du code, ils ne diffèrent qu'à cause du
  patching. `python3 tools/memory_map.py --check` doit afficher 0.
- `tools/ghidra/SetupMemory.java` (pré-script) découpe le bloc, applique les permissions et
  fixe `FPSCR_SZ = FPSCR_PR = 0` sur les blocs exécutables, ce qui correspond à la valeur
  par défaut `FPSCR = 0x40001` du pspec SH-4.

Effet mesuré sur l'export complet :

| | Avant | Après |
|---|---|---|
| références `in_FPSCR_SZ` | omniprésentes | **0** |
| appels indirects `(*(code *)PTR_…)` | omniprésents | **60** |
| fonctions détectées | 16 298 | 16 196 |

Exemple sur `TObjPlayer_ctor` (`8C01E920`) : `FUN_8c043774(param_1); param_1[6] = &vtable_TObjPlayer;
param_1[0xec] = 0; FUN_8c18e5ac(param_1 + 0xf7,&LAB_8c01ef40,4,10);`

Il reste des artefacts `cVar7 = '\0'; if (cVar7 == '\0')`. Ils viennent des `fschg`
(passage temporaire en transferts 64 bits), que le p-code modélise bien, mais que le
décompilateur ne simplifie pas toujours.

Les 102 fonctions de moins viennent **probablement** (hypothèse non vérifiée) de démarrages que l'analyse ne crée plus
quand les literal pools sont typés comme données constantes. Elles n'ont pas été examinées
une par une : c'est un point à vérifier.

**Risque résiduel** : une variable qui serait dans une plage `r-x`/`r--` et qui aurait
la même valeur dans les 23 dumps resterait figée par le décompilateur. Les plages de code ont
été délimitées par densité d'instructions, et l'aire du SDK au-delà de `8C400000` contient
des données. En cas de doute sur un résultat de décompilation dans cette zone, il faut le
confronter au désassemblage brut (`sh-elf-objdump`).
