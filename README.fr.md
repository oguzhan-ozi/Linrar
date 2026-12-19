# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Une alternative moderne à WinRAR pour Linux. **Linrar** est un gestionnaire d'archives natif en Python/GTK4 + libadwaita : créez, ouvrez, testez, réparez et extrayez des archives RAR, ZIP, 7Z, TAR et bien d'autres formats depuis une seule fenêtre épurée.

> Projet indépendant, ni affilié à RARLAB ou win.rar GmbH, ni approuvé par eux. RAR et WinRAR sont des marques de leurs propriétaires respectifs. Linrar ne contient aucun code de WinRAR : la création d'archives RAR utilise l'outil officiel en ligne de commande `rar` de RARLAB, que Linrar télécharge depuis rarlab.com à votre demande (il n'est pas inclus).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Fenêtre principale de Linrar : le contenu d'une archive RAR">
  <img src="docs/screenshot-add.png" width="300" alt="Boîte de dialogue « Ajouter à l'archive » de Linrar : nom et paramètres de l'archive">
</p>

## Fonctionnalités

- Ouverture et extraction des formats RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, des volumes fractionnés (`.001`, `.partN.rar`) et plus encore
- Création d'archives RAR, 7Z, ZIP, TAR.GZ, TAR.XZ et TAR.ZST
- Navigation dans les archives comme dans des dossiers, ajout de fichiers par glisser-déposer, recherche par nom dans tous les dossiers d'une archive
- Boîte de dialogue « Nom et paramètres de l'archive » avec les onglets Général, Avancé, Fichiers, Date et Commentaire : méthode de compression, taille du dictionnaire, mode de mise à jour, découpage en volumes, archive solide, archive auto-extractible (SFX), enregistrement de récupération, verrouillage, test après archivage, suppression des fichiers après archivage, filtres par fichier et par date, commentaire d'archive
- Mots de passe, avec chiffrement facultatif des noms de fichiers ; les archives chiffrées demandent automatiquement le mot de passe
- Test, réparation, verrouillage, ajout d'un enregistrement de récupération, modification du commentaire, renommage et suppression de fichiers dans les archives
- Prise en charge de RAR en un clic : pas de terminal, rien d'autre à installer
- Associations de fichiers, raccourcis sur le bureau et dans le menu des applications, menus contextuels de Nautilus et Dolphin
- 9 langues d'interface (suit la langue du système, modifiable dans l'application)
- Paquets : `.deb`, `.rpm` et AppImage

## Prérequis

- Python 3.12 ou plus récent, PyGObject, GTK 4 et libadwaita 1.5 ou plus récent
- 7-Zip (`7z`) et bsdtar (libarchive)
- Facultatif : l'outil `rar` de RARLAB, uniquement pour créer des archives RAR (Linrar le télécharge pour vous)

## Installation

Téléchargez le paquet de votre distribution depuis la page [Releases](https://github.com/oguzhan-ozi/Linrar/releases).

**Debian / Ubuntu / Mint**

```bash
sudo apt install ./linrar_1.0.0_all.deb
```

**Fedora / openSUSE / RHEL**

```bash
sudo dnf install ./linrar-1.0.0-1.noarch.rpm
```

**AppImage**

```bash
chmod +x Linrar-x86_64.AppImage
./Linrar-x86_64.AppImage   # utilise python3, PyGObject, GTK 4, libadwaita, 7z et bsdtar du système
```

**Arch Linux** (dépendances pour l'AppImage ou les sources)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Lancer depuis les sources**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Utilisation

1. Ouvrez **Linrar** depuis le menu des applications (ou lancez `linrar`). Parcourez vos dossiers ; double-cliquez sur une archive pour l'ouvrir comme un dossier.
2. Sélectionnez des fichiers et cliquez sur **Ajouter** (Alt+A). Choisissez le format, la compression et les autres options dans les onglets, puis cliquez sur **Créer**.
3. Sélectionnez une archive, ou des fichiers qu'elle contient, et cliquez sur **Extraire** (Alt+E). **Tester** (Alt+T) vérifie qu'une archive ne contient pas d'erreurs.
4. Changez la langue de l'interface dans ☰ → **Paramètres** → **Langue**.

`linrar --help` affiche les options de la ligne de commande : `--extract-here`, `--extract-to-folder`, `--add` (utilisées par les menus contextuels) et `--install` (ajoute Linrar au menu des applications lorsqu'il est lancé depuis les sources ou l'AppImage).

## Prise en charge de RAR

L'ouverture, le test et l'extraction des archives RAR fonctionnent toujours. La création d'archives RAR nécessite l'outil officiel `rar` de RARLAB, dont la licence interdit de l'inclure dans d'autres paquets. Linrar le télécharge donc depuis rarlab.com en un clic (**Paramètres → Général → Prise en charge de RAR**, ou **Activer** dans la boîte de dialogue « Ajouter à l'archive ») dans `~/.local/share/linrar/bin` : ni mot de passe root, ni terminal. Si `rar` est déjà installé sur le système, Linrar l'utilise. `rar` est un partagiciel (shareware) : une licence peut être achetée sur [rarlab.com](https://www.rarlab.com).

## Intégration au gestionnaire de fichiers

**Paramètres → Intégration** est l'équivalent de la boîte de dialogue de configuration (Setup) de WinRAR :

- **Associer à Linrar** : RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Interface** : raccourci sur le bureau et entrée dans le menu des applications
- **Intégration au shell** : *Extraire ici*, *Extraire vers un dossier* et *Ajouter à l'archive* dans le menu contextuel de Nautilus et de Dolphin, éventuellement regroupés dans un sous-menu « Linrar »

## Limitations

- Seules les archives RAR, 7Z et ZIP peuvent être modifiées (ajout, suppression, renommage) ; les autres formats sont en lecture seule.
- Les enregistrements de récupération, le verrouillage, la réparation et les commentaires d'archive sont des fonctions RAR ; les archives auto-extractibles peuvent être créées en RAR et en 7Z.
- L'analyse antivirus, le banc d'essai, les thèmes et les favoris de WinRAR ne sont pas implémentés.
- L'AppImage utilise Python, GTK 4, libadwaita, 7-Zip et bsdtar du système (elle ne les embarque pas).

## Licence

MIT, voir le fichier `LICENSE`.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
