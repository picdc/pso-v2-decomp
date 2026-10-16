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
