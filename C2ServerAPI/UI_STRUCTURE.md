# Interface UI

- `main.py` : demarrage de l'application.
- `interface.py` : facade de compatibilite avec les anciens imports.
- `ui/main_window.py` : classe `AdminDashboard` et orchestration de la fenetre principale.
- `ui/forms.py` : formulaires et petites fenetres de saisie.
- `ui/dialogs.py` : dialogues communs, recherche de sanctions et workers UI.
- `ui/player_windows.py` : fenetres joueurs, arbitrage et tirage aleatoire.
- `ui/shared.py` : fonctions partagees, acces aux preferences et historique.
- `ui/theme.py` : palette, design tokens et application des themes.
- `ui/components/navigation_menu.py` : menu deroulant reutilisable.
- `ui/__init__.py` : exports publics des objets UI.

## Reutiliser les objets UI

```python
from ui import AdminDashboard, SanctionSearchDialog, PlayersWindow
from ui.components import NavigationMenu
```

## Navigation

Le menu deroulant propose Moderator Panel, Historique des sanctions, Connexion et Fermer l'application. Les parametres Discord et les options de connexion sont accessibles depuis Connexion.
