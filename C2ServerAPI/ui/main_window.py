from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QGroupBox
from PyQt5.QtCore import Qt
from ui.shared import *
from ui.dialogs import *
from ui.forms import *
from ui.player_windows import *
from ui.components.navigation_menu import NavigationMenu
from PyQt5.QtWidgets import QWidget, QFileDialog
import os
import json

class AdminDashboard(QWidget):
    def __init__(self):
        super().__init__()

        self.game = None
        self.chivalry_connected = False

        self.setWindowTitle("Admin Dashboard")
        self.resize(1400, 680)
        self.setMinimumSize(1050, 600)
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.navigation_menu = NavigationMenu(self)
        self.navigation_menu.page_selected.connect(self._handle_navigation)
        self.navigation_menu.close_requested.connect(self.close)

        root_layout.addWidget(self.navigation_menu)

        content_widget = QWidget(self)
        main_layout = QVBoxLayout(content_widget)
        main_layout.setContentsMargins(
            UI_PAD_OUTER + 6,
            UI_PAD_OUTER - 2,
            UI_PAD_OUTER + 6,
            UI_PAD_OUTER - 2
        )
        main_layout.setSpacing(UI_SPACING_SECTION)

        root_layout.addWidget(content_widget, 1)

        status_group = QGroupBox("Server Status")
        status_layout = QVBoxLayout()
        status_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        status_layout.setSpacing(UI_PAD_TIGHT)

        self.status_label = QLabel("Checking connection...")
        self.status_label.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_label)

        self.webhook_status_label = QLabel()
        self.webhook_status_label.setAlignment(Qt.AlignCenter)
        self.update_webhook_status()
        status_layout.addWidget(self.webhook_status_label)

        status_group.setLayout(status_layout)
        main_layout.addWidget(status_group)

        admin_message_group = QGroupBox("Admin Message")
        admin_message_layout = QVBoxLayout()
        admin_message_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        admin_message_layout.setSpacing(UI_PAD_INNER)

        admin_input_row = QHBoxLayout()
        admin_input_row.setSpacing(UI_SPACING_INNER)
        self.admin_message_input = QLineEdit()
        self.admin_message_input.setPlaceholderText("Type the admin message to send...")
        self.admin_message_input.setText(get_persisted_value('last_admin_msg', ""))
        self.admin_message_input.editingFinished.connect(lambda: set_persisted_value('last_admin_msg', self.admin_message_input.text().strip()))
        admin_input_row.addWidget(self.admin_message_input, 1)
        btn_send_admin_message = QPushButton("Send Admin Message")
        btn_send_admin_message.setMinimumWidth(170)
        btn_send_admin_message.setStyleSheet(_colored_button_qss(UI_ACCENT))
        btn_send_admin_message.clicked.connect(self.send_admin_message)
        admin_input_row.addWidget(btn_send_admin_message)
        admin_message_layout.addLayout(admin_input_row)

        admin_preset_layout = QVBoxLayout()
        admin_preset_layout.setSpacing(UI_PAD_TIGHT)
        self.admin_load_buttons = []
        self.admin_save_buttons = []
        self.admin_clear_buttons = []

        admin_preset_layout.addWidget(
            _make_tip_badge("Hover a Load button to preview the saved message"),
            0, Qt.AlignRight,
        )

        admin_columns_row = QHBoxLayout()
        admin_columns_row.setSpacing(UI_SPACING_INNER)
        for idx in range(ADMIN_PRESET_COUNT):
            col = _make_preset_column(
                idx, self.load_admin_preset, self.save_admin_preset, self.clear_admin_preset
            )
            self.admin_load_buttons.append(col._btn_load)
            self.admin_save_buttons.append(col._btn_save)
            self.admin_clear_buttons.append(col._btn_clear)
            admin_columns_row.addLayout(col, 1)
        admin_preset_layout.addLayout(admin_columns_row)

        admin_message_layout.addLayout(admin_preset_layout)
        admin_message_group.setLayout(admin_message_layout)

        server_message_group = QGroupBox("Server Message")
        server_message_layout = QVBoxLayout()
        server_message_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        server_message_layout.setSpacing(UI_PAD_INNER)

        server_input_row = QHBoxLayout()
        server_input_row.setSpacing(UI_SPACING_INNER)
        self.server_message_input = QLineEdit()
        self.server_message_input.setPlaceholderText("Type the server message to send...")
        self.server_message_input.setText(get_persisted_value('last_server_msg', ""))
        self.server_message_input.editingFinished.connect(lambda: set_persisted_value('last_server_msg', self.server_message_input.text().strip()))
        server_input_row.addWidget(self.server_message_input, 1)
        btn_send_server_message = QPushButton("Send Server Message")
        btn_send_server_message.setMinimumWidth(170)
        btn_send_server_message.setStyleSheet(_colored_button_qss(UI_ACCENT))
        btn_send_server_message.clicked.connect(self.send_server_message)
        server_input_row.addWidget(btn_send_server_message)
        server_message_layout.addLayout(server_input_row)

        server_preset_layout = QVBoxLayout()
        server_preset_layout.setSpacing(UI_PAD_TIGHT)
        self.server_load_buttons = []
        self.server_save_buttons = []
        self.server_clear_buttons = []

        server_preset_layout.addWidget(
            _make_tip_badge("Hover a Load button to preview the saved message"),
            0, Qt.AlignRight,
        )

        server_columns_row = QHBoxLayout()
        server_columns_row.setSpacing(UI_SPACING_INNER)
        for idx in range(SERVER_PRESET_COUNT):
            col = _make_preset_column(
                idx, self.load_server_preset, self.save_server_preset, self.clear_server_preset
            )
            self.server_load_buttons.append(col._btn_load)
            self.server_save_buttons.append(col._btn_save)
            self.server_clear_buttons.append(col._btn_clear)
            server_columns_row.addLayout(col, 1)
        server_preset_layout.addLayout(server_columns_row)

        server_message_layout.addLayout(server_preset_layout)
        server_message_group.setLayout(server_message_layout)

        commands_group = QGroupBox("Commands")
        commands_layout = QVBoxLayout()
        commands_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        commands_layout.setSpacing(UI_SPACING_INNER)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(UI_SPACING_INNER)
        btn_players = QPushButton("Players List")
        btn_players.setMinimumHeight(34)
        btn_players.clicked.connect(self.open_players_window)
        actions_row.addWidget(btn_players)

        btn_add_time = QPushButton("Add Time")
        btn_add_time.setMinimumHeight(34)
        btn_add_time.clicked.connect(self.open_add_time_dialog)
        actions_row.addWidget(btn_add_time)

        btn_unban = QPushButton("Unban Player")
        btn_unban.setMinimumHeight(34)
        btn_unban.clicked.connect(self.open_unban_dialog)
        actions_row.addWidget(btn_unban)

        commands_layout.addLayout(actions_row)

        arb_group = QGroupBox("Arbitration")
        arb_layout = QVBoxLayout()
        arb_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        arb_layout.setSpacing(UI_PAD_INNER)

        btn_first_to = QPushButton("Match Arbitration (First To)")
        btn_first_to.setMinimumHeight(34)
        btn_first_to.clicked.connect(self.open_first_to_window)
        arb_layout.addWidget(btn_first_to)

        btn_random_pick = QPushButton("Random Pick")
        btn_random_pick.setMinimumHeight(34)
        btn_random_pick.clicked.connect(self.open_random_pick_dialog)
        arb_layout.addWidget(btn_random_pick)

        arb_group.setLayout(arb_layout)
        commands_layout.addWidget(arb_group)

        admin_server_row = QHBoxLayout()
        admin_server_row.setSpacing(UI_SPACING_SECTION)
        admin_message_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        server_message_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        admin_server_row.addWidget(admin_message_group, 1)
        admin_server_row.addWidget(server_message_group, 1)
        commands_layout.addLayout(admin_server_row)

        commands_group.setLayout(commands_layout)
        main_layout.addWidget(commands_group)

        btn_sanction_search = QPushButton("Sanction History")
        btn_sanction_search.setMinimumHeight(34)
        btn_sanction_search.clicked.connect(lambda: SanctionSearchDialog(self).exec_())
        main_layout.addWidget(btn_sanction_search)

        settings_group = QGroupBox("Settings")
        settings_layout = QGridLayout()
        settings_layout.setContentsMargins(UI_PAD_SECTION, UI_PAD_INNER, UI_PAD_SECTION, UI_PAD_INNER)
        settings_layout.setHorizontalSpacing(UI_SPACING_INNER)
        settings_layout.setVerticalSpacing(UI_PAD_TIGHT)

        btn_webhook_config = QPushButton("Configure Discord Webhook")
        btn_webhook_config.clicked.connect(self.configure_discord_webhook)

        btn_discord_id_config = QPushButton("Configure Discord User ID")
        btn_discord_id_config.clicked.connect(self.configure_discord_user_id)

        btn_discord_bot_token = QPushButton("Set Discord Bot Token")
        btn_discord_bot_token.clicked.connect(self.configure_discord_bot_token)

        btn_discord_channel_id = QPushButton("Set Discord Channel ID")
        btn_discord_channel_id.clicked.connect(self.configure_discord_channel_id)

        btn_google_sheet = QPushButton("Configure Google Sheet")
        btn_google_sheet.clicked.connect(self.configure_google_sheet)

        btn_fetch_discord = QPushButton("Fetch Discord Channel Messages")
        btn_fetch_discord.clicked.connect(self.fetch_discord_channel_messages)

        btn_console_key = QPushButton("Configure Console Key")
        btn_console_key.clicked.connect(self.configure_console_key)

        self.theme_button = QPushButton("Dark Mode")
        self.theme_button.clicked.connect(self.toggle_theme)

        settings_buttons = [
            btn_webhook_config, btn_discord_id_config,
            btn_discord_bot_token, btn_discord_channel_id,
            btn_fetch_discord, btn_console_key, btn_google_sheet,
            self.theme_button,
        ]
        SETTINGS_COLS = 4
        for i, btn in enumerate(settings_buttons):
            settings_layout.addWidget(btn, i // SETTINGS_COLS, i % SETTINGS_COLS)
        for col in range(SETTINGS_COLS):
            settings_layout.setColumnStretch(col, 1)

        settings_group.setLayout(settings_layout)
        self.settings_group = settings_group
        self.connection_dialog = None

        main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        content_widget.setLayout(main_layout)
        self.check_game_connection()

        self.connection_timer = QTimer()
        self.connection_timer.timeout.connect(self.check_game_connection)
        self.connection_timer.start(5000)

        self.update_theme_button()

        self.update_admin_preset_tooltips()
        self.update_server_preset_tooltips()

        self.fetch_discord_channel_messages(silent=True)

        self.players_window = None
        self.first_to_window = None
        self.add_time_dialog = None
        self.unban_player_dialog = None
        self.console_key_dialog = None
        self.random_pick_dialog = None

    def _handle_navigation(self, destination):
        if destination == "moderator_panel":
            return
        if destination == "sanction_history":
            SanctionSearchDialog(self).exec_()
        elif destination == "connection":
            self.open_connection_settings()

    def open_connection_settings(self):
        if self.connection_dialog is None:
            self.connection_dialog = QDialog(self)
            self.connection_dialog.setWindowTitle("Connection & Settings")
            self.connection_dialog.setMinimumWidth(720)
            layout = QVBoxLayout(self.connection_dialog)
            heading = QLabel("Connection settings")
            heading.setStyleSheet("font-size: 18px; font-weight: 700; padding: 4px 2px;")
            layout.addWidget(heading)
            status = QGroupBox("Current status")
            status_layout = QVBoxLayout(status)
            game_status = QLabel(self.status_label.text())
            webhook_status = QLabel(self.webhook_status_label.text())
            game_status.setWordWrap(True)
            webhook_status.setWordWrap(True)
            status_layout.addWidget(game_status)
            status_layout.addWidget(webhook_status)
            layout.addWidget(status)
            layout.addWidget(self.settings_group)
            close_button = QPushButton("Close")
            close_button.clicked.connect(self.connection_dialog.accept)
            layout.addWidget(close_button, 0, Qt.AlignRight)
        self.connection_dialog.show()
        self.connection_dialog.raise_()
        self.connection_dialog.activateWindow()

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

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.center_on_screen)

    def check_game_connection(self):
        """Poll for the Chivalry window and (re)connect or disconnect accordingly."""
        game_window_exists = check_chivalry_window()

        if game_window_exists and not self.chivalry_connected:
            try:
                self.game = GameChivalry()
                self.chivalry_connected = True
                print("[CONNECTION] Successfully connected to Chivalry 2")
            except Exception as e:
                print(f"[CONNECTION] Could not connect to Chivalry 2: {e}")
                self.chivalry_connected = False
                self.game = None

        elif not game_window_exists and self.chivalry_connected:
            print("[CONNECTION] Chivalry 2 window no longer found - disconnecting")
            self.chivalry_connected = False
            self.game = None

        self.update_connection_status()

    def update_admin_preset_tooltips(self):
        is_dark_theme = load_theme_preference()
        for idx, btn in enumerate(getattr(self, 'admin_load_buttons', [])):
            preset_text = get_admin_preset(idx)
            if preset_text:
                display = (preset_text[:50] + "...") if len(preset_text) > 50 else preset_text
                btn.setToolTip(f"Slot {idx}: {display}")
                btn.setStyleSheet(_populated_preset_qss(is_dark_theme))
            else:
                btn.setToolTip(f"Slot {idx}: Empty")
                btn.setStyleSheet("")

    def update_server_preset_tooltips(self):
        is_dark_theme = load_theme_preference()
        for idx, btn in enumerate(getattr(self, 'server_load_buttons', [])):
            preset_text = get_server_preset(idx)
            if preset_text:
                display = (preset_text[:50] + "...") if len(preset_text) > 50 else preset_text
                btn.setToolTip(f"Slot {idx}: {display}")
                btn.setStyleSheet(_populated_preset_qss(is_dark_theme))
            else:
                btn.setToolTip(f"Slot {idx}: Empty")
                btn.setStyleSheet("")

    def load_admin_preset(self, slot):
        text = get_admin_preset(slot)
        if text:
            self.admin_message_input.setText(text)
            QMessageBox.information(self, "Preset Loaded", f"Admin Message preset {slot} loaded successfully!")
        else:
            QMessageBox.warning(self, "No Preset", f"No Admin Message preset found in slot {slot}.")

    def save_admin_preset(self, slot):
        text = self.admin_message_input.text().strip()
        if not text:
            QMessageBox.warning(self, "Empty Message", "Please enter a message before saving to preset.")
            return
        set_admin_preset(slot, text)
        QMessageBox.information(self, "Preset Saved", f"Admin Message preset saved to slot {slot} successfully!")
        self.update_admin_preset_tooltips()

    def clear_admin_preset(self, slot):
        set_admin_preset(slot, "")
        QMessageBox.information(self, "Preset Cleared", f"Admin Message preset {slot} cleared successfully!")
        self.update_admin_preset_tooltips()

    def load_server_preset(self, slot):
        text = get_server_preset(slot)
        if text:
            self.server_message_input.setText(text)
            QMessageBox.information(self, "Preset Loaded", f"Server Message preset {slot} loaded successfully!")
        else:
            QMessageBox.warning(self, "No Preset", f"No Server Message preset found in slot {slot}.")

    def save_server_preset(self, slot):
        text = self.server_message_input.text().strip()
        if not text:
            QMessageBox.warning(self, "Empty Message", "Please enter a message before saving to preset.")
            return
        set_server_preset(slot, text)
        QMessageBox.information(self, "Preset Saved", f"Server Message preset saved to slot {slot} successfully!")
        self.update_server_preset_tooltips()

    def clear_server_preset(self, slot):
        set_server_preset(slot, "")
        QMessageBox.information(self, "Preset Cleared", f"Server Message preset {slot} cleared successfully!")
        self.update_server_preset_tooltips()

    def update_connection_status(self):
        if self.chivalry_connected:
            self.status_label.setText("● Chivalry 2 Connected")
            self.status_label.setStyleSheet(f"color: {UI_STATUS_OK}; font-weight: bold;")
        else:
            self.status_label.setText("● Chivalry 2 Not Connected")
            self.status_label.setStyleSheet(f"color: {UI_STATUS_DANGER}; font-weight: bold;")

    def update_webhook_status(self):
        status = wehbooks.get_webhook_status()

        ok_style = f"color: {UI_STATUS_OK}; font-weight: 600;"
        warn_style = f"color: {UI_STATUS_WARN}; font-weight: 600;"

        if status['primary_active'] and status['secondary_active']:
            self.webhook_status_label.setText("Discord: Primary + Secondary Active")
            self.webhook_status_label.setStyleSheet(ok_style)
        elif status['primary_active']:
            self.webhook_status_label.setText("Discord: Primary Active")
            self.webhook_status_label.setStyleSheet(ok_style)
        elif status['secondary_active']:
            self.webhook_status_label.setText("Discord: Secondary Active")
            self.webhook_status_label.setStyleSheet(ok_style)
        else:
            self.webhook_status_label.setText("Discord: Not Configured")
            self.webhook_status_label.setStyleSheet(warn_style)

    def send_admin_message(self):
        msg = self.admin_message_input.text().strip()
        if msg:
            set_persisted_value('last_admin_msg', msg)

        if not msg:
            QMessageBox.warning(self, "Error", "Please enter a message to send.")
            return
        print(f"[ADMIN MESSAGE] {msg}")

        if self.chivalry_connected and hasattr(self.game, 'AdminSay'):
            try:
                self.game.AdminSay(msg)
            except Exception as e:
                QMessageBox.warning(self, "Game Error", f"Failed to send message to game:\n{str(e)}")

    def send_server_message(self):
        msg = self.server_message_input.text().strip()
        if msg:
            set_persisted_value('last_server_msg', msg)

        if not msg:
            QMessageBox.warning(self, "Error", "Please enter a message to send.")
            return
        print(f"[SERVER MESSAGE] {msg}")

        if self.chivalry_connected and hasattr(self.game, 'ServerSay'):
            try:
                self.game.ServerSay(msg)
            except Exception as e:
                QMessageBox.warning(self, "Game Error", f"Failed to send message to game:\n{str(e)}")

    def open_players_window(self):
        self.admin_message_input.setText(get_persisted_value('last_admin_msg', ""))
        self.server_message_input.setText(get_persisted_value('last_server_msg', ""))

        if self.players_window is not None and self.players_window.isVisible():
            self.players_window.raise_()
            self.players_window.activateWindow()
        else:
            if self.players_window is None:
                self.players_window = PlayersWindow(self)
                self.players_window.finished.connect(lambda: setattr(self, 'players_window', None))

            self.players_window.show()
            self.players_window.raise_()
            self.players_window.activateWindow()

    def open_add_time_dialog(self):
        if self.add_time_dialog is not None and self.add_time_dialog.isVisible():
            self.add_time_dialog.raise_()
            self.add_time_dialog.activateWindow()
            return

        self.add_time_dialog = AddTimeDialog(parent=self)
        self.add_time_dialog.set_time(get_persisted_value('last_add_time', ""))

        def on_accepted():
            added_time = self.add_time_dialog.get_time()
            print(f" +{added_time}min")

            time_added = False
            if self.chivalry_connected and hasattr(self.game, 'AddTime'):
                try:
                    self.game.AddTime(added_time)
                    time_added = True
                except Exception as e:
                    QMessageBox.warning(self, "Game Error", f"Failed to add time to game:\n{str(e)}")

            if time_added:
                set_persisted_value('last_add_time', str(added_time))
        self.add_time_dialog.accepted.connect(on_accepted)
        self.add_time_dialog.finished.connect(lambda: setattr(self, 'add_time_dialog', None))

        self.add_time_dialog.show()
        self.add_time_dialog.raise_()
        self.add_time_dialog.activateWindow()

    def open_unban_dialog(self):
        """Open the dialog to unban a player by PlayFabID."""
        if self.unban_player_dialog is not None and self.unban_player_dialog.isVisible():
            self.unban_player_dialog.raise_()
            self.unban_player_dialog.activateWindow()
            return

        self.unban_player_dialog = UnbanPlayerDialog(parent=self)

        def on_accepted():
            player_id = self.unban_player_dialog.get_playfabid()

            if not player_id or len(player_id) != 16 or not player_id.isupper() or not player_id.isalnum():
                QMessageBox.warning(
                    self,
                    "Invalid PlayFabID",
                    "PlayFabID must be exactly 16 characters long and contain only uppercase letters and numbers."
                )
                return

            print(f"[UNBAN] Player ID={player_id}")

            if self.chivalry_connected and hasattr(self.game, 'unbanbyid'):
                try:
                    self.game.unbanbyid(player_id)

                    if hasattr(self.game, 'ServerSay'):
                        try:
                            self.game.ServerSay(f"{player_id} unban successful.")
                        except Exception as e:
                            print(f"[UNBAN] Could not send ServerSay message: {e}")

                    def ask_confirmation():
                        confirm = QMessageBox.question(
                            self,
                            "Unban Confirmation",
                            f"Did the ServerSay message appear in the game confirming the unban?\n\n"
                            f"Message: '{player_id} unban successful.'",
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.Yes
                        )

                        if confirm == QMessageBox.Yes:

                            wehbooks.MessageForAdmin(player_id, "N/A", None, None, "unban")
                            _schedule_silent_discord_scrape(self)
                            QMessageBox.information(
                                self,
                                "Player Unbanned",
                                f"Successfully unbanned player with ID: {player_id}\n\nDiscord notification sent."
                            )
                        else:
                            QMessageBox.warning(
                                self,
                                "Unban Not Confirmed",
                                f"Unban was not confirmed. Discord notification was not sent.\n\n"
                                f"Please verify the unban status manually."
                            )

                    QTimer.singleShot(2000, ask_confirmation)

                except Exception as e:
                    QMessageBox.warning(self, "Game Connection Error", f"Could not execute unban command:\n{str(e)}")
            else:
                QMessageBox.warning(self, "Not Connected", "Cannot unban player - Chivalry 2 is not connected.\n\nPlease ensure Chivalry 2 is running.")

        self.unban_player_dialog.accepted.connect(on_accepted)
        self.unban_player_dialog.finished.connect(lambda: setattr(self, 'unban_player_dialog', None))

        self.unban_player_dialog.show()
        self.unban_player_dialog.raise_()
        self.unban_player_dialog.activateWindow()

    def open_first_to_window(self):
        if self.first_to_window is not None and self.first_to_window.isVisible():
            self.first_to_window.raise_()
            self.first_to_window.activateWindow()
            return
        self.first_to_window = FirstToScoreboardWindow(self)
        self.first_to_window.setAttribute(Qt.WA_DeleteOnClose, True)
        self.first_to_window.finished.connect(lambda: setattr(self, 'first_to_window', None))
        self.first_to_window.show()
        self.first_to_window.raise_()
        self.first_to_window.activateWindow()

    def open_random_pick_dialog(self):
        if self.random_pick_dialog is not None and self.random_pick_dialog.isVisible():
            self.random_pick_dialog.raise_()
            self.random_pick_dialog.activateWindow()
            return
        self.random_pick_dialog = RandomPickDialog(parent=self)
        self.random_pick_dialog.setAttribute(Qt.WA_DeleteOnClose, True)
        self.random_pick_dialog.finished.connect(lambda: setattr(self, 'random_pick_dialog', None))
        self.random_pick_dialog.show()
        self.random_pick_dialog.raise_()
        self.random_pick_dialog.activateWindow()

    def prompt_wide_text(self, title, label, text):
        dlg = QInputDialog(self)
        dlg.setWindowTitle(title)
        dlg.setLabelText(label)
        dlg.setTextValue(text)
        dlg.setInputMode(QInputDialog.TextInput)
        dlg.resize(900, 150)
        try:
            le = dlg.findChild(QLineEdit)
            if le is not None:
                le.setMinimumWidth(820)
                le.setMinimumHeight(24)
                le.setCursorPosition(len(text))
        except Exception:
            pass
        ok = dlg.exec_()
        return dlg.textValue(), ok == QDialog.Accepted

    def configure_discord_webhook(self):
        """Prompt the user for the Discord webhook URLs and persist them."""
        current_primary_url   = get_persisted_value('primary_webhook', '')
        current_secondary_url = get_persisted_value('secondary_webhook', '')
        if current_primary_url   == 'None': current_primary_url   = ''
        if current_secondary_url == 'None': current_secondary_url = ''

        primary_url, ok = self.prompt_wide_text(
            "Primary Discord Webhook Configuration",
            "Enter your primary Discord Webhook URL:\n(Leave empty to disable Discord notifications)",
            current_primary_url
        )

        if not ok:
            return

        primary_url = primary_url.strip()
        if primary_url and not primary_url.startswith("https://discord.com/api/webhooks/"):
            QMessageBox.warning(
                self,
                "Invalid URL",
                "Primary Discord webhook URL must start with:\n"
                "https://discord.com/api/webhooks/"
            )
            return

        secondary_url = ""
        if primary_url:
            secondary_url, ok2 = self.prompt_wide_text(
                "Secondary Discord Webhook Configuration",
                "Enter your secondary Discord Webhook URL (optional):\n(Leave empty to use only the primary webhook)",
                current_secondary_url
            )

            if ok2 and secondary_url.strip():
                secondary_url = secondary_url.strip()
                if not secondary_url.startswith("https://discord.com/api/webhooks/"):
                    QMessageBox.warning(
                        self,
                        "Invalid URL",
                        "Secondary Discord webhook URL must start with:\n"
                        "https://discord.com/api/webhooks/"
                    )
                    return
            else:
                secondary_url = ""

        try:
            set_persisted_value('primary_webhook',   primary_url   or 'None')
            set_persisted_value('secondary_webhook', secondary_url or 'None')

            webhook_initialized = wehbooks.initialize_webhook()
            self.update_webhook_status()

            if primary_url or secondary_url:
                if webhook_initialized:
                    if primary_url and secondary_url:
                        message = "Both primary and secondary Discord webhooks have been configured successfully!"
                    elif primary_url:
                        message = "Primary Discord webhook has been configured successfully!"
                    else:
                        message = "Secondary Discord webhook has been configured successfully!"

                    QMessageBox.information(self, "Configuration Successful", message)
                else:
                    QMessageBox.warning(
                        self,
                        "Configuration Error",
                        "Unable to initialize Discord webhook(s).\n"
                        "Please check that the URL(s) are correct and valid (active) links."
                    )
            else:
                QMessageBox.information(
                    self,
                    "Webhooks Disabled",
                    "Discord notifications have been disabled."
                )

        except Exception as e:
            QMessageBox.warning(
                self,
                "Save Error",
                f"Unable to save configuration:\n{str(e)}"
            )

    def configure_discord_user_id(self):
        """Prompt the user for their Discord user ID and persist it."""
        current_discord_user_id = get_persisted_value('discord_user_id', '')
        if current_discord_user_id == 'None':
            current_discord_user_id = ''

        discord_user_id, ok = QInputDialog.getText(
            self,
            "Discord User ID Configuration",
            "Enter your Discord User ID:\n"
            "(This will be used for @mentions in notifications)\n"
            "(Leave empty to disable mentions)",
            text=current_discord_user_id
        )

        if not ok:
            return

        discord_user_id = discord_user_id.strip()

        try:
            set_persisted_value('discord_user_id', discord_user_id or 'None')

            if discord_user_id:
                QMessageBox.information(
                    self,
                    "Configuration Successful",
                    f"Discord User ID has been set to: {discord_user_id}"
                )
            else:
                QMessageBox.information(
                    self,
                    "Configuration Successful",
                    "Discord User ID has been cleared. Mentions will be disabled."
                )

        except Exception as e:
            QMessageBox.warning(
                self,
                "Save Error",
                f"Unable to save Discord User ID:\n{str(e)}"
            )

    def configure_discord_bot_token(self):
        """Prompt for the Discord Bot Token used to scrape the log channel."""
        current_token = get_persisted_value('discord_bot_token', '')
        if current_token == 'None':
            current_token = ''

        token, ok = self.prompt_wide_text(
            "Discord Bot Token",
            "Enter your Discord Bot Token:\n"
            "(Leave empty to clear)",
            current_token
        )
        if not ok:
            return

        token = token.strip()
        set_persisted_value('discord_bot_token', token if token else 'None')

    def configure_discord_channel_id(self):
        """Prompt for the Discord channel ID to scrape."""
        current_channel = get_persisted_value('discord_channel_id', '')
        if current_channel == 'None':
            current_channel = ''

        channel_id, ok = QInputDialog.getText(
            self,
            "Discord Channel ID",
            "Enter the Discord Channel ID to scrape:\n(Leave empty to clear)",
            text=current_channel
        )
        if not ok:
            return

        channel_id = channel_id.strip()
        if channel_id and not channel_id.isdigit():
            QMessageBox.warning(self, "Invalid Channel ID", "Channel ID must be a numeric value.")
            return

        set_persisted_value('discord_channel_id', channel_id if channel_id else 'None')

    def fetch_discord_channel_messages(self, silent: bool = False):
        """Fetch webhook messages from the configured Discord channel into discordlogshistory.

        Runs on a daemon worker thread. Manual scrapes mount a non-blocking progress dialog
        driven by worker signals; silent scrapes print to stdout instead.

        `silent=True` is used by auto-scrapes (post-action follow-up, startup). A non-blocking
        lock dedupes back-to-back silent triggers.
        """
        if silent:
            if not _silent_scrape_lock.acquire(blocking=False):

                return

        def _release_lock():
            if silent:
                try:
                    _silent_scrape_lock.release()
                except RuntimeError:
                    pass

        token = get_persisted_value('discord_bot_token', '')
        channel_id = get_persisted_value('discord_channel_id', '')

        if not token or token == 'None':
            _release_lock()
            if not silent:
                QMessageBox.warning(
                    self, "Not Configured",
                    "No Discord Bot Token configured.\n"
                    "Please use 'Set Discord Bot Token' first."
                )
            else:
                print("[SCRAPE] Skipped auto-scrape: bot token not configured")
            return
        if not channel_id or channel_id == 'None':
            _release_lock()
            if not silent:
                QMessageBox.warning(
                    self, "Not Configured",
                    "No Discord Channel ID configured.\n"
                    "Please use 'Set Discord Channel ID' first."
                )
            else:
                print("[SCRAPE] Skipped auto-scrape: channel id not configured")
            return
        if not channel_id.isdigit():

            _release_lock()
            if not silent:
                QMessageBox.warning(
                    self, "Invalid Channel ID",
                    "The saved Discord Channel ID is not a numeric value.\n"
                    "Please use 'Set Discord Channel ID' to set it again."
                )
            else:
                print(f"[SCRAPE] Skipped auto-scrape: invalid channel id {channel_id!r}")
            return

        worker = _DiscordScrapeWorker()

        self._active_scrape_workers = getattr(self, '_active_scrape_workers', [])
        self._active_scrape_workers.append(worker)

        if silent:
            set_text_cb = lambda txt: print(f"[SCRAPE] {txt}")
            err_cb      = lambda t, b: print(f"[SCRAPE] {t}: {b}")
            warn_cb     = lambda t, b: print(f"[SCRAPE] {t}: {b}")
        else:
            progress_dialog = QDialog(self)
            progress_dialog.setWindowTitle("Fetching Messages...")
            progress_dialog.setModal(True)
            pd_layout = QVBoxLayout()
            pd_layout.setContentsMargins(UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER, UI_PAD_OUTER)
            pd_layout.setSpacing(UI_SPACING_INNER)
            pd_label = QLabel("Connecting to Discord API, please wait...")
            pd_label.setAlignment(Qt.AlignCenter)
            pd_layout.addWidget(pd_label)
            pd_progress = QProgressBar()
            pd_progress.setRange(0, 0)
            pd_progress.setTextVisible(False)
            pd_layout.addWidget(pd_progress)
            progress_dialog.setLayout(pd_layout)
            progress_dialog.resize(420, 120)
            progress_dialog.show()

            def _close_dialog():
                try:
                    progress_dialog.close()
                except Exception:
                    pass

            def _on_error(title, body):
                _close_dialog()
                QMessageBox.critical(self, title, body)

            def _on_warning(title, body):
                _close_dialog()
                QMessageBox.warning(self, title, body)

            worker.progress.connect(pd_label.setText)
            worker.error.connect(_on_error)
            worker.warning.connect(_on_warning)
            worker.finished.connect(_close_dialog)

            set_text_cb = worker.progress.emit
            err_cb      = worker.error.emit
            warn_cb     = worker.warning.emit

        def _on_done():
            try:
                self._active_scrape_workers.remove(worker)
            except (ValueError, AttributeError):
                pass
        worker.finished.connect(_on_done)

        def _run():
            try:
                try:
                    self._fetch_discord_channel_messages_impl(
                        token, channel_id, set_text_cb, err_cb, warn_cb
                    )
                except Exception as e:
                    err_cb("Error", f"An unexpected error occurred:\n{str(e)}")
            finally:
                worker.finished.emit()
                _release_lock()

        threading.Thread(
            target=_run,
            name=f"discord-scrape-{'silent' if silent else 'manual'}",
            daemon=True,
        ).start()

    def _fetch_discord_channel_messages_impl(self, token, channel_id,
                                              set_text_cb, err_cb, warn_cb):
        """Body of the scrape. Runs on a daemon worker thread, never touches Qt directly.

        All UI updates flow through the callbacks (worker signals for manual scrapes,
        stdout for silent ones). The wrapping `fetch_discord_channel_messages` handles
        config validation and progress-dialog lifecycle.
        """
        import urllib.request
        import urllib.error
        import json
        import time

        _pd_set_text = set_text_cb
        _err = err_cb
        def _pd_close():
            pass

        all_records_view, _, by_id_view, _ = _read_log_cached()
        existing_records = list(all_records_view)
        existing_ids_set = set(by_id_view.keys())
        ids_missing_name = set()
        for rec in existing_records:
            if not isinstance(rec, dict):
                continue
            raw_mid = rec.get('ModeratorID', '')
            if raw_mid and not rec.get('ModeratorName', ''):

                mid = _extract_mention_id(raw_mid)
                if mid:
                    ids_missing_name.add(mid)

        all_messages = []
        before = None
        headers = {
            'Authorization': f'Bot {token}',
            'Content-Type': 'application/json',
            'User-Agent': 'OVAAdminTool/1.0'
        }

        MAX_RETRY_AFTER = 60.0

        EARLY_STOP_THRESHOLD = 10
        consecutive_matches = 0
        early_stop          = False

        try:
            while True:
                url = f'https://discord.com/api/v10/channels/{channel_id}/messages?limit=100'
                if before:
                    url += f'&before={before}'

                req = urllib.request.Request(url, headers=headers)

                try:
                    with urllib.request.urlopen(req, timeout=15) as response:
                        raw = response.read()
                    try:
                        data = json.loads(raw.decode('utf-8', errors='replace'))
                    except Exception:
                        _pd_close()
                        _err("Invalid Response",
                             "Discord returned a response that could not be decoded as JSON.")
                        return
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        try:
                            error_data = json.loads(e.read().decode('utf-8', errors='replace'))
                            retry_after = float(error_data.get('retry_after', 1.0))
                        except Exception:
                            retry_after = 1.0
                        retry_after = max(0.0, min(retry_after, MAX_RETRY_AFTER))
                        _pd_set_text(f"Rate limited — retrying in {retry_after:.1f}s...")
                        time.sleep(retry_after)
                        continue
                    elif e.code == 401:
                        _pd_close()
                        _err("Authentication Failed",
                             "Invalid Bot Token. Please reconfigure the Discord Bot Scraper.")
                        return
                    elif e.code == 403:
                        _pd_close()
                        _err("Access Denied",
                             "The bot does not have permission to read this channel.\n"
                             "Make sure it has the 'Read Message History' permission.")
                        return
                    elif e.code == 404:
                        _pd_close()
                        _err("Channel Not Found",
                             "Channel ID not found. Please verify the Channel ID is correct.")
                        return
                    else:
                        _pd_close()
                        _err("HTTP Error", f"Discord API returned HTTP {e.code}.")
                        return
                except urllib.error.URLError as e:
                    _pd_close()
                    _err("Network Error",
                         f"Could not reach Discord:\n{str(getattr(e, 'reason', e))}")
                    return

                if not isinstance(data, list):
                    break
                if not data:
                    break

                for m in data:
                    if not isinstance(m, dict):
                        continue
                    if not m.get('webhook_id'):
                        continue
                    all_messages.append(m)

                    mid = m.get('id')
                    cached = by_id_view.get(mid) if mid else None
                    if cached is not None and _scrape_record_matches(m, cached):
                        consecutive_matches += 1
                        if consecutive_matches >= EARLY_STOP_THRESHOLD:
                            early_stop = True
                            break
                    else:
                        consecutive_matches = 0

                if early_stop:
                    _pd_set_text(
                        f"Reached cached history ({EARLY_STOP_THRESHOLD} "
                        f"consecutive matches) — stopping."
                    )
                    break

                last_id = ''
                for m in reversed(data):
                    if isinstance(m, dict) and m.get('id'):
                        last_id = m['id']
                        break
                if not last_id:
                    break
                before = last_id

                _pd_set_text(f"Fetched {len(all_messages)} webhook messages so far...")

                if len(data) < 100:
                    break

                time.sleep(0.25)

        except Exception as e:
            _pd_close()
            _err("Error", f"An unexpected error occurred:\n{str(e)}")
            return

        if not all_messages:
            _pd_close()
            return

        all_messages.sort(key=lambda m: str(m.get('id', '')) if isinstance(m, dict) else '')

        new_messages = [
            m for m in all_messages
            if isinstance(m, dict) and m.get('id') and m.get('id') not in existing_ids_set
        ]

        ids_from_new = set()
        for msg in new_messages:
            embeds = msg.get('embeds') or []
            if not isinstance(embeds, list):
                continue
            for emb in embeds:
                if not isinstance(emb, dict):
                    continue
                fields = emb.get('fields') or []
                if not isinstance(fields, list):
                    continue
                for field in fields:
                    if not isinstance(field, dict):
                        continue
                    fname = (field.get('name') or '').strip().lower()
                    if fname in ('moderator', 'referee'):
                        mid = _extract_mention_id(field.get('value'))
                        if mid:
                            ids_from_new.add(mid)

        ids_to_resolve = {
            mid for mid in (ids_missing_name | ids_from_new)
            if mid and str(mid).isdigit()
        }

        name_by_id = {}
        if ids_to_resolve:
            total = len(ids_to_resolve)
            _pd_set_text(f"Resolving moderator names (0/{total})...")

            def _fetch_user_name(mid_: str):
                u_req = urllib.request.Request(
                    f'https://discord.com/api/v10/users/{mid_}',
                    headers=headers,
                )
                with urllib.request.urlopen(u_req, timeout=10) as u_resp:
                    raw = u_resp.read().decode('utf-8', errors='replace')
                u_data = json.loads(raw)
                if not isinstance(u_data, dict):
                    return ''
                return u_data.get('global_name') or u_data.get('username') or ''

            for i, mid in enumerate(ids_to_resolve, start=1):
                try:
                    name = _fetch_user_name(mid)
                    if name:
                        name_by_id[mid] = name
                except urllib.error.HTTPError as ue:
                    if ue.code == 429:
                        try:
                            err_data = json.loads(ue.read().decode('utf-8', errors='replace'))
                            retry_after = float(err_data.get('retry_after', 1.0))
                        except Exception:
                            retry_after = 1.0
                        retry_after = max(0.0, min(retry_after, MAX_RETRY_AFTER))
                        time.sleep(retry_after)
                        try:
                            name = _fetch_user_name(mid)
                            if name:
                                name_by_id[mid] = name
                        except Exception:
                            pass

                except Exception:
                    pass

                _pd_set_text(f"Resolving moderator names ({i}/{total})...")
                time.sleep(0.1)

        legacy_changed = False
        if name_by_id:
            for rec in existing_records:
                if not isinstance(rec, dict):
                    continue
                raw_mid = rec.get('ModeratorID', '')
                if not raw_mid or rec.get('ModeratorName', ''):
                    continue
                mid = _extract_mention_id(raw_mid)
                if mid and mid in name_by_id:
                    rec['ModeratorName'] = name_by_id[mid]
                    legacy_changed = True

        if new_messages:
            try:
                with open(DISCORD_LOG_FILE, 'a', encoding='utf-8') as f:
                    for msg in new_messages:
                        f.write(_serialize_discord_message(msg, name_by_id) + '\n')
                _invalidate_log_cache()
            except Exception as e:
                _pd_close()
                _err("Save Error", f"Could not write discordlogshistory:\n{str(e)}")
                return

        if legacy_changed:
            _pd_set_text("Updating log file...")
            tmp_path = DISCORD_LOG_FILE + '.tmp'
            try:
                with open(tmp_path, 'w', encoding='utf-8') as f:
                    for rec in existing_records:
                        if isinstance(rec, dict):
                            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                        else:
                            f.write(rec + '\n')

                    for msg in new_messages:
                        f.write(_serialize_discord_message(msg, name_by_id) + '\n')
                os.replace(tmp_path, DISCORD_LOG_FILE)
                _invalidate_log_cache()
            except Exception as e:
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
                warn_cb("Log Rewrite Failed",
                        f"Could not rewrite discordlogshistory to enrich "
                        f"legacy moderator names:\n{str(e)}\n\n"
                        f"New records were still appended successfully.")

                if new_messages:
                    _emit_sanctions_updated()
                return

        _pd_close()

        if new_messages or legacy_changed:
            _emit_sanctions_updated()

    def configure_google_sheet(self):
        """Configure the Google service-account JSON file and spreadsheet key."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Configure Google Sheet")
        dialog.setMinimumWidth(620)
        layout = QVBoxLayout(dialog)
        form = QFormLayout()

        path_row = QHBoxLayout()
        path_input = QLineEdit(get_persisted_value("path_to_google_service_account", ""))
        path_input.setPlaceholderText("Service-account JSON file path")
        browse_button = QPushButton("Browse...")
        path_row.addWidget(path_input, 1)
        path_row.addWidget(browse_button)
        form.addRow("Service account JSON:", path_row)

        key_input = QLineEdit(get_persisted_value("key_google_sheet", ""))
        key_input.setPlaceholderText("Google Spreadsheet ID")
        form.addRow("Google Sheet key:", key_input)
        layout.addLayout(form)

        help_label = QLabel("Select your Google service-account JSON file and enter the spreadsheet ID.")
        help_label.setWordWrap(True)
        layout.addWidget(help_label)

        def browse_json():
            filename, _ = QFileDialog.getOpenFileName(dialog, "Select Google service-account JSON", "", "JSON files (*.json);;All files (*)")
            if filename:
                project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                try:
                    stored_path = os.path.relpath(filename, project_dir)
                except ValueError:
                    stored_path = filename
                path_input.setText(stored_path)

        browse_button.clicked.connect(browse_json)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        layout.addWidget(buttons)
        buttons.rejected.connect(dialog.reject)

        def save_google_sheet():
            raw_path = path_input.text().strip().strip('"')
            sheet_key = key_input.text().strip()
            if not raw_path:
                QMessageBox.warning(dialog, "Missing file", "Please select the Google service-account JSON file.")
                return
            if not sheet_key:
                QMessageBox.warning(dialog, "Missing key", "Please enter the Google Spreadsheet ID.")
                return

            project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            json_path = raw_path if os.path.isabs(raw_path) else os.path.join(project_dir, raw_path)
            json_path = os.path.abspath(json_path)
            if not os.path.isfile(json_path):
                QMessageBox.warning(dialog, "File not found", f"Could not find the JSON file:\\n{json_path}")
                return
            try:
                with open(json_path, "r", encoding="utf-8") as file:
                    credentials = json.load(file)
                if not isinstance(credentials, dict) or not credentials.get("client_email") or not credentials.get("private_key"):
                    raise ValueError("This file does not look like a Google service-account credentials JSON.")
            except Exception as e:
                QMessageBox.warning(dialog, "Invalid JSON", f"Could not read valid service-account credentials:\\n{e}")
                return

            try:
                from core import localconfig
                saved = localconfig.set_values({
                    "path_to_google_service_account": os.path.relpath(json_path, project_dir),
                    "key_google_sheet": sheet_key,
                })
            except Exception as e:
                saved = False
                print(f"[GOOGLE SHEETS] Could not save settings: {e}")

            if not saved:
                QMessageBox.critical(dialog, "Save failed", "Google Sheets settings could not be saved to localconfig.")
                return

            QMessageBox.information(dialog, "Saved", "Google Sheets settings saved successfully.")
            dialog.accept()

        buttons.accepted.connect(save_google_sheet)
        dialog.exec_()

    def configure_console_key(self):
        """Prompt the user to press their console key and persist its VK code."""
        if self.console_key_dialog is not None and self.console_key_dialog.isVisible():
            self.console_key_dialog.raise_()
            self.console_key_dialog.activateWindow()
            return

        try:
            current_vk = get_persisted_value('console_vk', "")
        except Exception:
            current_vk = ""

        self.console_key_dialog = ConsoleKeyDialog(current_vk=current_vk, parent=self)

        def on_accepted():
            if self.console_key_dialog.captured_vk is not None:
                set_persisted_value('console_vk', str(self.console_key_dialog.captured_vk))

                from core import inputLib
                inputLib.clearConsoleKeyCache()
                QMessageBox.information(self, "Console Key Saved", f"Console key saved as VK {self.console_key_dialog.captured_vk}.")

        self.console_key_dialog.accepted.connect(on_accepted)
        self.console_key_dialog.finished.connect(lambda: setattr(self, 'console_key_dialog', None))
        self.console_key_dialog.show()
        self.console_key_dialog.raise_()
        self.console_key_dialog.activateWindow()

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

        if hasattr(self, 'update_preset_tooltips'):
            self.update_preset_tooltips()

        if hasattr(self, 'update_admin_preset_tooltips'):
            self.update_admin_preset_tooltips()
        if hasattr(self, 'update_server_preset_tooltips'):
            self.update_server_preset_tooltips()

        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def update_theme_button(self):
        is_dark = load_theme_preference()
        if is_dark:
            self.theme_button.setText("Light Mode")
        else:
            self.theme_button.setText("Dark Mode")
