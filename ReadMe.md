```markdown
# Renommeur de Torrents

Application pour renommer automatiquement les fichiers .torrent avec leur nom original.

## Fonctionnalités

- Renomme les fichiers torrent avec leur nom interne
- Supprime les doublons exacts
- Gère les conflits de noms automatiquement
- Interface graphique simple en français

## Prérequis

- Windows 10/11
- Python 3.9+ (inclus dans l'installation si vous utilisez l'exécutable)

## Installation

### Version portable (recommandée)
1. Téléchargez l'archive ZIP depuis [lien de téléchargement]
2. Extrayez le contenu où vous voulez
3. Exécutez `TorrentRenamer.exe`

### Installation depuis le code source
1. Installez Python 3.9+ depuis [python.org](https://www.python.org/downloads/)
2. Installez les dépendances :
   ```
   pip install PySide6 bencodepy
   ```
3. Exécutez le script :
   ```
   python torrent_renamer.py
   ```

## Utilisation

1. Sélectionnez un dossier contenant des fichiers .torrent
2. Choisissez les options :
   - ☑ Supprimer les doublons (recommandé)
   - ☐ Créer des sauvegardes
3. Cliquez sur "Traiter les fichiers"
4. Consultez les résultats dans la fenêtre et le fichier `torrent_renamer.log`

## Options avancées

Vous pouvez créer un raccourci avec ces paramètres :
- `/AUTO` : Traite automatiquement le dossier spécifié
  ```
  TorrentRenamer.exe /AUTO "C:\MonDossierTorrents"
  ```
- `/LOG` : Spécifie un fichier log différent
  ```
  TorrentRenamer.exe /LOG "C:\logs\renommage.log"
  ```

## Désinstallation

Supprimez simplement le dossier d'installation (version portable) ou :
```
pip uninstall PySide6 bencodepy
```

## Auteur

[Votre nom] - [Année]
```

### 2. Création de l'exécutable Windows

#### Méthode 1: Avec PyInstaller (recommandé)

1. Installez PyInstaller :
   ```bash
   pip install pyinstaller
   ```

2. Créez un fichier `build.spec` :
   ```python
   # -*- mode: python -*-
   
   block_cipher = None

   a = Analysis(
       ['torrent_renamer.py'],
       pathex=[],
       binaries=[],
       datas=[],
       hiddenimports=[],
       hookspath=[],
       hooksconfig={},
       runtime_hooks=[],
       excludes=[],
       win_no_prefer_redirects=False,
       win_private_assemblies=False,
       cipher=block_cipher,
       noarchive=False,
   )
   pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

   exe = EXE(
       pyz,
       a.scripts,
       a.binaries,
       a.zipfiles,
       a.datas,
       [],
       name='TorrentRenamer',
       debug=False,
       bootloader_ignore_signals=False,
       strip=False,
       upx=True,
       upx_exclude=[],
       runtime_tmpdir=None,
       console=False,  # Changez à True pour voir la console en debug
       icon='icon.ico',  # Ajoutez une icône si vous voulez
       disable_windowed_traceback=False,
       argv_emulation=False,
       target_arch=None,
       codesign_identity=None,
       entitlements_file=None,
   )
   ```

3. Compilez avec :
   ```bash
   pyinstaller build.spec --onefile --noconsole
   ```

#### Méthode 2: Avec auto-py-to-exe (interface graphique)

1. Installez :
   ```bash
   pip install auto-py-to-exe
   ```

2. Lancez :
   ```bash
   auto-py-to-exe
   ```

3. Configurez :
   - Script : `torrent_renamer.py`
   - Onefile
   - Window Based (pas de console)
   - Ajoutez l'icône si vous voulez
   - Cliquez sur "Convert .py to .exe"

### 3. Structure finale du projet

```
TorrentRenamer/
│
├── dist/                   # Dossier des exécutables générés
│   └── TorrentRenamer.exe  # Fichier principal
│
├── build/                  # Fichiers temporaires de compilation
├── icons/                  # Dossier pour les icônes
│   └── icon.ico            # Icône de l'application
│
├── src/                    # Code source (optionnel)
│   └── torrent_renamer.py  # Script principal
│
├── torrent_renamer.log     # Fichier log généré
├── README.md               # Documentation
└── requirements.txt        # Dépendances (PySide6, bencodepy)
```

### 4. Pour distribuer votre application

1. Compressez le dossier `dist/` avec l'exécutable
2. Incluez le README.md
3. Optionnel : ajoutez un fichier LICENCE
4. Créez une archive ZIP nommée `TorrentRenamer_v1.0.zip`

### 5. Astuces supplémentaires

- Pour réduire la taille de l'exécutable :
  ```bash
  pip install pyinstaller --upgrade
  pyinstaller --onefile --noconsole --clean --upx-dir=path/to/upx torrent_renamer.py
  ```

- Pour signer l'exécutable (optionnel) :
  ```bash
  signtool sign /fd SHA256 /a /tr http://timestamp.digicert.com /td SHA256 /v TorrentRenamer.exe
  ```

Ce package complet vous donnera une application professionnelle et facile à distribuer.