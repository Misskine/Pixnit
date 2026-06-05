import sys, os
sys.path.insert(0, r"C:\Users\Nour\AppData\Roaming\Python\Python314\site-packages")

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QLabel, QFileDialog, QMessageBox, QDialogButtonBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from db import login as db_login, register as db_register, set_profile_pic

_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


class AuthWindow(QDialog):
    """Fenêtre de connexion / inscription."""

    def __init__(self, on_success):
        super().__init__()
        self._on_success  = on_success
        self._mode        = "login"
        self._avatar_path = None

        self.setWindowTitle("Pixnit — Connexion")
        logo = os.path.join(_ASSETS, "logo.svg")
        if os.path.exists(logo):
            self.setWindowIcon(QIcon(logo))
        self.setFixedWidth(320)
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(6)

        self.inp_user = QLineEdit()
        self.inp_user.setPlaceholderText("Nom d'utilisateur")
        form.addRow("Identifiant :", self.inp_user)

        self.inp_email = QLineEdit()
        self.inp_email.setPlaceholderText("ton@email.com")
        self._lbl_email = QLabel("Email :")
        form.addRow(self._lbl_email, self.inp_email)

        self.inp_pass = QLineEdit()
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.inp_pass.setPlaceholderText("Mot de passe")
        form.addRow("Mot de passe :", self.inp_pass)

        self.inp_confirm = QLineEdit()
        self.inp_confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.inp_confirm.setPlaceholderText("Confirme le mot de passe")
        self._lbl_confirm = QLabel("Confirmer :")
        form.addRow(self._lbl_confirm, self.inp_confirm)

        lay.addLayout(form)

        self._btn_avatar = QPushButton("Choisir une photo de profil")
        self._btn_avatar.clicked.connect(self._pick_avatar)
        lay.addWidget(self._btn_avatar)

        self._lbl_avatar = QLabel("Aucune image sélectionnée")
        self._lbl_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._lbl_avatar)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btns.accepted.connect(self._submit)
        lay.addWidget(btns)

        self._btn_toggle = QPushButton("→ Créer un compte")
        self._btn_toggle.setFlat(True)
        self._btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_toggle.clicked.connect(self._toggle_mode)
        lay.addWidget(self._btn_toggle, alignment=Qt.AlignmentFlag.AlignRight)

        self._appliquer_mode()

        self.inp_user.returnPressed.connect(self._submit)
        self.inp_pass.returnPressed.connect(self._submit)
        self.inp_confirm.returnPressed.connect(self._submit)

    def _appliquer_mode(self):
        en_inscription = self._mode == "register"
        self.inp_email.setVisible(en_inscription)
        self._lbl_email.setVisible(en_inscription)
        self.inp_confirm.setVisible(en_inscription)
        self._lbl_confirm.setVisible(en_inscription)
        self._btn_avatar.setVisible(en_inscription)
        self._lbl_avatar.setVisible(en_inscription)
        if en_inscription:
            self.setWindowTitle("KNIT2CODE — Créer un compte")
            self._btn_toggle.setText("→ Déjà un compte ? Se connecter")
        else:
            self.setWindowTitle("KNIT2CODE — Connexion")
            self._btn_toggle.setText("→ Créer un compte")
        self.adjustSize()

    def _toggle_mode(self):
        self._mode = "register" if self._mode == "login" else "login"
        self.inp_user.clear()
        self.inp_email.clear()
        self.inp_pass.clear()
        self.inp_confirm.clear()
        self._avatar_path = None
        self._lbl_avatar.setText("Aucune image sélectionnée")
        self._appliquer_mode()

    def _pick_avatar(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Photo de profil", "",
            "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            self._avatar_path = path
            self._lbl_avatar.setText(os.path.basename(path))

    def _submit(self):
        username = self.inp_user.text().strip()
        password = self.inp_pass.text()

        if not username or not password:
            QMessageBox.warning(self, "Champs vides", "Remplis tous les champs.")
            return

        if self._mode == "login":
            ok, msg = db_login(username, password)
            if ok:
                self.accept()
                self._on_success(username)
            else:
                QMessageBox.critical(self, "Erreur de connexion", msg)

        else:  # inscription
            email = self.inp_email.text().strip()
            if not email:
                QMessageBox.warning(self, "Email requis", "Renseigne ton email.")
                return
            if password != self.inp_confirm.text():
                QMessageBox.critical(self, "Erreur",
                                     "Les mots de passe ne correspondent pas.")
                return
            ok, msg = db_register(username, password, email)
            if ok:
                if self._avatar_path:
                    try:
                        set_profile_pic(username, self._avatar_path)
                    except Exception:
                        pass
                QMessageBox.information(self, "Compte créé",
                                        f"Bienvenue {username} !\nTu peux maintenant te connecter.")
                self._toggle_mode()
            else:
                QMessageBox.critical(self, "Erreur", msg)
