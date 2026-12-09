from ui.shared import *
from ui.forms import ActionForm
from ui.dialogs import _SanctionedRowDelegate
from core.google_sheet import ConnexionSheet
from PyQt5.QtWidgets import QSizePolicy
import webbrowser

class PlayerActionDialog(QDialog):
    def __init__(self, player_id, player_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Actions for {player_name} (ID: {player_id})")
        self.resize(860, 500)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModal)
        self.player_id = player_id
        self.player_name = player_name

        root = QHBoxLayout(self)
        root.setSpacing(UI_SPACING_SECTION)
        root.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)

        actions_group = QGroupBox("Actions")
        left = QVBoxLayout(actions_group)
        left.setSpacing(UI_PAD_INNER)
        left.setContentsMargins(UI_PAD_SECTION, UI_PAD_SECTION, UI_PAD_SECTION, UI_PAD_SECTION)

        label = QLabel(
            f"<div align='center'><b>{player_name}</b>"
            f"<br/><small style='color:gray;'>{player_id}</small></div>"
        )
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignCenter)
        label.setMinimumHeight(44)
        left.addWidget(label)
        left.addSpacing(UI_PAD_INNER)

        def _action_btn(text, color, slot):
            b = QPushButton(text)
            b.setMinimumHeight(48)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            f = b.font()
            f.setPointSize(max(f.pointSize(), 10))
            f.setBold(True)
            b.setFont(f)
            b.setStyleSheet(_colored_button_qss(color))
            b.clicked.connect(slot)
            return b

        left.addWidget(_action_btn("Ban",                    UI_COLOR_BAN,   self.ban_player),          1)
        left.addWidget(_action_btn("Kick",                   UI_COLOR_KICK,  self.kick_player),         1)
        left.addWidget(_action_btn("Add a note",                   UI_COLOR_WARN,  self.note_player),         1)
        left.addWidget(_action_btn("Chivalry2Stats Profile", UI_COLOR_INFO,  self.open_player_profile), 1)
        left.addWidget(_action_btn("Copy PlayFabID",         UI_COLOR_UNBAN, self.copy_player_id),      1)

        actions_group.setFixedWidth(250)
        root.addWidget(actions_group)

        self._right_col = QVBoxLayout()
        self._right_col.setSpacing(UI_SPACING_INNER)
        self._rebuild_sanction_history()
        root.addLayout(self._right_col, 1)

        _get_sanctions_bus().sanctionsUpdated.connect(self._rebuild_sanction_history)



    def _rebuild_sanction_history(self):
        if not hasattr(self, "conn"):
            self.conn = ConnexionSheet()

        while self._right_col.count():
            item = self._right_col.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        history = self.conn.get_player_history(self.player_id) or {}
        sanctions = history.get("Sanctions", [])
        player_note = history.get("Notes", "")
        is_dark = load_theme_preference()

        text_color = "#F1F3F8" if is_dark else "#252B36"
        muted_color = "#929BAA" if is_dark else "#788394"
        card_color = "#252B36" if is_dark else "#FFFFFF"
        border_color = "#394253" if is_dark else "#E5E9F0"
        background = "#1D2230" if is_dark else "#F4F6FA"

        main_group = QGroupBox()
        main_group.setStyleSheet("QGroupBox { border: none; }")

        main_layout = QVBoxLayout(main_group)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(14)

        header_layout = QHBoxLayout()

        title = QLabel("Historique des sanctions")
        title.setStyleSheet(f"font-size: 17px; font-weight: bold; color: {text_color};")

        count = QLabel(str(len(sanctions)))
        count.setAlignment(Qt.AlignCenter)
        count.setStyleSheet(f"background: {background}; color: #8B7CF6; border: 1px solid {border_color}; border-radius: 9px; padding: 4px 10px; font-weight: bold;")

        note_button = QPushButton("!")
        note_button.setFixedSize(32, 32)
        note_button.setCursor(Qt.PointingHandCursor)
        note_button.setToolTip("Afficher la note du joueur")
        note_button.setStyleSheet("""
            QPushButton { background: #D99A35; color: white; border: none; border-radius: 16px; font-size: 16px; font-weight: bold; }
            QPushButton:hover { background: #EDB34F; }
        """)
        note_button.clicked.connect(lambda: QMessageBox.information(self, "Note du joueur", player_note or "Aucune note enregistrée."))

        header_layout.addWidget(title)
        header_layout.addWidget(count)
        header_layout.addStretch()
        header_layout.addWidget(note_button)
        main_layout.addLayout(header_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(content)
        layout.setContentsMargins(2, 2, 8, 2)
        layout.setSpacing(10)

        if sanctions:
            for record in reversed(sanctions):
                action = str(record.get("Type", "UNKNOWN")).upper()
                color = {"BAN": "#E05252", "BANNISSEMENT": "#E05252", "KICK": "#D99A35", "EXPULSION": "#D99A35"}.get(action, "#568BD5")
                player = record.get("Player") or "Joueur inconnu"
                date = record.get("Date") or "Date inconnue"

                container = QFrame()
                container.setObjectName("sanctionCard")
                container.setStyleSheet(f"QFrame#sanctionCard {{ background: {card_color}; border: 1px solid {border_color}; border-left: 4px solid {color}; border-radius: 9px; }}")

                container_layout = QVBoxLayout(container)
                container_layout.setContentsMargins(10, 9, 10, 9)
                container_layout.setSpacing(0)

                sanction_header = QPushButton(f"{player}     •     {action}     •     {date}     ▾")
                sanction_header.setCursor(Qt.PointingHandCursor)
                sanction_header.setMinimumHeight(42)
                sanction_header.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                sanction_header.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        color: {text_color};
                        border: none;
                        border-radius: 6px;
                        text-align: left;
                        padding: 8px 10px;
                        font-size: 12px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        background: {background};
                        color: {color};
                    }}
                """)

                details = QWidget()
                details.setStyleSheet("background: transparent; border: none;")

                details_layout = QVBoxLayout(details)
                details_layout.setContentsMargins(10, 12, 10, 5)
                details_layout.setSpacing(10)

                fields = [
                    ("Joueur", record.get("Player")),
                    ("PlayFabID", record.get("PlayFabID")),
                    ("Type", record.get("Type")),
                    ("Modérateur", record.get("Moderator")),
                    ("Durée", record.get("Duration")),
                    ("Date", record.get("Date")),
                    ("Raison", record.get("Reason"))
                ]

                for label, value in fields:
                    row = QHBoxLayout()
                    row.setSpacing(12)

                    name = QLabel(label.upper())
                    name.setFixedWidth(105)
                    name.setStyleSheet(f"font-size: 10px; font-weight: bold; color: {muted_color}; border: none;")

                    value_label = QLabel(str(value or "N/A"))
                    value_label.setWordWrap(True)
                    value_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
                    value_label.setCursor(Qt.IBeamCursor)
                    value_label.setStyleSheet(f"font-size: 12px; color: {text_color}; border: none;")

                    row.addWidget(name)
                    row.addWidget(value_label, 1)
                    details_layout.addLayout(row)

                details.hide()
                container_layout.addWidget(sanction_header)
                container_layout.addWidget(details)

                def toggle_details(checked=False, widget=details, button=sanction_header, title=player, status=action, date_text=date):
                    expanded = widget.isHidden()
                    widget.setVisible(expanded)
                    button.setText(f"{title}     •     {status}     •     {date_text}     {'▲' if expanded else '▼'}")

                sanction_header.clicked.connect(toggle_details)
                layout.addWidget(container)

        else:
            empty_label = QLabel("Aucune sanction enregistrée.")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setStyleSheet(f"color: {muted_color}; padding: 35px; font-size: 13px;")
            layout.addWidget(empty_label)

        layout.addStretch()
        scroll.setWidget(content)
        main_layout.addWidget(scroll)
        self._right_col.addWidget(main_group, 1)

    def copy_player_id(self):
        pyperclip.copy(self.player_id)
        QMessageBox.information(self, "PlayFabID Copied", f"Player's PlayFabID {self.player_id} copied to clipboard.")

    def ban_player(self):
        form = ActionForm("Ban", self.player_id, self.player_name, parent=self)
        form.exec_()

    def kick_player(self):
        form = ActionForm("Kick", self.player_id, self.player_name, parent=self)
        form.exec_()

    def note_player(self):
        form = ActionForm("Note", self.player_id, self.player_name, parent=self)
        form.exec_()

    def open_player_profile(self):
        """Open the player's chivalry2stats.com profile in the browser."""
        profile_url = f"https://chivalry2stats.com/player?id={self.player_id}"

        try:
            webbrowser.open(profile_url)
            print(f"[PROFILE] Opening player profile: {profile_url}")
        except Exception as e:
            QMessageBox.warning(
                self,
                "Error",
                f"Failed to open player profile:\n{str(e)}"
            )

class _PlayerListResolveWorker(QObject):
    """Off-thread parser and status resolver for the player list.

    Parses `listplayers` clipboard text into (name, pid) pairs, resolves each player's
    sanction status, and emits one row at a time so the UI fills in progressively rather
    than landing in one batch.

    Pass `text=` for a fresh capture, or `pairs=` to re-resolve statuses for an existing
    roster (used when a scrape lands and only row colours need refreshing).

    Status resolution can be precomputed externally: pass `statuses_event` + `statuses_holder`
    to have the worker wait on a parallel precompute. If it doesn't finish in time, the worker
    computes statuses itself.
    """
    entry    = pyqtSignal(str, str, str)
    finished = pyqtSignal()

    def __init__(self, text=None, pairs=None, statuses_event=None, statuses_holder=None):
        super().__init__()
        self._text  = text
        self._pairs = pairs
        self._statuses_event  = statuses_event
        self._statuses_holder = statuses_holder

    def run(self):
        try:
            if self._pairs is None:
                pairs = parse_player_list_from_clipboard(self._text or '')
            else:
                pairs = list(self._pairs)
            statuses = self._resolve_statuses()
            for name, pid in pairs:
                self.entry.emit(name, pid, statuses.get(pid.upper(), ''))

                sleep(0.005)
        except Exception as e:
            print(f"[PLAYERS] Resolve worker failed: {e}")
        finally:
            self.finished.emit()

    def _resolve_statuses(self):

        if self._statuses_event is not None and self._statuses_holder is not None:
            if self._statuses_event.wait(timeout=2.0):
                result = self._statuses_holder()
                if result is not None:
                    return result
        return _compute_all_player_statuses()

class PlayersWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Players List")
        self.resize(640, 820)

        self.game = None
        try:
            self.game = GameChivalry()
        except Exception as e:
            print(f"[PLAYERS WINDOW] Could not connect to Chivalry 2: {e}")

        self.players = []
        self.filtered_players = []

        self._active_resolve_workers = []

        self._resolve_gen = 0

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        main_layout.setSpacing(UI_SPACING_INNER)

        title = QLabel("Players List")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignLeft)
        main_layout.addWidget(title)

        refresh_btn = QPushButton("Refresh Player List")
        refresh_btn.setMinimumHeight(36)
        refresh_btn.clicked.connect(self.refresh_player_list)
        refresh_btn.setStyleSheet(_colored_button_qss(UI_ACCENT))
        main_layout.addWidget(refresh_btn)

        info_row = QHBoxLayout()
        info_row.setSpacing(UI_SPACING_INNER)
        self.server_label = QLabel("Server: -")
        self.player_count_label = QLabel("Players: 0")
        self.server_label.setStyleSheet("font-weight: 600;")
        self.player_count_label.setStyleSheet("font-weight: 600;")
        info_row.addWidget(self.server_label)
        info_row.addStretch(1)
        info_row.addWidget(self.player_count_label)
        main_layout.addLayout(info_row)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search by ID or Player Name...")
        self.search_bar.setClearButtonEnabled(True)
        self.search_bar.textChanged.connect(self.filter_players)
        main_layout.addWidget(self.search_bar)

        self.player_list = QListWidget()
        self.player_list.setItemDelegate(_SanctionedRowDelegate(self.player_list))
        main_layout.addWidget(self.player_list, 1)

        self.player_list.itemClicked.connect(self.open_player_actions)
        self.setLayout(main_layout)

        _get_sanctions_bus().sanctionsUpdated.connect(self._on_sanctions_updated)

        if self.game is not None:
            self.refresh_player_list()

    def _on_sanctions_updated(self):

        if self.players:
            pairs = [(n, p) for (n, p, _s) in self.players]
            self._start_resolve_worker(pairs=pairs)

    def refresh_player_list(self):
        self.awaiting_player_list = True

        self._statuses_event  = threading.Event()
        self._statuses_result = None
        threading.Thread(
            target=self._precompute_statuses_bg,
            name="player-status-precompute",
            daemon=True,
        ).start()

        try:
            if hasattr(self.game, 'ListPlayers'):
                self.game.ListPlayers()
            else:
                QMessageBox.warning(self, "No Game Connection", "Cannot refresh player list - Chivalry 2 not connected.\n\nPlease ensure Chivalry 2 is running.")
                self.awaiting_player_list = False
                return
        except Exception as e:
            QMessageBox.warning(self, "Game Connection Error", f"Could not refresh player list:\n{str(e)}")
            self.awaiting_player_list = False
            return

        QTimer.singleShot(100, self._parse_player_list_from_clipboard)

    def _precompute_statuses_bg(self):
        """Run the sanction-log scan and stash the result for the resolve worker to pick up."""
        try:
            self._statuses_result = _compute_all_player_statuses()
        except Exception as e:
            print(f"[PLAYERS] Status precompute failed: {e}")
            self._statuses_result = {}
        finally:
            self._statuses_event.set()

    def _parse_player_list_from_clipboard(self):
        if not getattr(self, 'awaiting_player_list', False):
            return
        try:
            text = pyperclip.paste()
        except Exception:
            text = ""
        if " - " not in (text or ""):
            return

        self._update_info_from_text(text)
        self._start_resolve_worker(text=text)
        self.awaiting_player_list = False

    def _start_resolve_worker(self, text=None, pairs=None):
        """Start a background resolve. Clears the list and fills it back in as the worker streams entries."""
        self._resolve_gen += 1
        gen = self._resolve_gen

        self.players = []
        self.filtered_players = []
        self.player_list.clear()

        if pairs is None:
            statuses_event  = getattr(self, '_statuses_event', None)
            statuses_holder = lambda: getattr(self, '_statuses_result', None)
        else:
            statuses_event  = None
            statuses_holder = None

        worker = _PlayerListResolveWorker(
            text=text,
            pairs=pairs,
            statuses_event=statuses_event,
            statuses_holder=statuses_holder,
        )
        self._active_resolve_workers.append(worker)

        worker.entry.connect(
            lambda name, pid, status, g=gen: self._on_resolve_entry(name, pid, status, g),
            Qt.QueuedConnection,
        )
        worker.finished.connect(
            lambda w=worker, g=gen: self._on_resolve_finished(w, g),
            Qt.QueuedConnection,
        )

        threading.Thread(
            target=worker.run,
            name="player-list-resolve",
            daemon=True,
        ).start()

    def _on_resolve_entry(self, name, pid, status, gen):

        if gen != self._resolve_gen:
            return
        try:
            entry = (name, pid, status)
            self.players.append(entry)
            term = self.search_bar.text().strip().lower()
            if term and term not in name.lower() and term not in pid.lower():
                return
            self.filtered_players.append(entry)
            self._append_player_item(name, pid, status)
        except RuntimeError:

            pass

    def _on_resolve_finished(self, worker, gen):
        try:
            self._active_resolve_workers.remove(worker)
        except ValueError:
            pass
        if gen != self._resolve_gen:
            return

        self._bring_to_foreground()

    def _bring_to_foreground(self):
        """Raise the admin tool above the game.

        raise_() + activateWindow() alone is unreliable when another process owns the
        foreground (Windows blocks unsolicited focus changes), so we fall back to win32.
        """
        try:
            self.raise_()
            self.activateWindow()
            parent = self.parent()
            if parent is not None:
                parent.raise_()
                parent.activateWindow()
                self.raise_()
                self.activateWindow()
        except Exception:
            pass
        try:
            hwnd = int(self.winId())
            win32gui.SetForegroundWindow(hwnd)
        except Exception as e:
            print(f"[FOCUS] Could not reclaim foreground: {e}")

    def _append_player_item(self, name, pid, status):
        item = QListWidgetItem(f"{name} - {pid}")
        if status == 'banned':
            item.setBackground(QBrush(QColor(UI_COLOR_BAN)))
            item.setForeground(QBrush(QColor('white')))
        elif status == 'kicked':
            item.setBackground(QBrush(QColor(UI_COLOR_KICK)))
            item.setForeground(QBrush(QColor('white')))
        elif status == 'cautioned':
            item.setBackground(QBrush(QColor(UI_COLOR_WARN)))
            item.setForeground(QBrush(QColor('white')))
        self.player_list.addItem(item)

    def populate_list(self):
        """Re-render the list from `self.filtered_players`. Pure UI — statuses are already attached."""
        self.player_list.clear()
        for name, pid, status in self.filtered_players:
            self._append_player_item(name, pid, status)

    def _update_info_from_text(self, text: str):

        lines = (text or "").strip().splitlines()
        server_name = "-"
        if lines:
            header = lines[0].strip()
            header_no_ip = re.sub(r"\s*(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\s*$", "", header)

            m = re.match(r"^\s*ServerName\s*-\s*(.+?)\s{2,}.*$", header_no_ip)
            if m:
                server_name = m.group(1).strip()
            else:
                if header_no_ip.lower().startswith("servername") and '-' in header_no_ip:
                    try:
                        after_dash = header_no_ip.split('-', 1)[1].strip()
                        server_name = after_dash.split('  ')[0].strip() or server_name
                    except Exception:
                        pass
                elif ' - ' in header_no_ip:
                    try:
                        server_name = header_no_ip.split(' - ', 1)[1].split('  ')[0].strip() or server_name
                    except Exception:
                        pass
            server_name = re.sub(r"\s*(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\s*$", "", server_name)

        data_lines = lines[2:] if len(lines) >= 3 else []
        player_rows = [ln for ln in data_lines if " - " in ln]
        count = len(player_rows)
        self.server_label.setText(f"Server: {server_name}")
        self.player_count_label.setText(f"Players: {count}")

    def filter_players(self, text):

        term = text.strip().lower()
        if term:
            self.filtered_players = [
                (name, pid, status) for (name, pid, status) in self.players
                if term in name.lower() or term in pid.lower()
            ]
        else:
            self.filtered_players = list(self.players)
        self.populate_list()

    def open_player_actions(self, item):
        text = item.text()
        if " - " not in text:
            return
        name, pid = text.split(" - ", 1)
        dialog = PlayerActionDialog(pid, name, parent=self)
        dialog.exec_()

class FirstToScoreboardWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Match Arbitration (First To)")
        self.resize(1100, 700)
        self.setSizeGripEnabled(True)

        self.game = None
        self.chivalry_connected = False
        self.p1_score = 0
        self.p2_score = 0

        main = QVBoxLayout(self)
        main.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        main.setSpacing(UI_SPACING_SECTION)

        ttl = QLabel("Match Arbitration (First To)")
        ttl.setFont(QFont("Segoe UI", 18, QFont.Bold))
        ttl.setAlignment(Qt.AlignCenter)
        main.addWidget(ttl)

        settings = QGroupBox("Match Settings")
        settings_l = QFormLayout()
        settings_l.setLabelAlignment(Qt.AlignRight)
        settings_l.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        settings_l.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        settings_l.setHorizontalSpacing(UI_SPACING_INNER)
        settings_l.setVerticalSpacing(UI_PAD_TIGHT)

        self.rounds_input = QLineEdit()
        self.rounds_input.setPlaceholderText("e.g. 5")
        self.rounds_input.setValidator(QIntValidator(1, 999, self))
        settings_l.addRow("Rounds to win:", self.rounds_input)

        self.start_msg_input = QLineEdit()
        self.start_msg_input.setPlaceholderText("e.g. Duel starting now!")
        settings_l.addRow("Start message:", self.start_msg_input)

        self.win_msg_input = QLineEdit()
        self.win_msg_input.setPlaceholderText("e.g. Congratulations to the winner! And GG to the both of you.")
        settings_l.addRow("End message:", self.win_msg_input)

        settings.setLayout(settings_l)
        settings.layout().setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        main.addWidget(settings)

        broadcast = QGroupBox("Broadcast")
        b_l = QVBoxLayout()
        b_l.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        b_l.setSpacing(UI_PAD_INNER)

        notification_row = QHBoxLayout()

        self.ft_discord_notification = QCheckBox("Broadcast match results to Discord")
        self.ft_discord_notification.setChecked(False)

        tag_row = QHBoxLayout()
        tag_row.setSpacing(UI_PAD_TIGHT)
        tag_row.addWidget(QLabel("Tag prefix (optional):"))
        self.broadcast_tag_input = QLineEdit()
        self.broadcast_tag_input.setPlaceholderText("Tournament")
        tag_row.addWidget(_make_tip_badge("Brackets are added automatically"), 0, Qt.AlignRight)
        tag_row.addWidget(self.broadcast_tag_input, 1)
        b_l.addLayout(tag_row)

        self.announce_start_btn = QPushButton("Announce the start of the match")
        self.announce_start_btn.setMinimumHeight(38)
        self.announce_start_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.announce_start_btn.setStyleSheet(_colored_button_qss(UI_ACCENT))
        self.announce_start_btn.clicked.connect(self.announce_start)
        b_l.addWidget(self.announce_start_btn)

        notification_row.addWidget(self.ft_discord_notification)
        notification_row.setAlignment(Qt.AlignCenter)
        b_l.addLayout(notification_row)

        broadcast.setLayout(b_l)
        main.addWidget(broadcast)

        players_grid = QGridLayout()
        players_grid.setColumnStretch(0, 1)
        players_grid.setColumnStretch(1, 1)
        players_grid.setHorizontalSpacing(UI_SPACING_SECTION)

        def build_player(label_text: str):
            box = QGroupBox(label_text)
            v = QVBoxLayout()
            v.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
            v.setSpacing(UI_PAD_INNER)
            name_row = QHBoxLayout()
            name_row.setSpacing(UI_PAD_TIGHT)
            name_row.addWidget(QLabel("Name:"))
            name_edit = QLineEdit()
            name_edit.setPlaceholderText(label_text)
            name_row.addWidget(name_edit, 1)
            v.addLayout(name_row)

            btn_row = QHBoxLayout()
            btn_row.setSpacing(UI_PAD_TIGHT)
            add = QPushButton("Add 1 Point"); add.setMinimumHeight(38)
            add.setStyleSheet(_colored_button_qss(UI_COLOR_UNBAN))
            rem = QPushButton("Remove 1 Point"); rem.setMinimumHeight(38)
            btn_row.addWidget(add); btn_row.addWidget(rem)
            v.addLayout(btn_row)

            box.setLayout(v)
            return box, name_edit, add, rem

        p1_box, self.player1_input, self.add_p1_btn, self.remove_p1_btn = build_player("Player 1")
        p2_box, self.player2_input, self.add_p2_btn, self.remove_p2_btn = build_player("Player 2")
        self.player1_input.textChanged.connect(self.update_scoreboard_label)
        self.player2_input.textChanged.connect(self.update_scoreboard_label)
        self.add_p1_btn.clicked.connect(lambda: self.adjust_score(1, +1))
        self.remove_p1_btn.clicked.connect(lambda: self.adjust_score(1, -1))
        self.add_p2_btn.clicked.connect(lambda: self.adjust_score(2, +1))
        self.remove_p2_btn.clicked.connect(lambda: self.adjust_score(2, -1))

        players_grid.addWidget(p1_box, 0, 0)
        players_grid.addWidget(p2_box, 0, 1)
        main.addLayout(players_grid)

        self.scoreboard_label = QLabel()
        self.scoreboard_label.setAlignment(Qt.AlignCenter)
        self.scoreboard_label.setFont(QFont("Segoe UI", 64, QFont.DemiBold))
        self.scoreboard_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main.addWidget(self.scoreboard_label, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(UI_SPACING_INNER)
        self.reset_score_btn = QPushButton("Reset score")
        self.reset_score_btn.setMinimumHeight(36)
        self.reset_score_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.reset_score_btn.clicked.connect(self.reset_score)
        self.reset_board_btn = QPushButton("Reset board")
        self.reset_board_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.reset_board_btn.setMinimumHeight(36)
        self.reset_board_btn.clicked.connect(self.reset_board)
        bottom.addWidget(self.reset_score_btn)
        bottom.addWidget(self.reset_board_btn)
        main.addLayout(bottom)

        self.update_scoreboard_label()
        self.center_on_screen()

    def center_on_screen(self):
        try:
            screen = self.screen() or QApplication.primaryScreen()
            if not screen:
                return
            avail = screen.availableGeometry()
            frame = self.frameGeometry()
            frame.moveCenter(avail.center())
            self.move(frame.topLeft())
        except Exception as e:
            print(f"[UI] Centering failed: {e}")

    def parse_rounds_to_win(self) -> int:
        txt = (self.rounds_input.text() or "").strip()
        try:
            return int(txt) if txt else 0
        except Exception:
            return 0

    def display_name(self, raw: str, fallback: str) -> str:
        t = (raw or "").strip()
        return t if t else fallback

    def update_scoreboard_label(self):
        p1 = self.display_name(self.player1_input.text(), "Player 1")
        p2 = self.display_name(self.player2_input.text(), "Player 2")
        self.scoreboard_label.setText(f"{p1} : {self.p1_score} – {self.p2_score} : {p2}")

    def announce_start(self):
        msg = (self.start_msg_input.text() or "").strip()
        if not msg:
            QMessageBox.warning(self, "No Message", "Please enter a start announcement message first.")
            return
        self._send_server_message(msg)

    def _send_server_message(self, msg: str):
        msg = self._format_with_tag((msg or "").strip())
        if not msg:
            return
        if not self._ensure_game():
            QMessageBox.warning(self, "Not Connected", "Cannot send message. Chivalry 2 is not connected.")
            return
        try:
            self.game.ServerSay(msg)
        except Exception as e:
            QMessageBox.warning(self, "Game Error", f"Failed to broadcast message to game:\n{str(e)}")

    def adjust_score(self, player: int, delta: int):
        if player == 1:
            self.p1_score = max(0, self.p1_score + delta)
        else:
            self.p2_score = max(0, self.p2_score + delta)

        p1 = self.display_name(self.player1_input.text(), "Player 1")
        p2 = self.display_name(self.player2_input.text(), "Player 2")
        self._send_server_message(f"{p1} : {self.p1_score} - {self.p2_score} : {p2}")

        self.update_scoreboard_label()
        self._check_for_winner()

    def _check_for_winner(self):
        rounds = self.parse_rounds_to_win()
        if rounds <= 0:
            return
        winner = None
        if self.p1_score >= rounds:
            winner = 1
        elif self.p2_score >= rounds:
            winner = 2
        if winner is None:
            return

        result = f"{self.display_name(self.player1_input.text(), "")} wins {self.p1_score} to {self.p2_score}"  if winner == 1 else f"{self.display_name(self.player2_input.text(), "")} wins {self.p2_score} to {self.p1_score}"

        discord_result = ""
        discord_result = result
        discord_result += f" against {self.display_name(self.player2_input.text(), "")}." if winner == 1 else f" against {self.display_name(self.player1_input.text(), "")}."
        result += "."

        win_msg = (self.win_msg_input.text() or "").strip()
        self._send_server_message(result)
        if win_msg:
            self._send_server_message(win_msg)

        if self.ft_discord_notification.isChecked():
            wehbooks.MessageForAdmin("N/A", "N/A", discord_result, None, "ft")

        self.add_p1_btn.setEnabled(False)
        self.add_p2_btn.setEnabled(False)

    def reset_score(self):
        self.p1_score = 0
        self.p2_score = 0
        self.add_p1_btn.setEnabled(True)
        self.add_p2_btn.setEnabled(True)
        self.update_scoreboard_label()

    def reset_board(self):
        self.rounds_input.clear()
        self.player1_input.clear()
        self.player2_input.clear()
        self.start_msg_input.clear()
        self.win_msg_input.clear()
        self.reset_score()

    def _format_with_tag(self, msg: str) -> str:
        tag = (self.broadcast_tag_input.text() or "").strip()
        if tag:
            t = tag.strip()
            if not (t.startswith("[") and t.endswith("]")):
                t = f"[{t}]"
            return f"{t} {msg}"
        return msg

    def _ensure_game(self) -> bool:
        if self.game:
            return True
        try:
            if check_chivalry_window():
                self.game = GameChivalry()
                self.chivalry_connected = True
                return True
        except Exception:
            pass
        return False

class RandomPickDialog(QDialog):
    """Dialog for randomly picking one weapon and one player from cached lists.

    Weapons carry a 1H/2H attribute and per-row exclude flags; players carry per-row
    exclude flags. Global filters can restrict the weapon pool to one-handed or
    two-handed only. The result is announced via ServerSay on demand.
    """

    WEAPONS_CATALOG = (
        ("Battle Axe", "2H"),
        ("Dane", "2H"),
        ("Executioners Axe", "2H"),
        ("Glaive", "2H"),
        ("Greatsword", "2H"),
        ("Halberd", "2H"),
        ("Heavy Mace", "2H"),
        ("Longsword", "2H"),
        ("Maul", "2H"),
        ("Messer", "2H"),
        ("Poleaxe", "2H"),
        ("Polehammer", "2H"),
        ("Shovel", "2H"),
        ("Sledgehammer", "2H"),
        ("Spear", "2H"),
        ("Two-Handed Hammer", "2H"),
        ("War Axe", "2H"),
        ("War Club", "2H"),
        ("Highland sword", "2H"),
        ("Goadendag", "2H"),
        ("Quarterstaff", "2H"),
        ("Katar", "2H"),
        ("Axe", "1H"),
        ("Warhammer", "1H"),
        ("Pickaxe", "1H"),
        ("Short sword", "1H"),
        ("Rapier", "1H"),
        ("One handed spear", "1H"),
        ("Hatchet", "1H"),
        ("Knife", "1H"),
        ("Sword", "1H"),
        ("Falchion", "1H"),
        ("Dagger", "1H"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Random Pick")
        self.resize(820, 620)
        self.setSizeGripEnabled(True)

        self._suspend_persist = True

        self._player_excludes = {}

        self._active_resolve_workers = []
        self._resolve_gen = 0
        self._awaiting_player_list = False

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        main_layout.setSpacing(UI_SPACING_SECTION)

        title_label = QLabel("Random Pick")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        main_layout.addWidget(title_label)

        tables_row = QHBoxLayout()
        tables_row.setSpacing(UI_SPACING_SECTION)
        tables_row.addWidget(self._build_weapons_group(), 1)
        tables_row.addWidget(self._build_players_group(), 1)
        main_layout.addLayout(tables_row)

        filters_group = QGroupBox("Weapon Filters")
        filters_layout = QHBoxLayout()
        filters_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        filters_layout.setSpacing(UI_SPACING_SECTION)

        self.one_handed_only_cb = QCheckBox("One-handed only")
        self.two_handed_only_cb = QCheckBox("Two-handed only")
        self.one_handed_only_cb.toggled.connect(self._on_one_handed_toggled)
        self.two_handed_only_cb.toggled.connect(self._on_two_handed_toggled)

        filters_layout.addWidget(self.one_handed_only_cb)
        filters_layout.addWidget(self.two_handed_only_cb)
        filters_layout.addStretch(1)
        filters_group.setLayout(filters_layout)
        main_layout.addWidget(filters_group)

        self.result_label = QLabel("No pick yet.")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setWordWrap(True)
        self.result_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.result_label.setMinimumHeight(48)
        main_layout.addWidget(self.result_label)

        action_row = QHBoxLayout()
        action_row.setSpacing(UI_SPACING_INNER)

        self.pick_button = QPushButton("Assign weapon (1 Player)")
        self.pick_button.setMinimumHeight(38)
        self.pick_button.setStyleSheet(_colored_button_qss(UI_ACCENT))
        self.pick_button.clicked.connect(self._do_pick_single)

        self.pick_pair_button = QPushButton("Assign weapons (2 Players)")
        self.pick_pair_button.setMinimumHeight(38)
        self.pick_pair_button.setStyleSheet(_colored_button_qss(UI_COLOR_INFO))
        self.pick_pair_button.clicked.connect(self._do_pick_pair)

        self.close_button = QPushButton("Close")
        self.close_button.setMinimumHeight(38)
        self.close_button.clicked.connect(self.accept)

        for btn in (self.pick_button, self.pick_pair_button, self.close_button):
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        action_row.addWidget(self.pick_button, 1)
        action_row.addWidget(self.pick_pair_button, 1)
        action_row.addWidget(self.close_button, 1)
        main_layout.addLayout(action_row)

        self._load_persisted_state()
        self._suspend_persist = False

        self._apply_table_selection_theme(load_theme_preference())
        _theme_bus.theme_changed.connect(self._apply_table_selection_theme)
        self.finished.connect(self._disconnect_theme_bus)

        QTimer.singleShot(0, self._initial_player_fetch)

    def _apply_table_selection_theme(self, is_dark: bool):
        if is_dark:
            sel_bg = "#454545"
            sel_fg = "#ececec"
        else:
            sel_bg = "#e3e8f0"
            sel_fg = "#2c2f33"
        qss = (
            "QTableWidget::item:selected {"
            f" background-color: {sel_bg}; color: {sel_fg};"
            "}"
            "QTableWidget::item:selected:!active {"
            f" background-color: {sel_bg}; color: {sel_fg};"
            "}"
        )
        if hasattr(self, "weapons_table"):
            self.weapons_table.setStyleSheet(qss)
        if hasattr(self, "players_table"):
            self.players_table.setStyleSheet(qss)

    def _disconnect_theme_bus(self):
        try:
            _theme_bus.theme_changed.disconnect(self._apply_table_selection_theme)
        except Exception:
            pass

    def _build_weapons_group(self) -> QGroupBox:
        group = QGroupBox("Weapons")
        v = QVBoxLayout()
        v.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        v.setSpacing(UI_PAD_INNER)

        self.weapons_table = QTableWidget(0, 3)
        self.weapons_table.setHorizontalHeaderLabels(["Weapon Name", "Hand", "Exclude"])
        self.weapons_table.verticalHeader().setVisible(False)
        self.weapons_table.verticalHeader().setDefaultSectionSize(44)
        self.weapons_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.weapons_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        header = self.weapons_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        self.weapons_table.setColumnWidth(1, 80)
        self.weapons_table.setColumnWidth(2, 70)

        for name, hand in self.WEAPONS_CATALOG:
            self._add_weapon_row(name, hand, False)

        v.addWidget(self.weapons_table, 1)

        group.setLayout(v)
        return group

    def _build_players_group(self) -> QGroupBox:
        group = QGroupBox("Players")
        v = QVBoxLayout()
        v.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        v.setSpacing(UI_PAD_INNER)

        self.players_table = QTableWidget(0, 2)
        self.players_table.setHorizontalHeaderLabels(["Username", "Exclude"])
        self.players_table.verticalHeader().setVisible(False)
        self.players_table.verticalHeader().setDefaultSectionSize(44)
        self.players_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.players_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        header = self.players_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        self.players_table.setColumnWidth(1, 70)
        v.addWidget(self.players_table, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(UI_PAD_TIGHT)
        self.refresh_players_btn = QPushButton("Refresh Players")
        self.refresh_players_btn.clicked.connect(self.refresh_player_list)
        btn_row.addWidget(self.refresh_players_btn)
        btn_row.addStretch(1)
        v.addLayout(btn_row)

        group.setLayout(v)
        return group

    def _add_weapon_row(self, name: str, hand: str, exclude: bool):
        table = self.weapons_table
        row = table.rowCount()
        table.insertRow(row)

        name_item = QTableWidgetItem(name)
        name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
        table.setItem(row, 0, name_item)

        hand_item = QTableWidgetItem(hand)
        hand_item.setTextAlignment(Qt.AlignCenter)
        hand_item.setFlags(hand_item.flags() & ~Qt.ItemIsEditable)
        table.setItem(row, 1, hand_item)

        cb_widget, cb = self._make_centered_checkbox(exclude)
        cb.toggled.connect(lambda _v: self._persist_weapons())
        table.setCellWidget(row, 2, cb_widget)

    def _add_player_row(self, name: str, pid: str, exclude: bool):
        table = self.players_table
        row = table.rowCount()
        table.insertRow(row)

        name_item = QTableWidgetItem(name)
        name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)

        name_item.setData(Qt.UserRole, pid or "")
        table.setItem(row, 0, name_item)

        cb_widget, cb = self._make_centered_checkbox(exclude)
        cb.toggled.connect(lambda checked, p=pid: self._on_player_exclude_toggled(p, checked))
        table.setCellWidget(row, 1, cb_widget)

    @staticmethod
    def _make_centered_checkbox(checked: bool):
        wrapper = QWidget()
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignCenter)
        cb = QCheckBox()
        cb.setChecked(checked)
        cb.setStyleSheet("QCheckBox { spacing: 0px; margin: 0px; padding: 2px; } QCheckBox::indicator { width: 16px; height: 16px; }")
        cb.setFixedSize(20, 20)
        layout.addWidget(cb)
        return wrapper, cb

    def _checkbox_at(self, table: QTableWidget, row: int, col: int) -> QCheckBox:
        wrapper = table.cellWidget(row, col)
        if wrapper is None:
            return None
        return wrapper.findChild(QCheckBox)

    def _on_one_handed_toggled(self, checked: bool):
        if checked and self.two_handed_only_cb.isChecked():
            self.two_handed_only_cb.blockSignals(True)
            self.two_handed_only_cb.setChecked(False)
            self.two_handed_only_cb.blockSignals(False)
        self._persist_filters()

    def _on_two_handed_toggled(self, checked: bool):
        if checked and self.one_handed_only_cb.isChecked():
            self.one_handed_only_cb.blockSignals(True)
            self.one_handed_only_cb.setChecked(False)
            self.one_handed_only_cb.blockSignals(False)
        self._persist_filters()

    def _on_player_exclude_toggled(self, pid: str, checked: bool):
        if pid:
            self._player_excludes[pid.upper()] = checked

    def _initial_player_fetch(self):
        parent = self.parent()
        game = getattr(parent, 'game', None)
        connected = bool(getattr(parent, 'chivalry_connected', False))
        if not connected or game is None or not hasattr(game, 'ListPlayers'):
            QMessageBox.warning(
                self,
                "Chivalry 2 Not Found",
                "Cannot refresh player list - Chivalry 2 window cannot be found.\n\nPlease ensure Chivalry 2 is running, then use the Refresh Players button."
            )
            return
        self.refresh_player_list()

    def refresh_player_list(self):
        parent = self.parent()
        game = getattr(parent, 'game', None)
        connected = bool(getattr(parent, 'chivalry_connected', False))

        if not connected or game is None or not hasattr(game, 'ListPlayers'):
            QMessageBox.warning(
                self,
                "Chivalry 2 Not Found",
                "Cannot refresh player list - Chivalry 2 window cannot be found.\n\nPlease ensure Chivalry 2 is running."
            )
            return

        self._awaiting_player_list = True

        self._statuses_event = threading.Event()
        self._statuses_result = None
        threading.Thread(
            target=self._precompute_statuses_bg,
            name="random-pick-status-precompute",
            daemon=True,
        ).start()

        try:
            game.ListPlayers()
        except Exception as e:
            QMessageBox.warning(self, "Game Connection Error", f"Could not refresh player list:\n{str(e)}")
            self._awaiting_player_list = False
            return

        QTimer.singleShot(100, self._parse_player_list_from_clipboard)

    def _precompute_statuses_bg(self):
        try:
            self._statuses_result = _compute_all_player_statuses()
        except Exception as e:
            print(f"[RANDOM PICK] Status precompute failed: {e}")
            self._statuses_result = {}
        finally:
            self._statuses_event.set()

    def _parse_player_list_from_clipboard(self):
        if not getattr(self, '_awaiting_player_list', False):
            return
        try:
            text = pyperclip.paste()
        except Exception:
            text = ""
        if " - " not in (text or ""):
            return
        self._start_resolve_worker(text=text)
        self._awaiting_player_list = False

    def _start_resolve_worker(self, text=None, pairs=None):
        self._resolve_gen += 1
        gen = self._resolve_gen

        self.players_table.setRowCount(0)

        statuses_event = getattr(self, '_statuses_event', None)
        statuses_holder = lambda: getattr(self, '_statuses_result', None)

        worker = _PlayerListResolveWorker(
            text=text,
            pairs=pairs,
            statuses_event=statuses_event,
            statuses_holder=statuses_holder,
        )
        self._active_resolve_workers.append(worker)

        worker.entry.connect(
            lambda name, pid, status, g=gen: self._on_resolve_entry(name, pid, status, g),
            Qt.QueuedConnection,
        )
        worker.finished.connect(
            lambda w=worker, g=gen: self._on_resolve_finished(w, g),
            Qt.QueuedConnection,
        )
        threading.Thread(
            target=worker.run,
            name="random-pick-player-resolve",
            daemon=True,
        ).start()

    def _on_resolve_entry(self, name, pid, _status, gen):
        if gen != self._resolve_gen:
            return
        try:
            excluded = bool(self._player_excludes.get((pid or '').upper(), False))
            self._add_player_row(name, pid, excluded)
        except RuntimeError:

            pass

    def _on_resolve_finished(self, worker, gen):
        try:
            self._active_resolve_workers.remove(worker)
        except ValueError:
            pass
        if gen != self._resolve_gen:
            return

        self._bring_to_foreground()

    def _bring_to_foreground(self):
        try:
            self.raise_()
            self.activateWindow()
            parent = self.parent()
            if parent is not None:
                parent.raise_()
                parent.activateWindow()
                self.raise_()
                self.activateWindow()
        except Exception:
            pass
        try:
            hwnd = int(self.winId())
            win32gui.SetForegroundWindow(hwnd)
        except Exception as e:
            print(f"[FOCUS] Could not reclaim foreground: {e}")

    def _collect_weapons(self) -> list:
        out = []
        for row in range(self.weapons_table.rowCount()):
            name_item = self.weapons_table.item(row, 0)
            name = name_item.text().strip() if name_item else ""
            hand_item = self.weapons_table.item(row, 1)
            hand = hand_item.text() if hand_item is not None else "1H"
            cb = self._checkbox_at(self.weapons_table, row, 2)
            exclude = cb.isChecked() if cb is not None else False
            out.append({"name": name, "hand": hand, "exclude": exclude})
        return out

    def _collect_players(self) -> list:
        out = []
        for row in range(self.players_table.rowCount()):
            name_item = self.players_table.item(row, 0)
            name = name_item.text().strip() if name_item else ""
            cb = self._checkbox_at(self.players_table, row, 1)
            exclude = cb.isChecked() if cb is not None else False
            out.append({"name": name, "exclude": exclude})
        return out

    def _selected_player(self) -> dict:
        selected_rows = self.players_table.selectionModel().selectedRows()
        if not selected_rows:
            return None
        row = selected_rows[0].row()
        name_item = self.players_table.item(row, 0)
        name = name_item.text().strip() if name_item else ""
        if not name:
            return None
        return {"name": name, "exclude": False}

    def _eligible_weapons(self) -> list:
        one_only = self.one_handed_only_cb.isChecked()
        two_only = self.two_handed_only_cb.isChecked()
        out = []
        for w in self._collect_weapons():
            if not w["name"] or w["exclude"]:
                continue
            if one_only and w["hand"] != "1H":
                continue
            if two_only and w["hand"] != "2H":
                continue
            out.append(w)
        return out

    def _eligible_players(self) -> list:
        return [p for p in self._collect_players() if p["name"] and not p["exclude"]]

    def _do_pick_single(self):
        weapons = self._eligible_weapons()
        if not weapons:
            QMessageBox.warning(self, "No Weapons", "No eligible weapons available with current filters/exclusions.")
            return

        player = self._selected_player()
        if player is None:
            players = self._eligible_players()
            if not players:
                QMessageBox.warning(self, "No Players", "No eligible players available with current exclusions.")
                return
            player = random.choice(players)

        weapon = random.choice(weapons)
        message = f"{player['name']} got assigned to {weapon['name']} !"

        self.result_label.setText(message)
        self._send_serversay([message])

    def _do_pick_pair(self):
        weapons = self._eligible_weapons()
        players = self._eligible_players()

        if len(players) < 2:
            QMessageBox.warning(
                self, "Not Enough Players",
                "Need at least 2 eligible players to pick a pair."
            )
            return
        if len(weapons) < 2:
            QMessageBox.warning(
                self, "Not Enough Weapons",
                "Need at least 2 eligible weapons (with current filters/exclusions) to pick a pair."
            )
            return

        chosen_players = random.sample(players, 2)
        chosen_weapons = random.sample(weapons, 2)

        messages = [
            f"{chosen_players[i]['name']} got assigned to {chosen_weapons[i]['name']} !"
            for i in range(2)
        ]

        self.result_label.setText(" | ".join(messages))
        self._send_serversay(messages)

    def _send_serversay(self, messages: list):
        parent = self.parent()
        game = getattr(parent, 'game', None)
        connected = bool(getattr(parent, 'chivalry_connected', False))

        if not connected or game is None or not hasattr(game, 'ServerSay'):
            QMessageBox.warning(
                self,
                "Not Connected",
                "Result picked, but cannot announce - Chivalry 2 is not connected.\n\nPlease ensure Chivalry 2 is running."
            )
            return

        for msg in messages:
            try:
                game.ServerSay(msg)
            except Exception as e:
                QMessageBox.warning(self, "Game Error", f"Failed to send message to game:\n{str(e)}")
                return

    def _persist_weapons(self):
        if self._suspend_persist:
            return
        payload = {w["name"]: w["exclude"] for w in self._collect_weapons() if w["name"]}
        try:
            set_persisted_value('random_pick_weapons', json.dumps(payload, ensure_ascii=False))
        except Exception:
            pass

    def _persist_filters(self):
        if self._suspend_persist:
            return
        payload = {
            "one_handed_only": self.one_handed_only_cb.isChecked(),
            "two_handed_only": self.two_handed_only_cb.isChecked(),
        }
        try:
            set_persisted_value('random_pick_filters', json.dumps(payload))
        except Exception:
            pass

    def _load_persisted_state(self):
        try:
            weapons_raw = get_persisted_value('random_pick_weapons', '')
            weapons_excludes = json.loads(weapons_raw) if weapons_raw else {}
        except Exception:
            weapons_excludes = {}
        if isinstance(weapons_excludes, dict):
            for row in range(self.weapons_table.rowCount()):
                name_item = self.weapons_table.item(row, 0)
                name = name_item.text() if name_item else ""
                if not bool(weapons_excludes.get(name, False)):
                    continue
                cb = self._checkbox_at(self.weapons_table, row, 2)
                if cb is not None:
                    cb.setChecked(True)

        try:
            filters_raw = get_persisted_value('random_pick_filters', '')
            filters = json.loads(filters_raw) if filters_raw else {}
        except Exception:
            filters = {}
        if isinstance(filters, dict):
            self.one_handed_only_cb.blockSignals(True)
            self.two_handed_only_cb.blockSignals(True)
            self.one_handed_only_cb.setChecked(bool(filters.get("one_handed_only", False)))
            self.two_handed_only_cb.setChecked(bool(filters.get("two_handed_only", False)))
            self.one_handed_only_cb.blockSignals(False)
            self.two_handed_only_cb.blockSignals(False)

__all__ = [name for name in globals() if not name.startswith("__")]
