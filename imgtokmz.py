#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour extraire les coordonnées GPS des photos d'un dossier
et créer un fichier KMZ avec tous les emplacements.
"""

import sys
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import simplekml


def get_decimal_from_dms(dms, ref):
    """
    Convertit les coordonnées DMS (Degrees, Minutes, Seconds) en décimales.
    
    Args:
        dms: Tuple (degrees, minutes, seconds)
        ref: Référence directionnelle ('N', 'S', 'E', 'W')
    
    Returns:
        float: Coordonnée décimale
    """
    degrees = dms[0]
    minutes = dms[1] / 60.0
    seconds = dms[2] / 3600.0
    
    decimal = degrees + minutes + seconds
    
    if ref in ['S', 'W']:
        decimal = -decimal
    
    return decimal


def get_exif_gps_coordinates(image_path):
    """
    Extrait les coordonnées GPS d'une image.
    
    Args:
        image_path: Chemin vers l'image
    
    Returns:
        tuple: (latitude, longitude) ou None si non trouvé
    """
    try:
        image = Image.open(image_path)
        exifdata = image.getexif()
        
        if not exifdata:
            return None
        
        # Le tag GPS est 34853 (0x8825)
        gps_tag_id = 34853
        
        # Méthode 1: Essayer get_ifd() si disponible (Pillow >= 8.0)
        try:
            if hasattr(exifdata, 'get_ifd'):
                gps_ifd = exifdata.get_ifd(gps_tag_id)
                if gps_ifd:
                    gps_info = {}
                    for key, val in gps_ifd.items():
                        gps_info[GPSTAGS.get(key, key)] = val
                    
                    if 'GPSLatitude' in gps_info and 'GPSLongitude' in gps_info:
                        lat = get_decimal_from_dms(
                            gps_info['GPSLatitude'],
                            gps_info.get('GPSLatitudeRef', 'N')
                        )
                        lon = get_decimal_from_dms(
                            gps_info['GPSLongitude'],
                            gps_info.get('GPSLongitudeRef', 'E')
                        )
                        return (lat, lon)
        except (AttributeError, KeyError, TypeError):
            pass
        
        # Méthode 2: Parcourir les tags EXIF
        gps_info = {}
        for tag_id, value in exifdata.items():
            tag = TAGS.get(tag_id, tag_id)
            if tag == 'GPSInfo':
                # Vérifier que value est un dictionnaire
                if isinstance(value, dict):
                    for gps_tag_id, gps_value in value.items():
                        gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_info[gps_tag] = gps_value
                elif tag_id == gps_tag_id:
                    # Si c'est directement le tag GPS mais pas un dict, essayer autre chose
                    continue
        
        # Extraire latitude et longitude
        if 'GPSLatitude' in gps_info and 'GPSLongitude' in gps_info:
            lat = get_decimal_from_dms(
                gps_info['GPSLatitude'],
                gps_info.get('GPSLatitudeRef', 'N')
            )
            lon = get_decimal_from_dms(
                gps_info['GPSLongitude'],
                gps_info.get('GPSLongitudeRef', 'E')
            )
            return (lat, lon)
        
        return None
    
    except Exception as e:
        # Ne pas afficher l'erreur pour chaque fichier, seulement en mode debug
        return None


def scan_folder_for_images(folder_path):
    """
    Scanne un dossier pour trouver toutes les images.
    
    Args:
        folder_path: Chemin vers le dossier
    
    Returns:
        list: Liste des chemins d'images
    """
    image_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.heic', '.heif'}
    image_files = []
    
    folder = Path(folder_path)
    if not folder.exists():
        print(f"Erreur: Le dossier '{folder_path}' n'existe pas.")
        return []
    
    for file_path in folder.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in image_extensions:
            image_files.append(file_path)
    
    return image_files


def generate_point_name(image_path, base_folder_path):
    """
    Génère le nom du point basé sur la structure du dossier.
    Format: station1-1-PA143864
    
    Args:
        image_path: Chemin complet vers l'image
        base_folder_path: Chemin du dossier de base (parent)
    
    Returns:
        str: Nom du point au format station-sousdossier-fichier
    """
    base_path = Path(base_folder_path).resolve()
    image_path_resolved = Path(image_path).resolve()
    
    # Obtenir le chemin relatif depuis le dossier de base
    try:
        relative_path = image_path_resolved.relative_to(base_path)
    except ValueError:
        # Si le fichier n'est pas dans le dossier de base, utiliser juste le nom
        return image_path_resolved.stem
    
    # Obtenir les parties du chemin
    parts = relative_path.parts
    
    # Structure attendue: Station X / numéro / fichier.jpg
    if len(parts) >= 3:
        station_name = parts[0]  # "Station 1"
        subfolder = parts[1]      # "1"
        filename = image_path_resolved.stem  # "PA143864" (sans extension)
        
        # Normaliser le nom de la station (enlever espaces, mettre en minuscules)
        # Extraire le numéro de la station si présent
        station_normalized = station_name.lower().replace(' ', '')
        
        # Créer le nom au format: station1-1-PA143864
        point_name = f"{station_normalized}-{subfolder}-{filename}"
        return point_name
    elif len(parts) == 2:
        # Cas où il n'y a qu'un niveau (Station X / fichier.jpg)
        station_name = parts[0]
        filename = image_path_resolved.stem
        station_normalized = station_name.lower().replace(' ', '')
        return f"{station_normalized}-{filename}"
    else:
        # Cas où le fichier est directement dans le dossier de base
        return image_path_resolved.stem


def create_kmz_from_images(folder_path, output_kmz='photos.kmz'):
    """
    Crée un fichier KMZ à partir des images d'un dossier avec une arborescence organisée.
    
    Args:
        folder_path: Chemin vers le dossier contenant les images
        output_kmz: Nom du fichier KMZ de sortie
    """
    print(f"Scan du dossier: {folder_path}")
    image_files = scan_folder_for_images(folder_path)
    
    if not image_files:
        print("Aucune image trouvée dans le dossier.")
        return
    
    print(f"{len(image_files)} image(s) trouvée(s).")
    
    # Créer le fichier KML
    kml = simplekml.Kml()
    
    # Dictionnaire pour organiser les dossiers : {station: {sous_dossier: folder}}
    stations_folders = {}
    
    photos_with_gps = 0
    photos_without_gps = 0
    
    base_path = Path(folder_path).resolve()
    
    for image_path in image_files:
        point_name = generate_point_name(image_path, folder_path)
        print(f"Traitement de: {image_path.name} -> {point_name}")
        coords = get_exif_gps_coordinates(image_path)
        
        if coords:
            lat, lon = coords
            
            # Obtenir le chemin relatif pour déterminer la structure
            try:
                relative_path = Path(image_path).resolve().relative_to(base_path)
                parts = relative_path.parts
                
                # Déterminer le dossier parent selon la structure
                parent_folder = None
                
                if len(parts) >= 3:
                    # Structure: Station X / numéro / fichier.jpg
                    station_name = parts[0]  # "Station 1"
                    subfolder_name = parts[1]  # "1"
                    
                    # Créer ou récupérer le dossier de la station
                    if station_name not in stations_folders:
                        station_folder = kml.newfolder(name=station_name)
                        stations_folders[station_name] = {'_folder': station_folder, '_subfolders': {}}
                    else:
                        station_folder = stations_folders[station_name]['_folder']
                    
                    # Créer ou récupérer le sous-dossier
                    if subfolder_name not in stations_folders[station_name]['_subfolders']:
                        subfolder = station_folder.newfolder(name=subfolder_name)
                        stations_folders[station_name]['_subfolders'][subfolder_name] = subfolder
                    else:
                        subfolder = stations_folders[station_name]['_subfolders'][subfolder_name]
                    
                    parent_folder = subfolder
                    
                elif len(parts) == 2:
                    # Structure: Station X / fichier.jpg
                    station_name = parts[0]
                    if station_name not in stations_folders:
                        station_folder = kml.newfolder(name=station_name)
                        stations_folders[station_name] = {'_folder': station_folder, '_subfolders': {}}
                    else:
                        station_folder = stations_folders[station_name]['_folder']
                    
                    parent_folder = station_folder
                
            except ValueError:
                # Si le chemin relatif ne peut pas être calculé, utiliser la racine
                pass
            
            # Créer le point dans le dossier approprié
            if parent_folder:
                point = parent_folder.newpoint(name=point_name)
            else:
                point = kml.newpoint(name=point_name)
            
            point.coords = [(lon, lat)]
            point.description = f"Photo: {image_path.name}\nChemin: {image_path}"
            photos_with_gps += 1
            print(f"  ✓ Coordonnées trouvées: {lat:.6f}, {lon:.6f}")
        else:
            photos_without_gps += 1
            print(f"  ✗ Aucune coordonnée GPS trouvée")
    
    # Sauvegarder le fichier KMZ
    kml.savekmz(output_kmz)
    
    print(f"\nRésumé:")
    print(f"  - Photos avec GPS: {photos_with_gps}")
    print(f"  - Photos sans GPS: {photos_without_gps}")
    print(f"  - Fichier KMZ créé: {output_kmz}")


def main():
    """Fonction principale."""
    if len(sys.argv) < 2:
        print("Usage: python imgtokmz.py <dossier> [fichier_sortie.kmz]")
        print("\nExemple:")
        print("  python imgtokmz.py ./photos")
        print("  python imgtokmz.py ./photos mon_fichier.kmz")
        sys.exit(1)
    
    folder_path = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'photos.kmz'
    
    create_kmz_from_images(folder_path, output_file)


if __name__ == '__main__':
    main()

