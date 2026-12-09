import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton, QDialog,
    QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox, QListWidget, QHBoxLayout,
    QGroupBox, QSpacerItem, QSizePolicy, QInputDialog, QProgressBar, QCheckBox, QToolTip, QGridLayout,
    QScrollArea, QFrame, QListWidgetItem, QStyledItemDelegate, QStyle,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PyQt5.QtGui import QFont, QIntValidator, QCursor, QDesktopServices, QColor, QBrush
from PyQt5.QtCore import Qt, QTimer, QObject, QEvent, QUrl, pyqtSignal

import pyperclip
import os
import json
import datetime
import win32gui
import re
import threading
import random
from time import sleep

from core.C2ServerAPIExample import GameChivalry
import core.wehbooks as wehbooks
import core.localconfig as localconfig
from ui.theme import *
DISCORD_LOG_FILE = "discordlogshistory"
ADMIN_PRESET_COUNT = localconfig.ADMIN_PRESET_COUNT
SERVER_PRESET_COUNT = localconfig.SERVER_PRESET_COUNT
class _ThemeBus(QObject):
    theme_changed = pyqtSignal(bool)


_theme_bus = _ThemeBus()
_theme_cache = None
_silent_scrape_lock = threading.Lock()
_sanctions_bus = None

_log_cache_lock = threading.RLock()
_log_cache_key = None
_log_cache_records = []
_log_cache_dicts = []
_log_cache_by_id = {}
_log_cache_by_pid = {}

_log_warm_thread = None
def check_chivalry_window():
    """Return True if the Chivalry 2 window is open."""
    try:
        hwnd = win32gui.FindWindow(None, "Chivalry 2  ")
        return hwnd != 0
    except Exception:
        return False

def parse_player_list_from_clipboard(text: str = None):
    """Parse players from provided clipboard text or current clipboard."""
    if text is None:
        try:
            text = pyperclip.paste()
        except Exception:
            text = ""
    lines = (text or "").strip().splitlines()

    header_indices = [i for i, l in enumerate(lines)
                      if ('Name' in l and 'PlayFabPlayerId' in l and 'EOSPlayerId' in l)]
    start_idx = header_indices[-1] + 1 if header_indices else (2 if len(lines) >= 3 else 0)

    players = []
    seen_ids = set()
    for line in lines[start_idx:]:
        if ' - ' not in line:
            continue
        parts = [p.strip() for p in line.split(' - ')]
        if len(parts) < 2:
            continue
        name = parts[0]
        playfab_id = parts[1]
        if name.lower() == 'name' or playfab_id.lower().startswith('playfab'):
            continue
        if len(playfab_id) < 12:
            continue
        if playfab_id in seen_ids:
            continue
        seen_ids.add(playfab_id)
        players.append((name, playfab_id))

    return players

def _make_tip_badge(tooltip_text: str, parent=None) -> QLabel:
    """Standard '?' tooltip badge. Theme-agnostic — uses palette roles."""
    lbl = QLabel("?", parent)
    lbl.setToolTip(tooltip_text)
    lbl.setFixedSize(20, 20)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        "QLabel { color: #888888; font-weight: bold;"
        " border: 1px solid #888888; border-radius: 10px; }"
    )
    return lbl

def _make_preset_column(slot_idx: int, on_load, on_save, on_clear) -> QVBoxLayout:
    """Build a Load/Save/Clear column for a preset slot.

    Buttons are attached to the returned layout as _btn_load / _btn_save / _btn_clear
    so callers can restyle them later.
    """
    col = QVBoxLayout()
    col.setSpacing(6)
    col.addWidget(QLabel(f"Slot {slot_idx}"), 0)

    btn_load = QPushButton("Load")
    btn_load.setMinimumWidth(90)
    btn_load.clicked.connect(lambda _, s=slot_idx: on_load(s))
    col.addWidget(btn_load)

    btn_save = QPushButton("Save / Overwrite")
    btn_save.setMinimumWidth(90)
    btn_save.clicked.connect(lambda _, s=slot_idx: on_save(s))
    col.addWidget(btn_save)

    btn_clear = QPushButton("Clear")
    btn_clear.setMinimumWidth(90)
    btn_clear.clicked.connect(lambda _, s=slot_idx: on_clear(s))
    col.addWidget(btn_clear)

    col._btn_load = btn_load
    col._btn_save = btn_save
    col._btn_clear = btn_clear
    return col

def _colored_button_qss(color: str) -> str:
    """QSS for a solid coloured QPushButton. `color` is #rrggbb; hover darkens ~15%, pressed ~30%."""
    def _shade(factor: float) -> str:
        h = color.lstrip('#')
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return f"#{int(r*factor):02x}{int(g*factor):02x}{int(b*factor):02x}"
    return (
        f"QPushButton {{ background-color:{color}; color:white;"
        f" font-weight:bold; border-radius:4px; }}"
        f"QPushButton:hover   {{ background-color:{_shade(0.85)}; }}"
        f"QPushButton:pressed {{ background-color:{_shade(0.70)}; }}"
    )

def _populated_preset_qss(is_dark_theme: bool) -> str:
    """QSS for Load buttons whose slot has stored content — green tint with matching hover."""
    if is_dark_theme:
        return (
            "QPushButton { background-color: #2d5a2d; color: #ffffff; }"
            "QPushButton:hover { background-color: #3a6f3a; }"
        )
    return (
        "QPushButton { background-color: #e6ffe6; color: #333333; }"
        "QPushButton:hover { background-color: #d3f0d3; }"
    )

def _load_all_sanctions() -> list:
    """Return all discordlogshistory records oldest-first. Read-only — backed by the in-memory cache."""
    return _read_log_cached()[1]

def _load_sanctions_for_player(player_id: str) -> list:
    """Return all discordlogshistory records whose PlayFabID matches player_id."""
    if not player_id:
        return []
    _, _, _, by_pid = _read_log_cached()
    return list(by_pid.get(player_id.upper(), ()))

def _compute_all_player_statuses() -> dict:
    """Single-pass scan of discordlogshistory returning {playfab_id_upper: 'banned' | 'cautioned'}.

    'banned' wins over 'cautioned'. A ban only counts if it's still active *and* its timestamp
    is after the player's most recent unban.
    """
    now           = datetime.datetime.now(datetime.timezone.utc)
    one_week_ago  = now - datetime.timedelta(days=7)
    one_month_ago = now - datetime.timedelta(days=30)
    latest_active_ban = {}
    latest_unban      = {}
    kicked            = set()
    cautioned         = set()

    for record in _load_all_sanctions():
        pid = record.get('PlayFabID', '').upper()
        if not pid:
            continue
        action = record.get('action', '')
        ts_raw = record.get('timestamp', '')
        if not ts_raw:
            continue
        try:
            ts = datetime.datetime.fromisoformat(ts_raw.replace('Z', '+00:00'))
        except Exception:
            continue

        if action == 'ban':
            dur = record.get('Duration', '') or ''
            if dur:
                try:

                    m = re.search(r'-?\d+(?:\.\d+)?', str(dur))
                    if m:
                        hours = float(m.group(0))
                        if ts + datetime.timedelta(hours=hours) > now:
                            prev = latest_active_ban.get(pid)
                            if prev is None or ts > prev:
                                latest_active_ban[pid] = ts
                except Exception:
                    pass
        elif action == 'unban':
            prev = latest_unban.get(pid)
            if prev is None or ts > prev:
                latest_unban[pid] = ts
        elif action in ('kick') and ts >= one_week_ago:
            kicked.add(pid)
        elif action in ('warn', 'note') and ts >= one_month_ago:
            cautioned.add(pid)

    banned = {
        pid for pid, ban_ts in latest_active_ban.items()
        if pid not in latest_unban or latest_unban[pid] < ban_ts
    }

    return {**{p: 'cautioned' for p in cautioned}, **{p: 'banned' for p in banned}}

class _ThemeBus(QObject):
    """Broadcasts theme toggles so live widgets can re-tint without being rebuilt."""
    theme_changed = pyqtSignal(bool)

def _format_sanction_timestamp(ts_raw: str) -> tuple:
    """Return (display, tooltip) for UTC timestamp on a sanction card.

    `display` is rendered in local time with a short timezone label (long Windows names
    like 'Eastern Standard Time' get condensed to 'EST'; falls back to 'UTC±HH:MM').
    `tooltip` is the original UTC time so reviewers can cross-reference against logs.
    Both fall back to the raw input on parse failure.
    """
    if not ts_raw:
        return '', ''
    try:
        dt_utc = datetime.datetime.fromisoformat(ts_raw.replace('Z', '+00:00'))
        dt_local = dt_utc.astimezone()
        tz_name = dt_local.strftime('%Z') or ''
        if tz_name and ' ' in tz_name:
            initials = ''.join(w[0] for w in tz_name.split() if w[:1].isupper())
            tz_label = initials or tz_name
        else:
            tz_label = tz_name
        if not tz_label:
            offset = dt_local.utcoffset() or datetime.timedelta(0)
            total_min = int(offset.total_seconds() // 60)
            sign = '+' if total_min >= 0 else '-'
            hh, mm = divmod(abs(total_min), 60)
            tz_label = f'UTC{sign}{hh:02d}:{mm:02d}'
        display = f"{dt_local.strftime('%Y-%m-%d')}  {dt_local.strftime('%H:%M')} {tz_label}"
        tooltip = f"{dt_utc.strftime('%Y-%m-%d %H:%M')} UTC"
        return display, tooltip
    except Exception:
        fallback = ts_raw[:10] + '  ' + ts_raw[11:16] + ' UTC' if len(ts_raw) >= 16 else ts_raw
        return fallback, ts_raw

def _build_sanction_card(record: dict, is_dark: bool = None,
                         embed_playfabid: bool = False) -> QFrame:
    """Build a card widget for one sanction record.

    Pass `is_dark` to avoid re-reading the theme preference when building many cards in a row.
    Pass `embed_playfabid=True` to include a PlayFabID row inside the card — used by the
    sanction search dialog where cards appear without a per-player header.

    Each card subscribes to `_theme_bus.theme_changed` to re-tint live, and unsubscribes on
    destruction so closed dialogs don't leak.
    """
    if is_dark is None:
        is_dark = load_theme_preference()

    action   = record.get('action',   '')
    duration = record.get('Duration', '')
    reason   = record.get('Reason',   '')
    username = record.get('Username', '')

    if action == 'ban'   or (not action and duration):
        action_label, accent = 'BAN',     UI_COLOR_BAN
    elif action == 'kick' or (not action and reason and username):
        action_label, accent = 'KICK',    UI_COLOR_KICK
    elif action in ('warn', 'note'):
        action_label, accent = 'NOTE', UI_COLOR_WARN
    elif action == 'unban' or (not action and not reason):
        action_label, accent = 'UNBAN',   UI_COLOR_UNBAN
    else:
        action_label, accent = (action.upper() or '?'), UI_COLOR_MUTED

    ts_raw = record.get('timestamp', '')
    ts, ts_tooltip = _format_sanction_timestamp(ts_raw)

    frame = QFrame()
    frame.setObjectName("SanctionCard")

    layout = QVBoxLayout(frame)
    layout.setContentsMargins(12, 9, 12, 9)
    layout.setSpacing(5)

    header = QHBoxLayout()
    header.setSpacing(8)

    badge = QLabel(action_label)
    badge.setFont(QFont('Segoe UI', 8, QFont.Bold))
    badge.setStyleSheet(
        f"QLabel {{ color: white; background-color: {accent};"
        f" border-radius: 3px; padding: 2px 8px; }}"
    )
    header.addWidget(badge)

    if username:
        lbl_user = QLabel(username)
        lbl_user.setFont(QFont('Segoe UI', 9, QFont.Bold))
        lbl_user.setTextInteractionFlags(Qt.TextSelectableByMouse)
        header.addWidget(lbl_user)

    header.addStretch()
    lbl_ts = QLabel(ts)
    lbl_ts.setFont(QFont('Segoe UI', 8))
    if ts_tooltip:
        lbl_ts.setToolTip(ts_tooltip)
    header.addWidget(lbl_ts)
    layout.addLayout(header)

    def _apply_theme(dark: bool):
        if dark:
            bg, border, muted, key_col = '#353535', '#555555', '#aaaaaa', '#b5b5b5'
        else:
            bg, border, muted, key_col = '#ffffff', '#cccccc', '#888888', '#777777'
        frame.setStyleSheet(f"""
            QFrame#SanctionCard {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 8px;
            }}
            QFrame#SanctionCard QLabel {{
                background-color: transparent;
                border: none;
            }}
            QFrame#SanctionCard QLabel[role="key"] {{
                color: {key_col};
            }}
        """)
        lbl_ts.setStyleSheet(f"color: {muted}; font-size: 8pt;")

    _apply_theme(is_dark)
    _theme_bus.theme_changed.connect(_apply_theme)

    def _cleanup():
        try:
            _theme_bus.theme_changed.disconnect(_apply_theme)
        except (TypeError, RuntimeError):
            pass
    frame.destroyed.connect(_cleanup)

    def _add_row(label_text: str, value: str):
        if not value:
            return
        row = QHBoxLayout()
        row.setSpacing(8)
        key = QLabel(label_text.upper())
        key.setProperty("role", "key")
        key.setFont(QFont('Segoe UI', 7, QFont.Bold))
        key.setFixedWidth(66)
        key.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        val = QLabel(value)
        val.setWordWrap(True)
        val.setFont(QFont('Segoe UI', 8))
        val.setTextInteractionFlags(Qt.TextSelectableByMouse)
        row.addWidget(key)
        row.addWidget(val, 1)
        layout.addLayout(row)

    if embed_playfabid:
        _add_row('PlayFabID', record.get('PlayFabID', ''))
    _add_row('Reason',   reason)
    _add_row('Duration', duration)

    mod_id = record.get('ModeratorID', '')
    if mod_id:
        mod_name = record.get('ModeratorName', '')
        _add_row('Moderator', f'{mod_id} ({mod_name})' if mod_name else mod_id)

    return frame

class _SanctionsBus(QObject):
    """Signal hub for log-changed notifications so dialogs can re-pull and rebuild."""
    sanctionsUpdated = pyqtSignal()

def _get_sanctions_bus() -> _SanctionsBus:
    """Return the global sanctions bus, creating it on first use.

    Must be called from the UI thread the first time so the QObject is affined there;
    cross-thread emits from worker threads then queue back to the UI thread automatically.
    """
    global _sanctions_bus
    if _sanctions_bus is None:
        _sanctions_bus = _SanctionsBus()
    return _sanctions_bus

def _emit_sanctions_updated() -> None:
    """Notify subscribers that the sanctions log changed. Thread-safe; no-op if no bus exists yet."""
    bus = _sanctions_bus
    if bus is not None:
        bus.sanctionsUpdated.emit()

def _read_log_cached():
    """Return (records, dicts, by_id, by_pid) for discordlogshistory.

    Re-parses from disk only when (mtime, size) changes. Returned containers are the
    cache itself — treat them as read-only. Thread-safe.
    """
    global _log_cache_key, _log_cache_records, _log_cache_dicts
    global _log_cache_by_id, _log_cache_by_pid

    with _log_cache_lock:
        if not os.path.exists(DISCORD_LOG_FILE):
            if _log_cache_key is not None:
                _log_cache_key     = None
                _log_cache_records = []
                _log_cache_dicts   = []
                _log_cache_by_id   = {}
                _log_cache_by_pid  = {}
            return _log_cache_records, _log_cache_dicts, _log_cache_by_id, _log_cache_by_pid

        try:
            st = os.stat(DISCORD_LOG_FILE)
        except OSError:
            return _log_cache_records, _log_cache_dicts, _log_cache_by_id, _log_cache_by_pid

        key = (st.st_mtime, st.st_size)
        if key == _log_cache_key:
            return _log_cache_records, _log_cache_dicts, _log_cache_by_id, _log_cache_by_pid

        records = []
        dicts   = []
        by_id   = {}
        by_pid  = {}
        try:
            with open(DISCORD_LOG_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        records.append(line)
                        continue
                    if not isinstance(rec, dict):
                        records.append(line)
                        continue

                    rec = {sys.intern(k) if isinstance(k, str) else k: v for k, v in rec.items()}
                    records.append(rec)
                    dicts.append(rec)
                    rid = rec.get('id')
                    if rid:
                        by_id[rid] = rec
                    pid = rec.get('PlayFabID', '')
                    if pid:
                        by_pid.setdefault(pid.upper(), []).append(rec)
        except Exception:

            return _log_cache_records, _log_cache_dicts, _log_cache_by_id, _log_cache_by_pid

        _log_cache_key     = key
        _log_cache_records = records
        _log_cache_dicts   = dicts
        _log_cache_by_id   = by_id
        _log_cache_by_pid  = by_pid
        return records, dicts, by_id, by_pid

def _invalidate_log_cache() -> None:
    """Force the next _read_log_cached() call to re-parse from disk.

    Called after we mutate the log ourselves so we don't depend on filesystem timestamp resolution.
    """
    global _log_cache_key
    with _log_cache_lock:
        _log_cache_key = None

def _warm_log_cache_async() -> None:
    """Warm the discord log cache on a daemon thread. Idempotent — re-entry while in flight is a no-op."""
    global _log_warm_thread
    t = _log_warm_thread
    if t is not None and t.is_alive():
        return

    def _run():
        try:
            _read_log_cached()
        except Exception as e:

            print(f"[CACHE] Warmup failed: {e}")

    t = threading.Thread(target=_run, name="discord-log-cache-warmup", daemon=True)
    _log_warm_thread = t
    t.start()

def _schedule_silent_discord_scrape(origin_widget, delay_ms: int = 2000) -> None:
    """Fire a silent log scrape after a webhook-triggered action.

    Delayed so the webhook has time to actually land in Discord before we scrape. No-op if no
    AdminDashboard is reachable — the manual "Fetch Discord Channel Messages" button is the fallback.
    """
    from ui.main_window import AdminDashboard
    dashboard = None
    w = origin_widget
    while w is not None:
        if isinstance(w, AdminDashboard):
            dashboard = w
            break
        w = w.parent() if hasattr(w, 'parent') and callable(w.parent) else None

    if dashboard is None:
        for tlw in QApplication.topLevelWidgets():
            if isinstance(tlw, AdminDashboard):
                dashboard = tlw
                break

    if dashboard is None:
        return

    QTimer.singleShot(
        max(0, int(delay_ms)),
        lambda d=dashboard: d.fetch_discord_channel_messages(silent=True),
    )

def _extract_mention_id(raw) -> str:
    """Return the numeric user id from a Discord mention, or '' if none found.

    Accepts <@id>, <@!id>, <@&id>, or a bare numeric id. Anything else (including 'Unknown', empty, None) yields ''.
    """
    if not raw:
        return ''
    s = str(raw).strip()
    m = _MENTION_ID_RE.search(s)
    if m:
        return m.group(1)
    if s.isdigit():
        return s
    m = _DIGITS_RE.search(s)
    return m.group(0) if m else ''

def _scrape_record_matches(msg: dict, cached: dict) -> bool:
    """Whether a fresh Discord message would yield the same record as one already cached.

    Used by the scrape's early-stop check to find the boundary between new and stored history
    without going through JSON.
    """
    if not isinstance(cached, dict):
        return False
    fresh = _discord_message_to_record(msg)
    for k in _SCRAPE_DUP_FIELDS:
        if fresh.get(k, '') != cached.get(k, ''):
            return False
    return True

def _discord_message_to_record(msg: dict, name_by_id: dict = None) -> dict:
    """Extract the flat sanction record from a Discord webhook message.

    See `_serialize_discord_message` for the field reference. Split out so the scrape's
    early-stop check can compare messages without a JSON round-trip.
    """
    _ACTION_MAP = [
        ('unban',    'unban'),
        ('ban',      'ban'),
        ('kick',     'kick'),
        ('note',     'note'),
        ('warning',  'note'),
        ('warn',     'note'),
        ('first to', 'ft'),
    ]

    record = {
        'id':            '',
        'timestamp':     '',
        'action':        '',
        'PlayFabID':     '',
        'Username':      '',
        'Reason':        '',
        'Duration':      '',
        'ModeratorID':   '',
        'ModeratorName': '',
    }

    try:
        if not isinstance(msg, dict):
            return record

        record['id']        = str(msg.get('id', '') or '')
        record['timestamp'] = str(msg.get('timestamp', '') or '')

        embeds = msg.get('embeds') or []
        if not isinstance(embeds, list):
            embeds = []

        def _parse_info_value(fvalue: str):
            """Parse newline-delimited 'Key: Value' pairs into record fields."""
            if not fvalue:
                return
            for line in str(fvalue).split('\n'):
                line = line.strip()
                if ':' not in line:
                    continue
                key, _, val = line.partition(':')
                key = _MD_STRIP_RE.sub('', key.strip()).strip().lower()
                val = val.strip().strip('`').strip()

                val = _MD_STRIP_RE.sub('', val).strip()
                if not key:
                    continue
                if key == 'playfabid' and not record['PlayFabID']:
                    record['PlayFabID'] = val
                elif key == 'username' and not record['Username']:
                    record['Username'] = val
                elif key == 'reason' and not record['Reason']:
                    record['Reason'] = val
                elif key == 'duration' and not record['Duration']:
                    record['Duration'] = val

        for emb in embeds:
            if not isinstance(emb, dict):
                continue

            desc = (emb.get('description') or '') + ' ' + (emb.get('title') or '')
            if desc.strip() and not record['action']:

                bold_tokens = [m.group(1).lower() for m in _BOLD_RE.finditer(desc)]
                scan_sources = bold_tokens + [desc.lower()]
                for source in scan_sources:
                    matched = False
                    for key, val in _ACTION_MAP:
                        if key in source:
                            record['action'] = val
                            matched = True
                            break
                    if matched:
                        break

            fields = emb.get('fields') or []
            if not isinstance(fields, list):
                continue

            for field in fields:
                if not isinstance(field, dict):
                    continue
                fname = (field.get('name') or '').strip().lower()
                fvalue = field.get('value')
                if fvalue is None:
                    fvalue = ''

                if fname in ('information', 'results'):
                    _parse_info_value(fvalue)
                elif fname in ('moderator', 'referee'):
                    mid = _extract_mention_id(fvalue)
                    if mid:
                        record['ModeratorID'] = mid
                        if name_by_id and mid in name_by_id:
                            record['ModeratorName'] = name_by_id[mid]
                else:

                    if ':' in str(fvalue) and any(
                        k in str(fvalue).lower()
                        for k in ('playfabid', 'username', 'reason', 'duration')
                    ):
                        _parse_info_value(fvalue)
    except Exception:

        pass

    return record

def _serialize_discord_message(msg: dict, name_by_id: dict = None) -> str:
    """Serialize a Discord webhook message into one flat JSON line.

    Stored fields: id, timestamp, action, PlayFabID, Username, Reason, Duration, ModeratorID, ModeratorName.

    Action is parsed from the bold token in the embed description ("**ban**", "**unban**", ...).
    If `name_by_id` contains the extracted moderator id, `ModeratorName` is baked in so the read path
    never needs a separate cache.

    Tolerant of minor format drift: case-insensitive field names, ** or __ bold markers, surrounding
    markdown on key/value lines. Unexpected structure yields empty fields rather than raising.
    """
    return json.dumps(_discord_message_to_record(msg, name_by_id), ensure_ascii=False)

def get_persisted_value(key: str, default: str = "") -> str:
    return localconfig.get_value(key, default)

def set_persisted_value(key: str, value: str) -> None:
    localconfig.set_value(key, value)

def get_admin_preset(slot: int) -> str:
    return localconfig.get_value(localconfig.admin_preset_key(slot))

def set_admin_preset(slot: int, value: str) -> None:
    localconfig.set_value(localconfig.admin_preset_key(slot), value)

def get_server_preset(slot: int) -> str:
    return localconfig.get_value(localconfig.server_preset_key(slot))

def set_server_preset(slot: int, value: str) -> None:
    localconfig.set_value(localconfig.server_preset_key(slot), value)

def load_theme_preference():
    """Return True for dark, False for light. Defaults to dark. Cached; save_theme_preference() invalidates."""
    global _theme_cache
    if _theme_cache is None:
        val = (get_persisted_value('theme', 'dark') or 'dark').strip().lower()
        _theme_cache = (val != 'light')
    return _theme_cache

def save_theme_preference(is_dark_theme):
    """Persist theme and refresh the module-level cache."""
    global _theme_cache
    _theme_cache = bool(is_dark_theme)
    set_persisted_value('theme', 'dark' if is_dark_theme else 'light')
    _theme_bus.theme_changed.emit(_theme_cache)

def _should_show_post_update_notes() -> bool:
    """True if the autoupdater installed this exe and we haven't shown its release notes yet.

    Detection uses two markers in the autoupdater state file: `installed_local_file_version`
    (written by every updater back to v4.5.4) and `notes_shown_for_local_version` (we write
    this when the dialog is dismissed). We can't use the old `--post-update=` argv flag
    because older updaters don't set it.
    """
    if not getattr(sys, "frozen", False):
        return False
    try:
        from core.autoupdater import _load_state
        st = _load_state()
        installed_v = st.get("installed_local_file_version")
        if not installed_v:
            return False
        return st.get("notes_shown_for_local_version") != installed_v
    except Exception as e:
        print(f"[POST-UPDATE] State check failed: {e}")
        return False

def _mark_post_update_notes_shown() -> None:
    """Persist `notes_shown_for_local_version` so the dialog doesn't appear again for this version."""
    try:
        from core.autoupdater import _load_state, _save_state
        st = _load_state()
        installed_v = st.get("installed_local_file_version")
        if installed_v:
            st["notes_shown_for_local_version"] = installed_v
            _save_state(st)
    except Exception as e:
        print(f"[POST-UPDATE] Failed to persist notes-shown marker: {e}")

def _show_release_notes_dialog(parent):
    from ui.dialogs import _ReleaseNotesFetchBridge
    """Fetch and show the latest GitHub release notes in a modal dialog.

    Fetch runs on a daemon thread; the dialog is built on the main thread when the bridge
    emits `fetched`. Targets `/releases/latest` since the user was just autoupdated to it.
    On fetch failure, falls back to a minimal dialog with a clickable releases-page link.
    """
    import urllib.request
    from PyQt5.QtWidgets import QTextBrowser

    try:
        from core.autoupdater import GITHUB_REPO
    except Exception:
        GITHUB_REPO = "Lionkjgame1219/Chiv2AdminDashboard"

    api_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    web_url = f"https://github.com/{GITHUB_REPO}/releases/latest"

    bridge = _ReleaseNotesFetchBridge(parent)

    def _build_and_show(title, body):
        dlg = QDialog(parent)
        dlg.setWindowTitle(f"What's new — {title}")
        dlg_layout = QVBoxLayout(dlg)
        dlg_layout.setContentsMargins(15, 15, 15, 15)
        dlg_layout.setSpacing(10)

        header = QLabel(f"<h2 style='margin:0'>{title}</h2>")
        dlg_layout.addWidget(header)

        if body is None:
            msg = QLabel(
                "A new version has been installed.<br><br>"
                "Release notes couldn't be fetched right now (you may be offline "
                "or GitHub is unreachable).<br><br>"
                f"You can view them here once you're back online:<br>"
                f'<a href="{web_url}">{web_url}</a>'
            )
            msg.setWordWrap(True)
            msg.setOpenExternalLinks(True)
            msg.setTextInteractionFlags(Qt.TextBrowserInteraction)
            msg.setMinimumWidth(460)
            dlg_layout.addWidget(msg)
        else:
            browser = QTextBrowser()
            browser.setOpenExternalLinks(True)
            text = body if body else "_No release notes provided for this release._"

            try:
                browser.setMarkdown(text)
            except (AttributeError, TypeError):
                browser.setPlainText(text)

            content_width = 640
            doc = browser.document()
            doc.setDocumentMargin(8)
            doc.setTextWidth(content_width)
            doc_height = int(doc.size().height())

            screen = QApplication.primaryScreen()
            max_h = (screen.availableGeometry().height() - 240) if screen else 700
            height = max(160, min(doc_height + 24, max_h))

            browser.setMinimumWidth(content_width + 24)
            browser.setMinimumHeight(height)
            dlg_layout.addWidget(browser)

        btns = QDialogButtonBox(QDialogButtonBox.Ok)
        btns.accepted.connect(dlg.accept)
        dlg_layout.addWidget(btns)

        dlg.adjustSize()
        dlg.exec_()

        _mark_post_update_notes_shown()
        bridge.deleteLater()

    bridge.fetched.connect(_build_and_show, Qt.QueuedConnection)

    def _fetch():
        body = None
        title = "Latest release"
        try:
            req = urllib.request.Request(
                api_url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "Chiv2AdminDashboard",
                },
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            title = data.get("name") or data.get("tag_name") or title
            body = (data.get("body") or "").strip()
        except Exception as e:
            print(f"[POST-UPDATE] Failed to fetch release notes: {e}")
        bridge.fetched.emit(str(title), body)

    threading.Thread(target=_fetch, name="release-notes-fetch", daemon=True).start()

def _run_first_time_setup_flow(window):
    """Walk a first-launch user through the four optional Discord config prompts, then open
    the welcome guide.

    Each of webhook / user ID / bot token / channel ID is shown sequentially using the same
    methods as the dashboard's settings buttons. The user can fill any combination or cancel
    them all — Discord setup is optional and the welcome guide always opens at the end.

    Once this function finishes, `first_time_guide_shown` is flipped to 'true' so the flow
    never runs again. If the user closes the app mid-flow, the flag stays 'pending' and the
    flow resumes from the start on next launch.
    """
    try:
        window.configure_discord_webhook()
        window.configure_discord_user_id()
        window.configure_discord_bot_token()
        window.configure_discord_channel_id()
    except Exception as e:
        print(f"[STARTUP] First-time setup flow failed: {e}")
    finally:
        set_persisted_value('first_time_guide_shown', 'true')
        try:
            _show_first_time_guide(window)
        except Exception as e:
            print(f"[STARTUP] First-time guide dialog failed: {e}")

def _show_first_time_guide(parent):
    """Modal welcome dialog shown on the very first launch (no localconfig file).

    Mirrors `_show_release_notes_dialog` so styling stays consistent: a QTextBrowser
    rendering Markdown, sized to fit the content up to the screen height.
    """
    from PyQt5.QtWidgets import QTextBrowser

    dlg = QDialog(parent)
    dlg.setWindowTitle("First time guide")
    dlg_layout = QVBoxLayout(dlg)
    dlg_layout.setContentsMargins(15, 15, 15, 15)
    dlg_layout.setSpacing(10)

    browser = QTextBrowser()
    browser.setOpenExternalLinks(True)
    try:
        browser.setMarkdown(FIRST_TIME_GUIDE_MARKDOWN)
    except (AttributeError, TypeError):
        browser.setPlainText(FIRST_TIME_GUIDE_MARKDOWN)

    content_width = 640
    doc = browser.document()
    doc.setDocumentMargin(8)
    doc.setTextWidth(content_width)
    doc_height = int(doc.size().height())

    screen = QApplication.primaryScreen()
    max_h = (screen.availableGeometry().height() - 240) if screen else 700
    height = max(160, min(doc_height + 24, max_h))

    browser.setMinimumWidth(content_width + 24)
    browser.setMinimumHeight(height)
    dlg_layout.addWidget(browser)

    btns = QDialogButtonBox(QDialogButtonBox.Ok)
    btns.accepted.connect(dlg.accept)
    dlg_layout.addWidget(btns)

    dlg.adjustSize()
    dlg.exec_()

__all__ = [name for name in globals() if not name.startswith("__")]
