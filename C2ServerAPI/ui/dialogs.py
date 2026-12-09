from ui.shared import *
from PyQt5.QtCore import QThread
from core.google_sheet import ConnexionSheet
from PyQt5.QtWidgets import QWidget

class InstantToolTipFilter(QObject):
    def __init__(self, delay_ms=500, parent=None):
        super().__init__(parent)
        self.delay_ms = int(delay_ms)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._show_pending)
        self._pending_widget = None

    def eventFilter(self, obj, ev):
        et = ev.type()
        if isinstance(obj, QWidget):
            if et == QEvent.Enter:
                if obj.toolTip():
                    self._pending_widget = obj
                    self._timer.start(self.delay_ms)
                else:
                    self._cancel()
                return False
            if et == QEvent.ToolTip:
                return True
            if et in (QEvent.Leave, QEvent.MouseButtonPress):
                QToolTip.hideText()
                self._cancel()
                return False
            if et == QEvent.MouseMove:
                return False
        return False

    def _cancel(self):
        if self._timer.isActive():
            self._timer.stop()
        self._pending_widget = None

    def _show_pending(self):
        w = self._pending_widget
        self._pending_widget = None
        if not w:
            return
        try:
            if not w.toolTip():
                return
            pos = QCursor.pos()
            if not w.rect().contains(w.mapFromGlobal(pos)):
                return
            QToolTip.showText(pos, w.toolTip(), w)
        except Exception:
            pass

class _SanctionedRowDelegate(QStyledItemDelegate):

    def paint(self, painter, option, index):
        bg = index.data(Qt.BackgroundRole)
        fg = index.data(Qt.ForegroundRole)

        if isinstance(bg, QBrush) and bg.style() != Qt.NoBrush:
            painter.fillRect(option.rect, bg)
            if option.state & QStyle.State_Selected:
                painter.fillRect(option.rect, QColor(0, 0, 0, 70))
            elif option.state & QStyle.State_MouseOver:
                painter.fillRect(option.rect, QColor(0, 0, 0, 40))

            option.state &= ~QStyle.State_Selected
            option.state &= ~QStyle.State_MouseOver
            option.backgroundBrush = QBrush()

        if isinstance(fg, QBrush):
            option.palette.setBrush(option.palette.Text, fg)
            option.palette.setBrush(option.palette.HighlightedText, fg)

        super().paint(painter, option, index)

class _SanctionHistoryWorker(QThread):
    loaded = pyqtSignal(object, object)
    failed = pyqtSignal(str)

    def __init__(self, conn=None, parent=None):
        super().__init__(parent)
        self.conn = conn

    def run(self):
        try:
            if self.conn is None:
                self.conn = ConnexionSheet()
            records = list(reversed(self.conn.get_all_sanctions()))
            self.loaded.emit(self.conn, records)
        except Exception as exc:
            self.failed.emit(str(exc))


class SanctionSearchDialog(QDialog):
    _RENDER_CAP_DEFAULT = 50
    _SEARCH_DEBOUNCE_MS = 200

    def __init__(self, parent=None, conn=None, on_conn_ready=None):
        super().__init__(parent)
        self.setWindowTitle("Sanction History Search")
        self.resize(760, 640)
        self.setModal(True)
        self.conn = conn
        self._on_conn_ready = on_conn_ready
        self._all_records = []
        self._loaded = False
        self._render_cap = self._RENDER_CAP_DEFAULT

        root = QVBoxLayout(self)
        root.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        root.setSpacing(UI_SPACING_INNER)

        bar_row = QHBoxLayout()
        bar_row.setSpacing(UI_SPACING_INNER)
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search by Username or PlayFabID...")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self._on_text_changed)
        bar_row.addWidget(self._search_input, 1)

        self._result_label = QLabel("Loading...")
        self._result_label.setStyleSheet("color: gray; font-style: italic; font-size: 12pt; padding-right: 10px;")
        self._result_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._result_label.setMinimumWidth(80)
        bar_row.addWidget(self._result_label)
        root.addLayout(bar_row)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._refresh)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setFrameShape(QFrame.NoFrame)
        root.addWidget(self._scroll, 1)

        loading_widget = QWidget()
        loading_layout = QVBoxLayout(loading_widget)
        self._loading_label = QLabel("Loading sanction history from Google Sheets...")
        self._loading_label.setAlignment(Qt.AlignCenter)
        loading_layout.addWidget(self._loading_label)
        loading_layout.addStretch()
        self._scroll.setWidget(loading_widget)

        worker_parent = parent if parent is not None else self
        if not hasattr(worker_parent, "_sanction_history_workers"):
            worker_parent._sanction_history_workers = []
        self._worker = _SanctionHistoryWorker(conn, worker_parent)
        worker_parent._sanction_history_workers.append(self._worker)
        self._worker.loaded.connect(self._on_loaded)
        self._worker.failed.connect(self._on_load_failed)
        self._worker.finished.connect(lambda w=self._worker, p=worker_parent: p._sanction_history_workers.remove(w) if w in p._sanction_history_workers else None)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_loaded(self, conn, records):
        self.conn = conn
        self._all_records = records
        self._loaded = True
        if self._on_conn_ready:
            self._on_conn_ready(conn)
        self._refresh()

    def _on_load_failed(self, message):
        self._result_label.setText("Load failed")
        self._loading_label.setText(f"Unable to load sanctions: {message}")

    def _on_text_changed(self, *_):
        self._render_cap = self._RENDER_CAP_DEFAULT
        if self._loaded:
            self._search_timer.start(self._SEARCH_DEBOUNCE_MS)

    def _refresh(self):
        if not self._loaded:
            return
        search = self._search_input.text().strip().lower()
        filtered = [record for record in self._all_records if search in str(record.get("Player", "")).lower() or search in str(record.get("PlayFabID", "")).lower()]

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(8)
        total = len(filtered)
        displayed = filtered[:self._render_cap]
        self._result_label.setText(f"{len(displayed)} / {total}")

        for record in displayed:
            layout.addWidget(self._create_sanction_card(record))

        if total > self._render_cap:
            show_all = QPushButton(f"Show all ({total})")
            show_all.setMinimumHeight(36)
            show_all.clicked.connect(self._show_all)
            layout.addWidget(show_all)

        if not filtered:
            empty = QLabel("No sanctions found.")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("color: gray; padding: 30px;")
            layout.addWidget(empty)

        layout.addStretch()
        old_content = self._scroll.takeWidget()
        self._scroll.setWidget(content)
        if old_content:
            old_content.deleteLater()

    def _show_all(self, *_):
        self._render_cap = len(self._all_records)
        self._refresh()

    def _create_sanction_card(self, record):
        is_dark = load_theme_preference()
        bg = "#242936" if is_dark else "#ffffff"
        border = "#394253" if is_dark else "#e2e6ed"
        text = "#edf1f7" if is_dark else "#252b36"
        muted = "#929cac" if is_dark else "#788394"

        action = str(record.get("Type") or "UNKNOWN").upper()
        colors = {"BAN": "#e05252", "BANNISSEMENT": "#e05252", "KICK": "#d99a35", "EXPULSION": "#d99a35"}
        color = colors.get(action, "#568bd5")
        player = record.get("Player") or "Joueur inconnu"
        date = record.get("Date") or "Date inconnue"

        card = QFrame()
        card.setObjectName("sanctionCard")
        card.setStyleSheet(f"""
            QFrame#sanctionCard {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 11px;
            }}
            QLabel {{
                background: transparent;
                border: none;
            }}
        """)

        main = QVBoxLayout(card)
        main.setContentsMargins(14, 12, 14, 12)
        main.setSpacing(0)

        header = QPushButton()
        header.setCursor(Qt.PointingHandCursor)
        header.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                text-align: left;
                padding: 3px;
                color: {text};
            }}
            QPushButton:hover {{
                color: {color};
            }}
        """)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        title = QLabel(player)
        title.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {text};")

        badge = QLabel(action)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"background-color: {color}; color: white; border-radius: 5px; padding: 5px 9px; font-size: 10px; font-weight: bold;")

        date_label = QLabel(date)
        date_label.setStyleSheet(f"font-size: 10px; color: {muted};")

        arrow = QLabel("⌄")
        arrow.setStyleSheet(f"font-size: 17px; color: {muted};")

        header_layout.addWidget(title, 1)
        header_layout.addWidget(badge)
        header_layout.addWidget(date_label)
        header_layout.addWidget(arrow)

        header.setLayout(header_layout)
        main.addWidget(header)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet(f"background-color: {border}; border: none; max-height: 1px;")
        separator.hide()
        main.addWidget(separator)

        details = QWidget()
        details.setStyleSheet("background: transparent; border: none;")
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(4, 12, 4, 4)
        details_layout.setSpacing(10)

        fields = [
            ("PLAYFAB ID", record.get("PlayFabID")),
            ("MODÉRATEUR", record.get("Moderator")),
            ("DATE", date),
            ("RAISON", record.get("Reason"))
        ]

        for label, value in fields:
            row = QHBoxLayout()
            row.setSpacing(15)

            name = QLabel(label)
            name.setFixedWidth(105)
            name.setStyleSheet(f"font-size: 10px; font-weight: bold; color: {muted};")
            name.setTextInteractionFlags(Qt.TextSelectableByMouse)
            
            value_label = QLabel(str(value or "Non renseigné"))
            value_label.setWordWrap(True)
            value_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            value_label.setCursor(Qt.IBeamCursor)
            value_label.setStyleSheet(f"font-size: 12px; color: {text};")

            row.addWidget(name)
            row.addWidget(value_label, 1)
            details_layout.addLayout(row)

        details.hide()
        main.addWidget(details)

        def toggle_details():
            expanded = details.isHidden()
            details.setVisible(expanded)
            separator.setVisible(expanded)
            arrow.setText("⌃" if expanded else "⌄")

        header.clicked.connect(toggle_details)

        return card


class _DiscordScrapeWorker(QObject):

    progress = pyqtSignal(str)
    error    = pyqtSignal(str, str)
    warning  = pyqtSignal(str, str)
    finished = pyqtSignal()

class _ReleaseNotesFetchBridge(QObject):

    fetched = pyqtSignal(str, object)

__all__ = [name for name in globals() if not name.startswith("__")]
