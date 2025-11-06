# Image to KMZ

Script Python pour extraire les coordonnées GPS des photos d'un dossier et créer un fichier KMZ.

## Installation

1. Installer les dépendances :
```bash
pip install -r requirements.txt
```

## Utilisation

```bash
python imgtokmz.py <dossier> [fichier_sortie.kmz]
```

### Exemples

```bash
# Scanner le dossier "photos" et créer "photos.kmz"
python imgtokmz.py ./photos

# Scanner le dossier "mes_photos" et créer "mon_fichier.kmz"
python imgtokmz.py ./mes_photos mon_fichier.kmz
```

## Fonctionnalités

- Scanne récursivement un dossier pour trouver toutes les images
- Extrait les coordonnées GPS depuis les métadonnées EXIF
- Crée un fichier KMZ avec des marqueurs pour chaque photo géolocalisée
- Formats d'images supportés : JPG, JPEG, PNG, TIFF, BMP, HEIC, HEIF
- Nommage automatique des points basé sur la structure du dossier
- Arborescence organisée dans le KMZ (stations et sous-dossiers)

## Structure du dossier et nommage

Le script génère automatiquement les noms des points dans le KMZ en fonction de la structure du dossier.

**Structure attendue :**
```
parent/
├── Station 1/
│   ├── 1/
│   │   ├── PA143864.JPG
│   │   └── PAXXXXX.JPG
│   ├── 2/
│   └── 3/
└── Station 2/
    ├── 1/
    └── 2/
```

**Format des noms générés :** `station1-1-PA143864`

- Le nom de la station est normalisé (minuscules, espaces supprimés)
- Le numéro du sous-dossier est inclus
- Le nom du fichier (sans extension) est ajouté

**Arborescence dans le KMZ :**

Le fichier KMZ généré reproduit la structure du dossier avec des dossiers organisés :
```
📁 Station 1
  📁 1
    📍 station1-1-PA143864
    📍 station1-1-PAXXXXX
  📁 2
    📍 station1-2-PA...
📁 Station 2
  📁 1
    📍 station2-1-PA...
```

## Notes

- Seules les photos contenant des métadonnées GPS seront ajoutées au fichier KMZ
- Le script affiche un résumé du nombre de photos avec et sans coordonnées GPS
- Les noms des points reflètent la structure hiérarchique du dossier
- L'arborescence du KMZ correspond à la structure des dossiers source

