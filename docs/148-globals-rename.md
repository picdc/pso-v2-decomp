# Phase 45 : renommage par rôle des globales de position

## Méthode
- 280 lignes `<lecteur>_data_<adresse>` (note « role precis non etabli », docs/146).
- Pour chaque ligne : grep du nom dans `build/decomp/*.c`, trois premiers usages avec une ligne de contexte ; contrôle ciblé du site d'appel quand le rôle dépend de la fonction qui reçoit la valeur.
- Nom de rôle donné seulement si l'usage le montre ; la note remplace « nom d apres le premier lecteur; role precis non etabli » par « nom de role: <indice> ».
- Scripts : `build/p45-us1/` (dump.py, ctx.py, map.txt, apply.py). Types, bornes, adresses, provenance et confiance inchangés.

## Chiffres
- 152 renommées, 128 laissées telles quelles (note inchangée). Types ou bornes corrigés : 0.
- Familles : tables de paramètres d'ennemis (`*_enemy_params`, `*_breakup_params`, `*_motion_table`) ; rectangles de fenêtres (`*_message_window_rect`, `*_window_rect_table`, `*_yes_no_rect`) ; tables indexées (couleurs, uv, ids de particules, indices de modèles) ; états écrits (drapeaux, tampons PPP, `mib_config`, `ini_buffer_pool`).

## Impasses (laissées)
- Vecteurs ou f32 isolés recopiés dans une variable locale sans que la fonction qui les reçoit soit visible (positions, vitesses, caméras) : environ 60 lignes.
- Constantes uniques (0.0, 0.5, 1.5...) lues par `*_search_target`, `*_render` : le rôle exact n'est pas établi.
- Tables de bibliothèques (SJ*, mpvdec, kmi*, modem) et drapeaux remis à zéro sans lecteur : rôle non démontré.

## Auto-contrôle (graine 2026, 20 tirées parmi les 152)
- 19/20 conformes au code relu. Une partielle corrigée : 8C3170CC (`TShopEquipmentSellWindow`) mélange deux rectangles (saisie de quantité et menu de confirmation) ; renommée `_window_rect_table`, ainsi que ses jumelles 8C317044 et 8C325844.
- Points moins forts (non tirés) : `*_params` des ennemis et des fenêtres se fondent sur les affectations (`motion_table`, `name`, création de fenêtre), pas sur une lecture complète des champs.

## Contrôles
`check_globals`, `data_tables --check`, `check_proofs_symbols` : verts.
