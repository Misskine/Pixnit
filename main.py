import sys
sys.path.insert(0, r"C:\Users\Nour\AppData\Roaming\Python\Python314\site-packages")

import os, json
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QSlider, QScrollArea, QHBoxLayout, QVBoxLayout, QGridLayout,
    QInputDialog, QFileDialog, QMessageBox, QDialog, QDialogButtonBox,
    QSpinBox, QColorDialog, QCheckBox, QMenu, QRadioButton, QButtonGroup,
    QLineEdit, QComboBox, QTextEdit, QFormLayout, QToolBar, QStatusBar
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage, QPainter, QColor, QPen, QFont, QAction

from PIL import Image as PILImage
from login import AuthWindow
from db import get_projects, save_project, delete_project, get_user
from pixknit import publier_patron

try:
    _RESAMPLE = PILImage.Resampling.NEAREST
except AttributeError:
    _RESAMPLE = PILImage.NEAREST  # type: ignore[attr-defined]


def pil_to_qpixmap(img: PILImage.Image) -> QPixmap:
    img  = img.convert("RGB")
    data = img.tobytes("raw", "RGB")
    return QPixmap.fromImage(
        QImage(data, img.width, img.height,
               img.width * 3, QImage.Format.Format_RGB888))


def pixeliser(img: PILImage.Image, nb: int, taille: int) -> PILImage.Image:
    w, h  = img.size
    h_r   = max(1, int(nb / (w / h)))   # hauteur proportionnelle à la largeur
    small = img.resize((nb, h_r), _RESAMPLE)
    return small.resize((nb * taille, h_r * taille), _RESAMPLE)



class CropDialog(QDialog):
    def __init__(self, img: PILImage.Image, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Rogner l'image")
        self.setFixedWidth(260)
        w, h = img.size

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Image : {w} × {h} px"))

        grid = QGridLayout()
        self.sp_left   = self._spin(w)
        self.sp_right  = self._spin(w)
        self.sp_top    = self._spin(h)
        self.sp_bottom = self._spin(h)
        for row, (lbl, sb) in enumerate([
            ("Gauche :", self.sp_left), ("Droite :", self.sp_right),
            ("Haut :",   self.sp_top),  ("Bas :",   self.sp_bottom),
        ]):
            grid.addWidget(QLabel(lbl), row, 0)
            grid.addWidget(sb,          row, 1)
        lay.addLayout(grid)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _spin(self, max_val: int) -> QSpinBox:
        sb = QSpinBox()
        sb.setRange(0, max_val - 1)
        sb.setSuffix(" px")
        return sb

    def values(self) -> tuple[int, int, int, int]:
        return (self.sp_left.value(), self.sp_top.value(),
                self.sp_right.value(), self.sp_bottom.value())


class RotateDialog(QDialog):
    TRANSFORMS = [
        ("90° droite",        lambda i: i.transpose(PILImage.Transpose.ROTATE_270)),
        ("90° gauche",        lambda i: i.transpose(PILImage.Transpose.ROTATE_90)),
        ("180°",              lambda i: i.transpose(PILImage.Transpose.ROTATE_180)),
        ("Miroir horizontal", lambda i: i.transpose(PILImage.Transpose.FLIP_LEFT_RIGHT)),
        ("Miroir vertical",   lambda i: i.transpose(PILImage.Transpose.FLIP_TOP_BOTTOM)),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pivoter / Retourner")
        self._choice = 0

        lay   = QVBoxLayout(self)
        group = QButtonGroup(self)
        for idx, (label, _) in enumerate(self.TRANSFORMS):
            rb = QRadioButton(label)
            if idx == 0:
                rb.setChecked(True)
            rb.toggled.connect(lambda checked, i=idx: self._select(i, checked))
            group.addButton(rb)
            lay.addWidget(rb)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _select(self, idx: int, checked: bool):
        if checked:
            self._choice = idx

    def apply(self, img: PILImage.Image) -> PILImage.Image:
        return self.TRANSFORMS[self._choice][1](img)


class ExportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Exporter le patron")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Choisissez les formats :"))
        self.chk_png_grid   = QCheckBox("PNG avec grille")
        self.chk_png_nogrid = QCheckBox("PNG sans grille")
        self.chk_json       = QCheckBox("JSON (couleurs)")
        self.chk_png_nogrid.setChecked(True)
        for chk in [self.chk_png_grid, self.chk_png_nogrid, self.chk_json]:
            lay.addWidget(chk)
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)


class PublierDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Publier sur pixknit")
        self.setFixedWidth(340)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        lay.addWidget(QLabel("— Informations du patron —"))
        form = QFormLayout()
        self.inp_titre = QLineEdit()
        self.inp_titre.setPlaceholderText("Titre du patron")
        form.addRow("Titre :", self.inp_titre)

        self.inp_desc = QTextEdit()
        self.inp_desc.setFixedHeight(60)
        self.inp_desc.setPlaceholderText("Description…")
        form.addRow("Description :", self.inp_desc)

        self.cmb_technique = QComboBox()
        self.cmb_technique.addItems(["crochet", "tricot", "point de croix", "perler beads"])
        form.addRow("Technique :", self.cmb_technique)

        self.cmb_niveau = QComboBox()
        self.cmb_niveau.addItems(["Débutant·e", "Intermédiaire", "Avancé·e"])
        form.addRow("Niveau :", self.cmb_niveau)

        self.inp_duree = QLineEdit()
        self.inp_duree.setPlaceholderText("≈ 1 h")
        form.addRow("Durée :", self.inp_duree)

        self.inp_tags = QLineEdit()
        self.inp_tags.setPlaceholderText("chat, kawaii, pixel")
        form.addRow("Tags :", self.inp_tags)
        lay.addLayout(form)

        lay.addWidget(QLabel("— Connexion pixknit —"))
        form2 = QFormLayout()
        self.inp_pseudo = QLineEdit()
        self.inp_pseudo.setPlaceholderText("Pseudo pixknit")
        form2.addRow("Pseudo :", self.inp_pseudo)

        self.inp_mdp = QLineEdit()
        self.inp_mdp.setEchoMode(QLineEdit.EchoMode.Password)
        self.inp_mdp.setPlaceholderText("Mot de passe")
        form2.addRow("Mot de passe :", self.inp_mdp)
        lay.addLayout(form2)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def get_data(self) -> dict:
        return {
            "titre":       self.inp_titre.text().strip(),
            "description": self.inp_desc.toPlainText().strip(),
            "technique":   self.cmb_technique.currentText(),
            "niveau":      self.cmb_niveau.currentText(),
            "duree":       self.inp_duree.text().strip() or "≈ 1 h",
            "tags":        self.inp_tags.text().strip(),
            "pseudo":      self.inp_pseudo.text().strip(),
            "password":    self.inp_mdp.text(),
        }



class ImageCanvas(QLabel):
    # Signal émis quand l'utilisateur clique en mode "changer couleur"
    color_picked = pyqtSignal(int, int, str)

    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._grille   = False
        self._nb_px    = 10
        self._taille   = 10
        self._ratio    = 1.0
        self._base_pix: QPixmap | None = None
        self._mode     = "normal"
        self._overrides: dict[tuple[int, int], str] = {}

    def set_image(self, img: PILImage.Image, nb: int, taille: int):
        self._nb_px  = nb
        self._taille = taille
        w, h = img.size
        self._ratio  = w / h
        self._base_pix = pil_to_qpixmap(img)
        self._redraw()

    def toggle_grille(self, on: bool):
        self._grille = on
        self._redraw()

    def set_mode(self, mode: str):
        self._mode = mode
        self.setCursor(Qt.CursorShape.CrossCursor if mode == "color_pick"
                       else Qt.CursorShape.ArrowCursor)

    def set_override(self, col: int, row: int, color: str):
        self._overrides[(col, row)] = color
        self._redraw()

    def clear_overrides(self):
        self._overrides.clear()
        self._redraw()

    def get_overrides(self) -> dict[tuple[int, int], str]:
        return dict(self._overrides)

    def mousePressEvent(self, ev):
        if ev is None or self._mode != "color_pick" or self._base_pix is None:
            return
        col = int(ev.position().x()) // self._taille
        row = int(ev.position().y()) // self._taille
        # Échantillonne au centre du pixel pour éviter les bords
        cx  = col * self._taille + self._taille // 2
        cy  = row * self._taille + self._taille // 2
        img = self._base_pix.toImage()
        if 0 <= cx < img.width() and 0 <= cy < img.height():
            existing = self._overrides.get((col, row))
            hex_col  = existing if existing else QColor(img.pixel(cx, cy)).name()
            self.color_picked.emit(col, row, hex_col)

    def _redraw(self):
        if self._base_pix is None:
            return
        pix     = QPixmap(self._base_pix)
        painter = QPainter(pix)

        for (col, row), color in self._overrides.items():
            painter.fillRect(col * self._taille, row * self._taille,
                             self._taille, self._taille, QColor(color))

        if self._grille:
            pen = QPen(QColor("#ff4444"))
            pen.setWidth(1)
            painter.setPen(pen)
            h_r = max(1, int(self._nb_px / self._ratio))
            for i in range(self._nb_px + 1):
                painter.drawLine(i * self._taille, 0,
                                 i * self._taille, h_r * self._taille)
            for j in range(h_r + 1):
                painter.drawLine(0, j * self._taille,
                                 self._nb_px * self._taille, j * self._taille)

        painter.end()
        self.setPixmap(pix)
        self.resize(pix.size())



class MainWindow(QMainWindow):
    def __init__(self, username: str):
        super().__init__()
        self.username  = username
        self._img: PILImage.Image | None = None
        self._img_path: str | None       = None

        self.setWindowTitle(f"KNIT2CODE — {username}")
        self.setMinimumSize(700, 500)

        self._build_menus()
        self._build_toolbar()
        self._build_central()
        self._build_statusbar()

        self._load_default_image()
        self._refresh_projects()

    def _build_menus(self):
        mb = self.menuBar()

        m_fichier = mb.addMenu("Fichier")
        m_fichier.addAction("Ouvrir image…",       self._open_image)
        m_fichier.addSeparator()
        m_fichier.addAction("Sauvegarder projet",  self._save_project)
        m_fichier.addSeparator()
        m_fichier.addAction("Quitter",             self.close)

        m_edit = mb.addMenu("Édition")
        m_edit.addAction("Pivoter / Retourner",    self._tool_rotate)
        m_edit.addAction("Changer couleur",        self._tool_color_start)
        m_edit.addAction("Réinitialiser couleurs", self._tool_color_reset)

        m_export = mb.addMenu("Export")
        m_export.addAction("Exporter le patron",   self._tool_export)
        m_export.addAction("Publier sur pixknit",  self._tool_publier)

        mb.addAction("Mes projets", self._show_projects_dialog)

    def _build_toolbar(self):
        tb = QToolBar("Outils")
        tb.setIconSize(QSize(16, 16))
        self.addToolBar(tb)

        tb.addAction("📂 Ouvrir",      self._open_image)
        tb.addAction("✂ Rogner",       self._tool_crop)
        tb.addAction("↻ Pivoter",      self._tool_rotate)
        tb.addAction("🎨 Couleur",     self._tool_color_start)
        tb.addSeparator()
        tb.addAction("💾 Sauvegarder", self._save_project)
        tb.addAction("📤 Exporter",    self._tool_export)
        tb.addAction("🌐 Publier",     self._tool_publier)
        tb.addSeparator()

        tb.addWidget(QLabel(" Pixels :"))
        self._slider_px = QSlider(Qt.Orientation.Horizontal)
        self._slider_px.setRange(5, 200)
        self._slider_px.setValue(10)
        self._slider_px.setFixedWidth(120)
        self._slider_px.valueChanged.connect(self._on_sliders)
        tb.addWidget(self._slider_px)

        tb.addWidget(QLabel(" Taille :"))
        self._slider_sz = QSlider(Qt.Orientation.Horizontal)
        self._slider_sz.setRange(2, 50)
        self._slider_sz.setValue(10)
        self._slider_sz.setFixedWidth(100)
        self._slider_sz.valueChanged.connect(self._on_sliders)
        tb.addWidget(self._slider_sz)

        tb.addSeparator()
        self._chk_grille = QCheckBox("Grille")
        self._chk_grille.toggled.connect(lambda on: self._canvas.toggle_grille(on))
        tb.addWidget(self._chk_grille)

    def _build_central(self):
        self._canvas = ImageCanvas()
        self._canvas.setText("Ouvrez une image  (Fichier → Ouvrir image)")
        self._canvas.color_picked.connect(self._on_color_picked)

        scroll = QScrollArea()
        scroll.setWidget(self._canvas)
        scroll.setWidgetResizable(False)
        self.setCentralWidget(scroll)

    def _build_statusbar(self):
        self._status = QStatusBar()
        self.setStatusBar(self._status)

    def _refresh_projects(self):
        nb = len(get_projects(self.username))
        self._status.showMessage(f"Connecté : {self.username}  |  Projets : {nb} / 3")


    def _load_default_image(self):
        if os.path.exists("image copy.png"):
            self._load_image_file("image copy.png")

    def _load_image_file(self, path: str):
        self._img      = PILImage.open(path).convert("RGB")
        self._img_path = path
        w, h = self._img.size
        self._slider_px.setValue(max(5, w // 10))
        self._slider_sz.setValue(max(2, w // max(5, w // 10)))
        self._canvas.clear_overrides()
        self._update_canvas()

    def _update_canvas(self):
        if self._img is None:
            return
        nb  = self._slider_px.value()
        sz  = self._slider_sz.value()
        pix = pixeliser(self._img, nb, sz)
        self._canvas.set_image(pix, nb, sz)

    def _on_sliders(self):
        self._update_canvas()

    def _open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir une image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)")
        if path:
            self._load_image_file(path)

    def _require_image(self) -> bool:
        if self._img is None:
            QMessageBox.warning(self, "Info", "Aucune image chargée.")
            return False
        return True


    def _save_project(self):
        if not self._img_path:
            QMessageBox.warning(self, "Info", "Aucune image chargée.")
            return
        name, ok = QInputDialog.getText(self, "Sauvegarder", "Nom du projet :")
        if not ok or not name.strip():
            return
        ok2, msg = save_project(
            self.username, name, self._img_path,
            self._slider_px.value(), self._slider_sz.value())
        if ok2:
            QMessageBox.information(self, "Sauvegardé !", msg)
            self._refresh_projects()
        else:
            QMessageBox.critical(self, "Erreur", msg)

    def _load_project(self, proj: dict):
        try:
            self._img      = PILImage.open(proj["image_path"]).convert("RGB")
            self._img_path = proj["image_path"]
            self._slider_px.setValue(proj["nb_pixels"])
            self._slider_sz.setValue(proj["taille_pixel"])
            self._canvas.clear_overrides()
            self._update_canvas()
        except FileNotFoundError:
            QMessageBox.critical(self, "Erreur", "Fichier image introuvable.")

    def _delete_project(self, pid: int):
        if (QMessageBox.question(self, "Supprimer", "Supprimer ce projet ?")
                == QMessageBox.StandardButton.Yes):
            ok, msg = delete_project(pid)
            if ok:
                self._refresh_projects()

    def _show_projects_dialog(self):
        dlg      = QDialog(self)
        dlg.setWindowTitle("Mes projets")
        dlg.setMinimumWidth(280)
        lay      = QVBoxLayout(dlg)
        projects = get_projects(self.username)

        lay.addWidget(QLabel(f"Projets sauvegardés : {len(projects)} / 3"))

        if not projects:
            lay.addWidget(QLabel("Aucun projet pour l'instant."))
        else:
            for p in projects:
                row = QHBoxLayout()
                row.addWidget(QLabel(p["name"]), stretch=1)

                btn_load = QPushButton("Charger")
                btn_load.clicked.connect(
                    lambda _, proj=p, d=dlg: (self._load_project(proj), d.accept()))
                row.addWidget(btn_load)

                btn_del = QPushButton("✕")
                btn_del.setFixedWidth(28)
                btn_del.clicked.connect(
                    lambda _, pid=p["id"], d=dlg: (self._delete_project(pid), d.accept()))
                row.addWidget(btn_del)

                lay.addLayout(row)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        dlg.exec()


    def _tool_crop(self):
        if not self._require_image():
            return
        assert self._img is not None
        dlg = CropDialog(self._img, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        l, t, r, b = dlg.values()
        w, h = self._img.size
        box  = (l, t, w - r, h - b)
        if box[0] >= box[2] or box[1] >= box[3]:
            QMessageBox.warning(self, "Erreur", "Marges trop grandes.")
            return
        self._img = self._img.crop(box)
        self._canvas.clear_overrides()
        self._update_canvas()

    def _tool_rotate(self):
        if not self._require_image():
            return
        dlg = RotateDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            assert self._img is not None
            self._img = dlg.apply(self._img)
            self._canvas.clear_overrides()
            self._update_canvas()

    def _tool_color_start(self):
        if not self._require_image():
            return
        self._canvas.set_mode("color_pick")
        self._status.showMessage("Mode couleur actif — cliquez sur un pixel")

    def _on_color_picked(self, col: int, row: int, hex_color: str):
        color = QColorDialog.getColor(QColor(hex_color), self,
                                      "Choisir la nouvelle couleur")
        self._canvas.set_mode("normal")
        self._refresh_projects()
        if color.isValid():
            self._canvas.set_override(col, row, color.name())

    def _tool_color_reset(self):
        self._canvas.clear_overrides()

    def _tool_export(self):
        if not self._require_image():
            return
        dlg = ExportDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        folder = QFileDialog.getExistingDirectory(self, "Choisir le dossier")
        if not folder:
            return

        nb   = self._slider_px.value()
        sz   = self._slider_sz.value()
        base = os.path.splitext(os.path.basename(self._img_path or "patron"))[0]
        assert self._img is not None

        if dlg.chk_png_nogrid.isChecked():
            img = self._apply_overrides(pixeliser(self._img, nb, sz), sz)
            img.save(os.path.join(folder, f"{base}_patron.png"))

        if dlg.chk_png_grid.isChecked():
            img     = self._apply_overrides(pixeliser(self._img, nb, sz), sz)
            pixmap  = pil_to_qpixmap(img)
            h_r     = max(1, int(nb / (self._img.width / self._img.height)))
            painter = QPainter(pixmap)
            pen     = QPen(QColor("#ff4444"))
            pen.setWidth(1)
            painter.setPen(pen)
            for i in range(nb + 1):
                painter.drawLine(i * sz, 0, i * sz, h_r * sz)
            for j in range(h_r + 1):
                painter.drawLine(0, j * sz, nb * sz, j * sz)
            painter.end()
            pixmap.save(os.path.join(folder, f"{base}_patron_grille.png"))

        if dlg.chk_json.isChecked():
            grid = self._build_grid(nb, sz)
            with open(os.path.join(folder, f"{base}_patron.json"),
                      "w", encoding="utf-8") as f:
                json.dump({"couleurs": grid, "largeur": nb,
                           "hauteur": len(grid), "taille": sz}, f, indent=2)

        QMessageBox.information(self, "Export", f"Patron exporté dans :\n{folder}")

    def _tool_publier(self):
        if not self._require_image():
            return
        dlg = PublierDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        meta = dlg.get_data()
        if not meta["titre"]:
            QMessageBox.warning(self, "Erreur", "Le titre est obligatoire.")
            return
        if not meta["pseudo"] or not meta["password"]:
            QMessageBox.warning(self, "Erreur", "Identifiants pixknit manquants.")
            return

        nb   = self._slider_px.value()
        sz   = self._slider_sz.value()
        grid = self._build_grid(nb, sz)
        ok, msg = publier_patron({
            **meta, "couleurs": grid,
            "largeur": nb, "hauteur": len(grid), "taille": sz,
        })
        if ok:
            QMessageBox.information(self, "Publié !", msg)
        else:
            QMessageBox.critical(self, "Erreur", msg)

    # --- Helpers --------------------------------------------------------------

    def _apply_overrides(self, img: PILImage.Image, sz: int) -> PILImage.Image:
        overrides = self._canvas.get_overrides()
        if not overrides:
            return img
        from PIL import ImageDraw
        img  = img.copy()
        draw = ImageDraw.Draw(img)
        for (col, row), color in overrides.items():
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            draw.rectangle(
                [col * sz, row * sz, (col + 1) * sz - 1, (row + 1) * sz - 1],
                fill=(r, g, b))
        return img

    def _build_grid(self, nb: int, sz: int) -> list[list[str]]:
        """Construit la grille 2D de couleurs hex à partir de l'image redimensionnée."""
        assert self._img is not None
        w, h  = self._img.size
        h_r   = max(1, int(nb / (w / h)))
        small = self._img.resize((nb, h_r), _RESAMPLE).convert("RGB")
        overrides = self._canvas.get_overrides()
        grid = []
        for row in range(h_r):
            line = []
            for col in range(nb):
                if (col, row) in overrides:
                    line.append(overrides[(col, row)])
                else:
                    px = small.getpixel((col, row))
                    if isinstance(px, (list, tuple)) and len(px) >= 3:
                        r2, g2, b2 = int(px[0]), int(px[1]), int(px[2])
                    else:
                        v = int(px) if isinstance(px, (int, float)) else 0
                        r2, g2, b2 = v, v, v
                    line.append(f"#{r2:02x}{g2:02x}{b2:02x}")
            grid.append(line)
        return grid


# --- Point d'entrée -----------------------------------------------------------

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    _windows: list = []

    def on_login(username: str):
        win = MainWindow(username)
        win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        win.destroyed.connect(app.quit)
        _windows.append(win)
        win.show()

    auth = AuthWindow(on_success=on_login)
    auth.exec()

    if not _windows:
        sys.exit(0)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
