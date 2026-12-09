from datetime import datetime
from ui.shared import *
from core.guiServer import Chivalry
from core.google_sheet import ConnexionSheet
class ChivalryWaitingDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Waiting for Chivalry 2")
        self.setFixedSize(520, 360)

        layout = QVBoxLayout()
        layout.setSpacing(UI_SPACING_INNER)
        layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)

        title = QLabel("Waiting for Chivalry 2")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        instructions = QLabel(
            "Please launch your Chivalry 2 game.\n"
            "The admin tool will automatically continue once the game is detected."
        )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(instructions)

        layout.addSpacing(UI_PAD_TIGHT)

        self.status_label = QLabel("Searching for Chivalry 2 window...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setMinimumHeight(22)
        self.progress_bar.setTextVisible(False)
        layout.addWidget(self.progress_bar)

        layout.addSpacing(UI_PAD_TIGHT)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(UI_SPACING_INNER)

        self.theme_button = QPushButton("Dark Mode")
        self.theme_button.clicked.connect(self.toggle_theme)
        self.theme_button.setMinimumHeight(34)
        button_layout.addWidget(self.theme_button)

        skip_button = QPushButton("Skip Waiting (Continue Anyway)")
        skip_button.clicked.connect(self.accept)
        skip_button.setMinimumHeight(34)
        button_layout.addWidget(skip_button, 1)

        layout.addLayout(button_layout)

        launch_layout = QHBoxLayout()
        launch_layout.setSpacing(UI_SPACING_INNER)

        steam_button = QPushButton("Launch via Steam")
        steam_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("steam://rungameid/1824220")))
        steam_button.setMinimumHeight(34)
        launch_layout.addWidget(steam_button)

        epic_button = QPushButton("Launch via Epic Games")
        epic_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("com.epicgames.launcher://apps/bd46d4ce259349e5bd8b3ded20274737%3A4c4a6c0767304c9d830f3f36f2b29018%3APeppermint?action=launch&silent=true")))
        epic_button.setMinimumHeight(34)
        launch_layout.addWidget(epic_button)

        xbox_button = QPushButton("Launch via Xbox")
        xbox_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("msxbox://game/?productId=9N7CJX93ZGWN")))
        xbox_button.setMinimumHeight(34)
        launch_layout.addWidget(xbox_button)

        layout.addLayout(launch_layout)

        self.setLayout(layout)

        layout.activate()
        self.adjustSize()

        self.timer = QTimer()
        self.timer.timeout.connect(self.check_window)
        self.timer.start(1000)

        self.update_theme_button()

        _warm_log_cache_async()

    def closeEvent(self, event):
        self.timer.stop()
        event.ignore()
        self.reject()

    def reject(self):
        self.timer.stop()
        super().reject()

    def toggle_theme(self):
        """Toggle between dark and light theme."""
        app = QApplication.instance()
        current_is_dark = load_theme_preference()
        new_is_dark = not current_is_dark

        if new_is_dark:
            apply_dark_theme(app)
        else:
            apply_light_theme(app)

        save_theme_preference(new_is_dark)
        self.update_theme_button()

        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def update_theme_button(self):
        """Update the theme toggle button's label to reflect the current theme."""
        is_dark = load_theme_preference()
        if is_dark:
            self.theme_button.setText("Light Mode")
        else:
            self.theme_button.setText("Dark Mode")

    def check_window(self):

        if check_chivalry_window():
            self.status_label.setText("Chivalry 2 window Detected.")
            self.status_label.setStyleSheet(f"font-weight: bold; color: {UI_STATUS_OK};")
            self.timer.stop()
            QTimer.singleShot(1500, self.accept)
        else:
            self.status_label.setText(f"Searching for Chivalry 2 window...")

class ActionForm(QDialog):

    _notify_in_game_last = True

    @staticmethod
    def _remember_notify_in_game(checked: bool) -> None:
        ActionForm._notify_in_game_last = bool(checked)

    def __init__(self, action_name, player_id, player_name, parent=None):
        super().__init__(parent)
        if action_name.lower() == "note":
            self.setWindowTitle(f"Add a note to Player")
        else:
            self.setWindowTitle(f"{action_name} Player")
        self.resize(480, 420)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModal)

        self.game = None
        try:
            self.game = GameChivalry()
        except Exception as e:
            print(f"[ACTION FORM] Could not connect to Chivalry 2: {e}")

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        main_layout.setSpacing(UI_SPACING_SECTION)

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        form_layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form_layout.setHorizontalSpacing(UI_SPACING_INNER)
        form_layout.setVerticalSpacing(UI_PAD_TIGHT)
        self.player_id_input = QLineEdit(player_id)
        self.player_id_input.setReadOnly(True)
        self.player_name = QLineEdit(player_name)
        self.player_name.setReadOnly(True)
        form_layout.addRow("Player ID:", self.player_id_input)
        form_layout.addRow("Player Name:", self.player_name)
        default_reason_key = 'last_ban_reason' if action_name.lower() == 'ban' else 'last_kick_reason'
        self.reason_input = QLineEdit(get_persisted_value(default_reason_key, ""))
        self.reason_input.setPlaceholderText("Describe the reason for this action")
        form_layout.addRow("Reason:", self.reason_input)

        if action_name.lower() == "ban":
            self.time_input = QLineEdit(get_persisted_value('last_ban_duration', ""))
            self.time_input.setPlaceholderText("Duration in hours")
            form_layout.addRow("Time (hours):", self.time_input)
        else:
            self.time_input = None

        main_layout.addLayout(form_layout)

        if action_name.lower() == "ban":
            quick_preset_group = QGroupBox("Quick Presets")
            quick_preset_layout = QHBoxLayout()
            quick_preset_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_TIGHT, UI_PAD_SECTION, UI_PAD_TIGHT)
            quick_preset_layout.setSpacing(UI_SPACING_INNER)

            btn_ffa_24h = QPushButton("FFA 24h")
            btn_ffa_24h.clicked.connect(self.apply_ffa_24h_preset)
            btn_ffa_24h.setStyleSheet(_colored_button_qss(UI_COLOR_INFO))
            quick_preset_layout.addWidget(btn_ffa_24h)

            btn_ffa_perma = QPushButton("FFA Permaban")
            btn_ffa_perma.clicked.connect(self.apply_ffa_perma_preset)
            btn_ffa_perma.setStyleSheet(_colored_button_qss('#e67e22'))
            quick_preset_layout.addWidget(btn_ffa_perma)

            btn_cheating = QPushButton("Cheating")
            btn_cheating.clicked.connect(self.apply_cheating_preset)
            btn_cheating.setStyleSheet(_colored_button_qss(UI_COLOR_BAN))
            quick_preset_layout.addWidget(btn_cheating)

            quick_preset_group.setLayout(quick_preset_layout)
            main_layout.addWidget(quick_preset_group)

        preset_group = QGroupBox("Reason Presets")
        preset_layout = QVBoxLayout()
        preset_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_TIGHT, UI_PAD_SECTION, UI_PAD_SECTION)
        preset_layout.setSpacing(UI_PAD_TIGHT)

        is_ban = (action_name.lower() == "ban")
        self.preset_slots = list(range(0, 5)) if is_ban else list(range(5, 10))

        if action_name.lower() != "note":
            self.notify_in_game = QCheckBox("Notify in-game")
            self.notify_in_game.setChecked(ActionForm._notify_in_game_last)
            self.notify_in_game.toggled.connect(ActionForm._remember_notify_in_game)
            main_layout.addWidget(self.notify_in_game)
        else:
            self.notify_in_game = None

        preset_layout.addWidget(
            _make_tip_badge("Hover a Load button to preview the saved reason"
                            + (" and duration" if is_ban else "")),
            0, Qt.AlignRight,
        )

        def _preset_row_label(text):
            lbl = QLabel(text)
            lbl.setProperty("role", "key")
            f = QFont('Segoe UI', 8, QFont.DemiBold)
            lbl.setFont(f)
            return lbl

        load_layout1 = QHBoxLayout()
        load_layout1.setSpacing(UI_PAD_TIGHT)
        self.load_buttons = []
        for idx, slot in enumerate(self.preset_slots):
            btn = QPushButton(f"Slot {idx}")
            btn.clicked.connect(lambda checked, s=slot: self.load_preset(s))
            btn.setMaximumWidth(80)
            self.load_buttons.append(btn)
            load_layout1.addWidget(btn)

        preset_layout.addWidget(_preset_row_label("Load presets"))
        preset_layout.addLayout(load_layout1)

        save_layout1 = QHBoxLayout()
        save_layout1.setSpacing(UI_PAD_TIGHT)
        self.save_buttons = []
        for idx, slot in enumerate(self.preset_slots):
            btn = QPushButton(f"Slot {idx}")
            btn.clicked.connect(lambda checked, s=slot: self.save_preset(s))
            btn.setMaximumWidth(80)
            self.save_buttons.append(btn)
            save_layout1.addWidget(btn)

        preset_layout.addWidget(_preset_row_label("Save / overwrite"))
        preset_layout.addLayout(save_layout1)

        clear_layout1 = QHBoxLayout()
        clear_layout1.setSpacing(UI_PAD_TIGHT)
        self.clear_buttons = []
        for idx, slot in enumerate(self.preset_slots):
            btn = QPushButton("Clear")
            btn.clicked.connect(lambda checked, s=slot: self.clear_preset(s))
            btn.setFixedWidth(80)
            self.clear_buttons.append(btn)
            clear_layout1.addWidget(btn)

        preset_layout.addWidget(_preset_row_label("Clear"))
        preset_layout.addLayout(clear_layout1)

        preset_group.setLayout(preset_layout)
        main_layout.addWidget(preset_group)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.perform_action)
        buttons.rejected.connect(self.reject)
        main_layout.addWidget(buttons)

        from ui.main_window import AdminDashboard
        parent = self.parent()
        if parent and isinstance(parent, AdminDashboard):
            parent.admin_message_input.setText(get_persisted_value('last_admin_msg', ""))
            parent.server_message_input.setText(get_persisted_value('last_server_msg', ""))

        self.action_name = action_name
        self.setLayout(main_layout)

        self.update_preset_tooltips()

    def load_preset(self, slot):
        """Load a preset's reason (and duration, if ban) into the inputs."""
        chiv = Chivalry()
        preset_text = chiv.LoadPreset(slot)

        if preset_text:
            reason_val = preset_text
            duration_val = None
            if '|||' in preset_text:
                reason_val, duration_val = preset_text.split('|||', 1)
                reason_val = reason_val.strip()
                duration_val = duration_val.strip()
            self.reason_input.setText(reason_val)
            if self.time_input is not None and duration_val is not None:
                self.time_input.setText(duration_val)
            QMessageBox.information(self, "Preset Loaded", f"Preset {slot} loaded successfully!")
        else:
            QMessageBox.warning(self, "No Preset", f"No preset found in slot {slot}.")

    def apply_ffa_24h_preset(self):
        self.execute_quick_preset("FFA", 24)

    def apply_ffa_perma_preset(self):
        self.execute_quick_preset("FFA", 999999)

    def apply_cheating_preset(self):
        self.execute_quick_preset("Cheating", 999999)

    def execute_quick_preset(self, reason, duration_hours):
        """Run the action with a preset reason and duration, then restore the user's inputs."""
        saved_reason = self.reason_input.text()
        saved_duration = self.time_input.text() if self.time_input is not None else None

        self.reason_input.setText(reason)
        if self.time_input is not None:
            self.time_input.setText(str(duration_hours))

        self.perform_action()

        self.reason_input.setText(saved_reason)
        if self.time_input is not None and saved_duration is not None:
            self.time_input.setText(saved_duration)

    def save_preset(self, slot):
        """Save the current reason (and ban duration, if any) into a preset slot."""
        reason = self.reason_input.text().strip()
        if not reason:
            QMessageBox.warning(self, "Empty Reason", "Please enter a reason before saving to preset.")
            return
        preset_payload = reason
        if self.time_input is not None:
            duration = self.time_input.text().strip()
            if duration:
                preset_payload = f"{reason}|||{duration}"

        from core.guiServer import Chivalry
        chiv = Chivalry()
        success = chiv.SavePreset(slot, preset_payload)

        if success:
            QMessageBox.information(self, "Preset Saved", f"Preset saved to slot {slot} successfully!")
            self.update_preset_tooltips()
        else:
            QMessageBox.warning(self, "Save Failed", f"Failed to save preset {slot}.")

    def update_preset_tooltips(self):
        """Refresh load-button tooltips and tinting based on saved preset content."""
        from core.guiServer import Chivalry
        chiv = Chivalry()
        presets = chiv.GetAllPresets()

        is_dark_theme = load_theme_preference()

        for idx, btn in enumerate(self.load_buttons):
            slot = self.preset_slots[idx]
            preset_text = presets.get(str(slot), "")
            if preset_text:
                reason_val, duration_val = preset_text.split('|||', 1) if '|||' in preset_text else (preset_text, "")
                reason_val = reason_val.strip()
                duration_val = duration_val.strip()
                display_reason = reason_val[:50] + "..." if len(reason_val) > 50 else reason_val
                tooltip_text = f"Slot {idx}: {display_reason}"
                if duration_val:
                    tooltip_text += f"  |  duration: {duration_val}"
                btn.setToolTip(tooltip_text)

                btn.setStyleSheet(_populated_preset_qss(is_dark_theme))
            else:
                btn.setToolTip(f"Slot {idx}: Empty")
                btn.setStyleSheet("")

    def clear_preset(self, slot):
        """Wipe a preset slot."""
        from core.guiServer import Chivalry
        chiv = Chivalry()
        success = chiv.SavePreset(slot, "")
        if success:
            QMessageBox.information(self, "Preset Cleared", f"Preset {slot} cleared successfully!")
            self.update_preset_tooltips()
        else:
            QMessageBox.warning(self, "Clear Failed", f"Failed to clear preset {slot}.")

    def _find_sheet_connection(self):
        """Find an existing ConnexionSheet-like object in the parent chain."""
        current = self
        visited = set()
        while current is not None and id(current) not in visited:
            visited.add(id(current))
            candidates = [current]
            try:
                candidates.extend(vars(current).values())
            except TypeError:
                pass

            for candidate in candidates:
                if callable(getattr(candidate, "add_sanction", None)) and callable(
                    getattr(candidate, "add_player_note", None)
                ):
                    return candidate

            current = current.parent() if callable(getattr(current, "parent", None)) else None
        return None

    def _log_sheet_sanction(self, player_id, player_name, action_type, reason):
        """Log a successful game sanction without interrupting the game action."""
        sheet = self._find_sheet_connection()
        if sheet is None:
            print("[GOOGLE SHEETS] ConnexionSheet instance not found in the parent chain.")
            return
        moderator = get_persisted_value("discord_user_id", "") or "Unknown"
        date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            sheet.add_sanction(player_id, player_name, moderator, action_type, reason, date)
            print(f"[GOOGLE SHEETS] {action_type} logged for {player_name}.")
        except Exception as e:
            print(f"[GOOGLE SHEETS] Could not log sanction: {e}")

    def _log_sheet_note(self, player_id, player_name, note):
        """Save a player note separately; this does not increment sanctions."""
        sheet = self._find_sheet_connection()
        if sheet is None:
            print("[GOOGLE SHEETS] ConnexionSheet instance not found in the parent chain.")
            return
        try:
            sheet.add_player_note(player_id, player_name, note)
            print(f"[GOOGLE SHEETS] Note logged for {player_name}.")
        except Exception as e:
            print(f"[GOOGLE SHEETS] Could not log player note: {e}")

    def perform_action(self):
        self.conn = ConnexionSheet()
        self.discord_id = get_persisted_value("discord_user_id", "")
        player_id = self.player_id_input.text()
        player_name = self.player_name.text()
        reason = self.reason_input.text().strip()

        if not reason:
            QMessageBox.warning(self, "Error", "Please enter a reason.")
            return

        if self.action_name.lower() == "ban":
            time_str = self.time_input.text().strip()
            if not time_str.isdigit():
                QMessageBox.warning(self, "Error", "Please enter a valid number for time.")
                return

            time_hour = int(time_str)
            print(f"[BAN] Player ID={player_id}, Reason={reason}, Time={time_hour} hours")
            action_executed = False

            if self.game is not None and hasattr(self.game, "banbyid"):
                try:
                    self.game.banbyid(player_id, time_hour, reason)
                    self.conn.add_sanction(player_id, player_name, "Bannissement", self.discord_id,time_hour, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), reason=reason)
                    action_executed = True
                    if self.notify_in_game is not None and self.notify_in_game.isChecked():
                        self.game.AdminSay(f"{player_name} has been banned from the server.")
                except Exception as e:
                    QMessageBox.warning(
                        self, "Game Connection Error",
                        f"Could not execute ban command:\\n{str(e)}"
                    )

            if not action_executed:
                return

            set_persisted_value("last_ban_reason", reason)
            set_persisted_value("last_ban_duration", str(time_hour))
            wehbooks.MessageForAdmin(player_id, player_name, reason, time_hour, "ban")
            _schedule_silent_discord_scrape(self)
            self._log_sheet_sanction(player_id, player_name, "Ban", reason)

        elif self.action_name.lower() == "note":
            print(f"[NOTE] Player ID={player_id}, Reason={reason}")
            self.conn.add_player_note(player_id, player_name, reason)
            self._log_sheet_note(player_id, player_name, reason)
            wehbooks.MessageForAdmin(player_id, player_name, reason, None, "note")
            set_persisted_value("last_kick_reason", reason)
            _schedule_silent_discord_scrape(self)


            parent = self.parent()
            if parent and hasattr(parent, "_rebuild_sanction_history"):
                parent._rebuild_sanction_history()
        else:
            print(f"[KICK] Player ID={player_id}, Reason={reason}")
            action_executed = False

            if self.game is not None and hasattr(self.game, "kickbyid"):
                try:
                    self.game.kickbyid(player_id, reason)
                    self.conn.add_sanction(player_id, player_name, "Expulsion", self.discord_id, 0, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), reason=reason)
                    action_executed = True
                    if self.notify_in_game is not None and self.notify_in_game.isChecked():
                        self.game.AdminSay(f"{player_name} has been kicked from the server.")
                except Exception as e:
                    QMessageBox.warning(
                        self, "Game Connection Error",
                        f"Could not execute kick command:\\n{str(e)}"
                    )

            if not action_executed:
                return

            set_persisted_value("last_kick_reason", reason)
            wehbooks.MessageForAdmin(player_id, player_name, reason, None, "kick")
            _schedule_silent_discord_scrape(self)
            self._log_sheet_sanction(player_id, player_name, "Kick", reason)

        self.accept()

class AddTimeDialog(QDialog):
    """Dialog for adding minutes to the current map."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Time")
        self.setMinimumWidth(420)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(UI_SPACING_SECTION)
        main_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)

        title_label = QLabel("Add time to the current map")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        main_layout.addWidget(title_label)

        desc_label = QLabel("Number of minutes to add:")
        desc_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(desc_label)

        self.time_input = QLineEdit()
        self.time_input.setPlaceholderText("e.g., 5")
        self.time_input.setAlignment(Qt.AlignCenter)
        self.time_input.setValidator(QIntValidator(1, 500, self))
        self.time_input.setMinimumHeight(34)
        main_layout.addWidget(self.time_input)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(UI_SPACING_INNER)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setMinimumHeight(34)
        self.cancel_button.clicked.connect(self.reject)

        self.ok_button = QPushButton("Add Time")
        self.ok_button.setMinimumHeight(34)
        self.ok_button.setDefault(True)
        self.ok_button.setStyleSheet(_colored_button_qss(UI_ACCENT))
        self.ok_button.clicked.connect(self.accept)

        button_layout.addStretch(1)
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def get_time(self):
        return self.time_input.text().strip()

    def set_time(self, time_value):
        self.time_input.setText(time_value)

class UnbanPlayerDialog(QDialog):
    """Dialog for unbanning a player by PlayFabID."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Unban Player")
        self.setMinimumWidth(460)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(UI_SPACING_SECTION)
        main_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)

        title_label = QLabel("Unban Player")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        main_layout.addWidget(title_label)

        desc_label = QLabel("Enter the player's PlayFabID:")
        desc_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(desc_label)

        self.playfabid_input = QLineEdit()
        self.playfabid_input.setPlaceholderText("e.g., 1234567890ABCDEF")
        self.playfabid_input.setAlignment(Qt.AlignCenter)
        self.playfabid_input.setStyleSheet("font-family: Consolas, 'Courier New', monospace; font-size: 11pt;")
        self.playfabid_input.setMaxLength(16)
        self.playfabid_input.setMinimumHeight(34)
        main_layout.addWidget(self.playfabid_input)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(UI_SPACING_INNER)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setMinimumHeight(34)
        self.cancel_button.clicked.connect(self.reject)

        self.ok_button = QPushButton("Unban Player")
        self.ok_button.setMinimumHeight(34)
        self.ok_button.setDefault(True)
        self.ok_button.setStyleSheet(_colored_button_qss(UI_COLOR_UNBAN))
        self.ok_button.clicked.connect(self.accept)

        button_layout.addStretch(1)
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def get_playfabid(self):
        return self.playfabid_input.text().strip()

class ConsoleKeyDialog(QDialog):
    def __init__(self, current_vk: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configure Console Key")
        self.resize(460, 220)

        self.captured_vk = None

        layout = QVBoxLayout()
        layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
        layout.setSpacing(UI_SPACING_SECTION)

        title = QLabel("Configure Console Key")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        layout.addWidget(title)

        instructions = QLabel(
            "Press the key you use to open the in-game console.\n"
            "The key code will be saved and used for console operations."
        )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(instructions)

        self.status = QLabel("Waiting for key press...")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        layout.addWidget(self.status)

        if current_vk:
            try:
                vk_int = int(current_vk)
                self.status.setText(f"Current configured key: VK {vk_int}\n(press a key to change)")
            except Exception:
                pass

        layout.addStretch(1)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = buttons.button(QDialogButtonBox.Ok)
        self.ok_button.setEnabled(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def keyPressEvent(self, event):
        try:
            vk = event.nativeVirtualKey() if hasattr(event, 'nativeVirtualKey') else None
        except Exception:
            vk = None
        if vk is None or vk == 0:

            vk = event.key()
        self.captured_vk = int(vk)
        self.status.setText(f"Captured key: VK {self.captured_vk}. Click OK to save or press another key.")
        self.ok_button.setEnabled(True)

__all__ = [name for name in globals() if not name.startswith("__")]
