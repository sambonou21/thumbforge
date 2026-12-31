# ThumbForge

Générateur de miniatures YouTube 1280×720, 100 % local. Application Windows 10/11 (x64) — PySide6 + QPainter.
Aucun compte, aucun service en ligne, aucune dépendance externe au runtime : tout est inclus.

## Fonctionnalités

- Canvas 1280×720 (16:9) avec rendu texte vectoriel, sélection au clic, déplacement à la souris, zoom d'aperçu adapté à la fenêtre.
- 12 templates intégrés : Gaming, Vlog, Finance, Musculation, Tutoriel, Réaction, Horreur, Podcast, Cuisine, Tech, Actu, Mystère.
- Calques : texte, image (JPG/PNG/WebP/BMP), forme (arrondie, rectangle, ellipse), visage.
- Texte stylé : polices système (Segoe UI Black, Impact, Arial Black, Bahnschrift…), contour, ombre portée, rotation, opacité, taille jusqu'à 280 px, ajustement automatique à la largeur.
- Images : import, remplacement, proportions verrouillées, rotation, opacité, détourage du fond uni en un clic.
- Banque de visages locale (`%APPDATA%\ThumbForge\faces`), détourage automatique du fond uni à l'import, réutilisable sur toutes les miniatures.
- Comparaison A/B : capture deux variantes, prévisualisation côte à côte, chargement dans l'éditeur, export PNG séparé ou des deux variantes.
- Export PNG / JPEG 1280×720 (qualité JPEG réglable 60–100), copie dans le presse-papiers, historique local des exports (100 entrées).
- Projets `.tfj` (JSON) : sauvegarde / ouverture, variantes A/B incluses dans le projet.
- Structure de calques : visibilité, duplication, suppression, ordre (↑ / ↓).
- Interface française, thème atelier sombre à accents rouges, fond d'application illustré (`assets\bg.png`), icône et favicons rouges générés par `make_assets.py`.
- Fenêtre calibrée sur l'écran disponible : s'ouvre à une taille qui tient entièrement dans la zone utile (1326×665 sur 1366×768), sans débordement ni besoin de maximiser.
- Mode gratuit : les 12 templates de base sont inclus. (Offre Pro à vie ~11,99 € : templates premium et packs — palier prévu.)

## Développement

```powershell
# venv
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# icônes, favicons et fond
.\.venv\Scripts\python make_assets.py

# test hors écran
.\.venv\Scripts\python smoke_test.py

# lancement
.\.venv\Scripts\python main.py
```

## Build

```powershell
.\build.ps1              # PyInstaller + installateur Inno -> installer\ThumbForge-Setup-1.0.0.exe
.\build.ps1 -SkipInstaller
```

## Auto-test du build gelé

```powershell
ThumbForge.exe --self-test %TEMP%\thumbforge-selftest.txt
```

Vérifie la version, les 12 templates (rendu 1280×720), la présence des assets (icône, favicon, fond),
l'export PNG, le calcul de taille de fenêtre et l'ouverture de la fenêtre.

## Publication

- Release GitHub : tag `v*` déclenche `.github/workflows/release.yml` (Velopack).
- `release.ps1 -NoUpload` construit le pack local dans `Releases\`.
- Identifiant Velopack : `SWBS.ThumbForge`, canal `win`.
