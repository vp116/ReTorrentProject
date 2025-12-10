import hashlib
from pathlib import Path
import hashlib
import logging
import re
from pathlib import Path

import unicodedata
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
                               QWidget, QLabel, QPushButton, QFileDialog, QListWidget,
                               QMessageBox, QProgressBar, QLineEdit, QCheckBox)

# ---- Configuration du Journal ----
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('torrent_renamer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ---- Logique Métier ----
class TraiteurTorrent:
    """Gère la logique de traitement des fichiers torrent"""

    def __init__(self):
        self.dict_hash = {}
        self.observateurs = []

    def ajouter_observateur(self, observateur):
        """Ajoute un observateur (modèle Observer)"""
        self.observateurs.append(observateur)

    def notifier_observateurs(self, type_evenement, message):
        """Notifie tous les observateurs"""
        for observateur in self.observateurs:
            observateur.mettre_a_jour(type_evenement, message)

    def normaliser_nom_fichier(self, nom):
        """Normalise le nom pour un fichier valide"""
        try:
            nom = unicodedata.normalize('NFKD', nom).encode('ascii', 'ignore').decode('ascii')
            nom = re.sub(r'[\\/*?:"<>|]', '', nom)
            nom = re.sub(r'\s+', ' ', nom).strip()
            return nom if nom else None
        except Exception as e:
            logger.error(f"Échec normalisation nom: {e}")
            return None

    def calculer_hash_fichier(self, chemin_fichier):
        """Calcule le hash MD5 pour détection des doublons"""
        try:
            hash_md5 = hashlib.md5()
            with open(chemin_fichier, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.error(f"Échec calcul hash {chemin_fichier}: {e}")
            return None

    def obtenir_nom_torrent(self, chemin_torrent):
        """Extrait le nom du fichier torrent"""
        try:
            with open(chemin_torrent, 'rb') as f:
                donnees_torrent = bencodepy.decode(f.read())

            if not donnees_torrent or b'info' not in donnees_torrent:
                return None

            nom = donnees_torrent[b'info'].get(b'name', b'').decode('utf-8', errors='replace')
            return self.normaliser_nom_fichier(nom)
        except Exception as e:
            logger.error(f"Échec lecture torrent {chemin_torrent}: {e}")
            return None

    def traiter_fichier(self, fichier_torrent, supprimer_doublons=True, sauvegarde=False):
        """Traite un fichier torrent individuel"""
        try:
            hash_fichier = self.calculer_hash_fichier(fichier_torrent)
            if not hash_fichier:
                return "erreur", "Échec calcul hash"

            # Obtenir le nom nettoyé
            nom_torrent = self.obtenir_nom_torrent(fichier_torrent)
            if not nom_torrent:
                self.dict_hash[hash_fichier] = fichier_torrent
                return "ignore", f"Ignoré (nom invalide): {fichier_torrent.name}"

            nouveau_nom = f"{nom_torrent}.torrent"
            nouveau_chemin = fichier_torrent.with_name(nouveau_nom)

            # NOUVEAU: Cas où le fichier est déjà correctement nommé
            if fichier_torrent.name.lower() == nouveau_nom.lower():
                self.dict_hash[hash_fichier] = fichier_torrent
                return "deja_renomme", f"Déjà correctement nommé: {fichier_torrent.name}"

            # NOUVEAU: Vérifier si le fichier cible existe déjà
            if nouveau_chemin.exists():
                hash_cible = self.calculer_hash_fichier(nouveau_chemin)

                if hash_cible == hash_fichier:
                    # Même contenu = doublon exact, on supprime le fichier source
                    fichier_torrent.unlink()
                    return "doublon_exact", f"Doublon exact supprimé: {fichier_torrent.name}"
                else:
                    # Contenu différent mais même nom - on ajoute un suffixe
                    compteur = 1
                    while True:
                        nom_temp = f"{nom_torrent}_{compteur}.torrent"
                        chemin_temp = fichier_torrent.with_name(nom_temp)
                        if not chemin_temp.exists():
                            nouveau_nom = nom_temp
                            nouveau_chemin = chemin_temp
                            break
                        compteur += 1

            # Créer une sauvegarde si demandé
            if sauvegarde:
                chemin_sauvegarde = fichier_torrent.with_name(f"{fichier_torrent.stem}_backup{fichier_torrent.suffix}")
                fichier_torrent.replace(chemin_sauvegarde)
                fichier_torrent = chemin_sauvegarde

            # Effectuer le renommage
            fichier_torrent.rename(nouveau_chemin)
            self.dict_hash[hash_fichier] = nouveau_chemin
            return "renomme", f"Renommé en: {nouveau_nom}"

        except Exception as e:
            logger.error(f"Erreur traitement {fichier_torrent.name}: {e}")
            return "erreur", f"Erreur: {str(e)}"


class InterfaceRenommage(QMainWindow):
    """Fenêtre principale de l'application"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Renommeur de Torrents")
        self.setMinimumSize(800, 600)
        self.traiteur = TraiteurTorrent()
        self.traiteur.ajouter_observateur(self)
        self.initialiser_interface()

    def initialiser_interface(self):
        """Initialise les composants de l'interface"""
        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        layout = QVBoxLayout()
        widget_central.setLayout(layout)

        # Sélection de dossier
        layout_repertoire = QHBoxLayout()
        self.champ_repertoire = QLineEdit()
        self.champ_repertoire.setPlaceholderText("Sélectionnez un dossier contenant des torrents...")
        layout_repertoire.addWidget(self.champ_repertoire)

        bouton_parcourir = QPushButton("Parcourir...")
        bouton_parcourir.clicked.connect(self.parcourir_repertoire)
        layout_repertoire.addWidget(bouton_parcourir)
        layout.addLayout(layout_repertoire)

        # Options
        layout_options = QHBoxLayout()
        self.coche_doublons = QCheckBox("Supprimer les doublons")
        self.coche_doublons.setChecked(True)
        layout_options.addWidget(self.coche_doublons)

        self.coche_sauvegarde = QCheckBox("Créer des sauvegardes")
        layout_options.addWidget(self.coche_sauvegarde)
        layout.addLayout(layout_options)

        # Liste des fichiers
        self.liste_fichiers = QListWidget()
        layout.addWidget(self.liste_fichiers)

        # Boutons d'action
        layout_boutons = QHBoxLayout()
        self.bouton_traiter = QPushButton("Traiter les fichiers")
        self.bouton_traiter.clicked.connect(self.commencer_traitement)
        layout_boutons.addWidget(self.bouton_traiter)

        bouton_effacer = QPushButton("Effacer la liste")
        bouton_effacer.clicked.connect(self.effacer_liste)
        layout_boutons.addWidget(bouton_effacer)
        layout.addLayout(layout_boutons)

        # Barre de progression
        self.barre_progression = QProgressBar()
        self.barre_progression.setVisible(False)
        layout.addWidget(self.barre_progression)

        # Statut
        self.label_statut = QLabel("Prêt. Sélectionnez un dossier pour commencer.")
        layout.addWidget(self.label_statut)

    def parcourir_repertoire(self):
        """Ouvre la boîte de dialogue pour sélectionner un dossier"""
        repertoire = QFileDialog.getExistingDirectory(self, "Sélectionner un dossier")
        if repertoire:
            self.champ_repertoire.setText(repertoire)
            self.scanner_repertoire(repertoire)

    def scanner_repertoire(self, repertoire):
        """Scanne un dossier pour trouver des fichiers torrent"""
        chemin = Path(repertoire)
        if not chemin.exists():
            self.afficher_erreur("Le dossier n'existe pas")
            return

        self.fichiers_torrent = list(chemin.glob('*.torrent'))
        self.liste_fichiers.clear()

        if not self.fichiers_torrent:
            self.mettre_a_jour("statut", "Aucun fichier .torrent trouvé")
            return

        self.liste_fichiers.addItems([f.name for f in self.fichiers_torrent])
        self.mettre_a_jour("statut", f"{len(self.fichiers_torrent)} fichiers .torrent trouvés")

    def effacer_liste(self):
        """Efface la liste actuelle des fichiers"""
        self.liste_fichiers.clear()
        self.fichiers_torrent = []
        self.mettre_a_jour("statut", "Liste effacée")

    def commencer_traitement(self):
        """Démarre le traitement des fichiers en arrière-plan"""
        if not hasattr(self, 'fichiers_torrent') or not self.fichiers_torrent:
            self.afficher_erreur("Aucun fichier à traiter")
            return

        self.worker = ThreadTraitement(
            self.fichiers_torrent,
            self.traiteur,
            self.coche_doublons.isChecked(),
            self.coche_sauvegarde.isChecked()
        )
        self.worker.progression.connect(self.mettre_a_jour_progression)
        self.worker.termine.connect(self.traitement_termine)

        self.bouton_traiter.setEnabled(False)
        self.barre_progression.setMaximum(len(self.fichiers_torrent))
        self.barre_progression.setValue(0)
        self.barre_progression.setVisible(True)
        self.mettre_a_jour("statut", "Traitement en cours...")

        self.worker.start()

    def mettre_a_jour_progression(self, actuel, total, message):
        """Met à jour l'affichage de progression"""
        self.barre_progression.setValue(actuel)
        if actuel <= self.liste_fichiers.count():
            self.liste_fichiers.item(actuel - 1).setText(message)
        QApplication.processEvents()

    def traitement_termine(self, resultat):
        """Gère la fin du traitement"""
        # NOUVEAU : Ajout du compteur pour les fichiers déjà renommés
        renommes, doublons, deja_renommes, erreurs = resultat
        self.bouton_traiter.setEnabled(True)
        self.barre_progression.setVisible(False)

        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("Traitement terminé")
        msg.setText(
            f"Résultats:\n\n"
            f"- {renommes} fichiers renommés\n"
            f"- {doublons} doublons supprimés\n"
            f"- {deja_renommes} fichiers déjà correctement nommés\n"
            f"- {erreurs} erreurs"
        )
        msg.exec()

        self.mettre_a_jour("statut",
                           f"Terminé. {renommes} renommés, {doublons} doublons supprimés, "
                           f"{deja_renommes} déjà corrects")

    def afficher_erreur(self, message):
        """Affiche un message d'erreur"""
        QMessageBox.critical(self, "Erreur", message)
        logger.error(message)

    def mettre_a_jour(self, type_evenement, message):
        """Méthode de mise à jour pour le modèle Observer"""
        if type_evenement == "statut":
            self.label_statut.setText(message)
        logger.info(f"{type_evenement.upper()}: {message}")


class ThreadTraitement(QThread):
    """Thread pour le traitement en arrière-plan"""
    progression = Signal(int, int, str)
    termine = Signal(tuple)

    def __init__(self, fichiers, traiteur, supprimer_doublons, sauvegarde):
        super().__init__()
        self.fichiers = fichiers
        self.traiteur = traiteur
        self.supprimer_doublons = supprimer_doublons
        self.sauvegarde = sauvegarde

    def run(self):
        """Exécution du thread"""
        renommes = 0
        doublons = 0
        deja_renommes = 0  # NOUVEAU: Compteur pour fichiers déjà correctement nommés
        erreurs = 0

        for i, fichier_torrent in enumerate(self.fichiers, 1):
            resultat, message = self.traiteur.traiter_fichier(
                fichier_torrent,
                self.supprimer_doublons,
                self.sauvegarde
            )

            if resultat == "renomme":
                renommes += 1
            elif resultat == "doublon_exact":
                doublons += 1
            elif resultat == "deja_renomme":  # NOUVEAU: Cas des fichiers déjà corrects
                deja_renommes += 1
            elif resultat == "erreur":
                erreurs += 1

            self.progression.emit(i, len(self.fichiers), message)

        # NOUVEAU: Ajout du compteur deja_renommes dans le résultat
        self.termine.emit((renommes, doublons, deja_renommes, erreurs))


if __name__ == "__main__":
    try:
        import bencodepy
    except ImportError:
        print("Erreur: module bencodepy requis. Installez-le avec: pip install bencodepy")
        exit(1)

    app = QApplication([])
    fenetre = InterfaceRenommage()
    fenetre.show()
    app.exec()
