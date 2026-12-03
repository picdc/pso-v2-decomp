# Phase 93, lot 3 : `TObjAction::receive_player_attack` (8C048F80)

Mode « ciblé » : une seule fonction jamais écrite dans `tests/mwshc/`.
Unité : `TObjAction_8C043774` (8C043774-8C04AF10), fichier
`tests/mwshc/units/TObjAction_8C043774.cpp`, compilateur `r3ide`, `-O4`.

## 1. Bilan

| Élément | Résultat |
|---|---|
| Fonction | `receive_player_attack__10TObjActionFP10TObjActionP9HitSphere`, slot +0x70 |
| Taille réelle | 6 168 octets (8C048F80-8C04A798) ; `functions.csv` donne 4 566 |
| Taille compilée | 6 168 octets |
| Écart | 28 octets différents, tous dans le cas 9 |
| Statut | `// near` (pas d'`@addr`) |
| Fragment 8C04A718 | tombe avec la fonction : c'est la fin commune du `switch` |
| Autres fonctions de l'unité | 77/77 toujours prouvées |

Le fragment `TObjAction_receive_player_attack_tail` (8C04A718, 102 octets) n'est pas une
fonction. C'est `default: dmg = 0.0f;` suivi de la fin commune (`on_damaged`,
`damage_to_level_ratio`, `battle_record_attack_damage`, épilogue). Les `break` lointains y
sautent par `jmp` à travers un pool. La taille de `functions.csv` (4 566) s'arrête au milieu
de la fonction (8C04A156). Point à reporter dans `symbols/` par l'agent principal.

## 2. Structure de la fonction

- Paramètres : `this` en r13, attaquant `a` en r14, sphère touchée `b` en r9.
  `b` est une `HitSphere` : drapeaux en +0x18, position en +0x1C.
- Retour : `float`, dégâts infligés (fr14, rendu en fr0).
- Locales : `immune` r12, `amount` r11 (`a->s_304`), `type` r10 (`a->s_302`), `mult` fr15,
  `dmg` fr14. Pile : `Vec3f p` en +44, vecteurs du cas 10 en +32 et +20, temporaire de
  l'aide inline en +8, `Attack atk` en +0.
- Entrée : position de l'impact par une aide inline qui rend un `Vec3f` (P8.1900).
  Attaquant absent, identifiant 0xFFFF ou drapeau 0x4000000 : `show_damage_number(&p, 0)`,
  retour 0.
- `immune` : même calcul que `take_physical_damage` (PNJ, `pk_mode` en +0x7B0).
- Bonus de 30 sur `amount` en difficulté 3 (v2, `killer_id < 0x1000`, bit 4 de
  `attribute_flags`, types autres que 9, 10, 11).
- `mult` : `switch` sur l'octet +0x136 de l'objet rendu par 8C03B8A0 (appelé sur
  `a + 0xBCC`) : 2-4 → 0,5 ; 5, 8, 9 → 0,33 ; sinon 1. `mult` n'est pas initialisé si
  `killer_id >= 0x1000` (comme l'image).
- `switch (type)` de 1 à 13, table de sauts, `default` en dernier :
  - 1 et 2 : vol de PV / PT (`hp * amount`, `amount * a->max_tp`), plafond
    `(difficulty + 1) * 30` ou `* 25`. Trois branches : combat (`battle_mode`), v2, sinon.
  - 3 : vol d'expérience (`remove_exp`, `a->add_exp`). Refusé dans les zones 11 à 14
    (`switch` à cas groupés, P8.1901) et sur un joueur.
  - 4 : retrait de 200 de meseta à l'attaquant (`float cost`, P8.1902).
  - 5 et 6 : retrait de PT / PV à l'attaquant (`* 0,2` et `* 0,25`).
  - 7 et 8 : jets `entity_rand_float` : `inflict_freeze(0)` et `inflict_paralysis()`.
  - 9 et 10 : dégâts calculés sur le niveau (`a->get_level()`), résistances `s_1CA` et
    `s_1CC`. `Attack atk` reçoit 1 ou 3 et la puissance, puis est relu.
    Le cas 10 crée un `TTecZondeEff` (`new`, 0x298 octets) et peut `inflict_shock()`.
  - 11 : mort instantanée (`entity_set_hp_clamped(this, 0)`), refusée en zone de boss.
  - 12 : `receive_attack(a, b, atk)` avec `atk = {18, 0}` passé par valeur.
  - 13 : dégâts proportionnels aux PV, zones 11 à 14 refusées.
- Déclarations changées dans le fichier : `receive_attack(void *, void *, Attack)` (l'image
  pousse 8 octets d'`Attack` sur la pile) ; `receive_player_attack(TObjAction *, HitSphere *)` ;
  `TObjPlayer::inventory` en +0xBCC (nom neutre : seulement passé à 8C03B8A0).
- Noms des appelés : ceux de `functions.csv`. Aucun nom ni type tiré des dumps.

## 3. Écart restant (28 octets)

Cas 9, entre 8C049FF8 et 8C04A01E. L'image convertit `amount` dans r1 (`exts.w r11,r1`,
`fldi1 fr1` avant la première `mova`) et place `mov #100,r1` après le stockage de
`atk.power`. mwshc prend r0 et place `mov #100,r1` plus tôt. Le cas 10, de même source,
correspond à l'image.

## 4. Formes essayées

| Forme | Écart |
|---|---|
| Première écriture complète | 6 016 octets compilés, 5 828 différents |
| `Vec3f p = s ? s->pos : center;` | cadre de 44 au lieu de 56 |
| aide inline qui rend `Vec3f` (retenue) | prologue identique |
| `a->entity_id >= 0x1000` → `!(0x1000 > a->entity_id)` | `cmp/hi` retrouvé |
| `area == 11 \|\| … \|\| area == 14` → `switch` à cas groupés | chaîne de `cmp/eq` retrouvée |
| `(long)200.0f` → `float cost = 200.0f;` | cas 4 identique |
| cas 5 : effets de critique oubliés, ajoutés | 6 168 octets, 28 différents |
| cas 9 : `5.0f * (…)`, opérandes de `+` permutés, `20.0f * …`, `1.0f + amount` | 28 |
| cas 9 : `long` ou `float` local pour le niveau, bloc local, `dmg = atk.power;` séparé | 28 |
| cas 9 : `(100 - s_1CA) / 500.0f` ; produit inversé | 33 ; 34 |
| cas 9 : `float fa = amount;` | 1 671 |
| `mult` et `dmg` permutés | 143 |
| `amount` lu avant `type` | 32 |
| `immune` en `char` ; sans copie `s = b` ; `(float)get_level()` | 28 |

## 5. permute.py

- `tools/permute.py --jobs 2 --max-minutes 3` : MATCH après 36 essais, avec
  `#pragma opt_lifetimes off` autour de la fonction. Ne compte pas (P8.326).
- Même pragma **en tête de fichier** : 78/78 fonctions de l'unité correspondent. Il ne casse
  donc rien ici, contrairement aux cas de P8.326 (P8.1903).
- Copie de permute.py sans mutations de pragma (dans le brouillon, `tools/` intact) :
  2 084 essais en 3 minutes, meilleur écart 28.

## 6. Points à vérifier par l'agent principal

1. Décider si `opt_lifetimes off` en tête de `TObjAction_8C043774.cpp` est acceptable
   (78/78). Si oui, 8C048F80 devient une preuve. Sinon, la forme ordinaire reste à trouver.
2. Taille de 8C048F80 dans `symbols/functions.csv` : 6 168 octets ; 8C04A718 est un bloc
   interne (le `default` et la fin du `switch`), pas une fonction.
3. `symbols/proofs.csv` non modifié (consigne).
4. Signature : `float receive_player_attack(TObjAction *a, HitSphere *b)` ; slot +0x6C :
   `float receive_attack(void *a, void *b, Attack atk)`.
5. 8C2FD604 : initialiseur `{0, -1, 0}` du vecteur de direction du cas 10, juste avant
   `@stringBase0` (seul relogement non vérifié).

## 7. Patterns versés dans docs/45

P8.1900 (temporaire `Vec3f` d'une aide inline), P8.1901 (`switch` à cas groupés contre `||`),
P8.1902 (constante flottante non repliée par une locale `float`), P8.1903 (`opt_lifetimes off`
en tête de fichier, observé, non retenu).

## 8. Auto-contrôle (graine 2026)

20 lignes du corps tirées au hasard (`random.seed(2026)` sur les lignes non vides du corps,
hors accolades et `break`) : 1844, 1887, 1903, 1911, 1972, 1980, 2029, 2097, 2112, 2143,
2151, 2157, 2180, 2186, 2195, 2204, 2212, 2221, 2225, 2243. Chacune relue contre le
désassemblage : 20/20 rendent le code de l'image. 19 sont hors de la zone en écart. La 2180
est dans le cas 9, mais hors des 28 octets.
En plus, 20 mots de 16 bits du code compilé tirés avec la même graine : 20/20 identiques à
l'image (ou masqués par un relogement).

Usage approximatif : ~60 appels d'outils, une heure environ.
