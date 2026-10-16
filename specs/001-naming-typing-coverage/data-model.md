# Data model — Phase 2

| Entité | Champs | Relations | Règles de validation |
|---|---|---|---|
| **Region** | start, end, name, perms | — | Plages disjointes. Une plage `r-x`/`r--` ne contient aucun mot qui varie entre les dumps |
| **Vtable** | adresse, n_slots, installers | 1 Class ; 0..1 parent Vtable | `n_slots(parent) ≤ n_slots(enfant)` ; pas de cycle |
| **Class** | nom, vtable, ctor(s), dtor, status | hérite d'une Class | Le nom existe comme chaîne `"T…"` dans l'image. Une vtable a au plus un nom `certain` |
| **Method** | adresse, classe propriétaire, slot, nom, provenance, confiance | appartient à une Class ; héritée par les classes filles qui ne la redéfinissent pas | Propriétaire = classe la plus haute qui contient la méthode au même slot |
| **Type** | nom, taille, champs | référencé par des Signatures | Taille égale à celle documentée par la source (newserv, pso-gc) |
| **Signature** | adresse, prototype | utilise des Types | Le nombre de paramètres est cohérent avec les registres `r4..r7` utilisés |
| **CoverageSnapshot** | date, étape, nb fonctions, nommées (nombre, octets), sémantiques, structurelles, vtables nommées, fonctions typées | — | Produit par script, jamais saisi à la main |

## États d'une vtable (chantier 1)

```
unnamed ──(nom trouvé)──▶ named
   │
   ├──(aucun parent : base de hiérarchie)──▶ root
   └──(ni ctor ni dtor exploitables)──▶ orphan
```

## Niveaux de confiance

- `certain` : deux sources indépendantes concordent (par exemple, chaîne des constructeurs et
  dumps), ou une observation directe sur un dump.
- `probable` : une source structurelle forte (même slot et même graphe d'appels que dans pso-gc).
- `speculative` : une ressemblance seulement. Ce niveau n'est jamais appliqué comme nom de
  fonction, seulement en commentaire.
