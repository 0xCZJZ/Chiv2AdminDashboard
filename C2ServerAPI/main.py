# -*- coding: utf-8 -*-
"""Application entry point with persistent startup diagnostics."""
import os
import sys
import traceback
from datetime import datetime

def _startup_log_path():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "Chiv2AdminDashboard")
    try:
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, "startup.log")
    except Exception:
        return os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "startup.log")

_STARTUP_LOG = _startup_log_path()

def _log_startup(message):
    try:
        with open(_STARTUP_LOG, "a", encoding="utf-8") as stream:
            stream.write(f"[{datetime.now().isoformat(timespec='seconds')}] {message}\n")
            stream.flush()
    except Exception:
        pass

def _log_exception(context, exc_type=None, exc=None, tb=None):
    try:
        with open(_STARTUP_LOG, "a", encoding="utf-8") as stream:
            stream.write(f"\n===== {context} =====\n")
            traceback.print_exception(exc_type or type(exc), exc, tb or getattr(exc, "__traceback__", None), file=stream)
            stream.flush()
    except Exception:
        pass

def _show_startup_error(message):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            0,
            f"{message}\n\nDiagnostic : {_STARTUP_LOG}",
            "Chiv2 Admin Dashboard - erreur au démarrage",
            0x10,
        )
    except Exception:
        pass

_log_startup("=== Lancement ===")
_log_startup(f"Python={sys.version}; frozen={bool(getattr(sys, 'frozen', False))}")
sys.excepthook = lambda et, ev, tb: (_log_exception("Exception non gérée", et, ev, tb), _show_startup_error(str(ev)))

try:
    import sys
    import os
    from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QLabel, QProgressBar
    from PyQt5.QtCore import QTimer
    from ui.shared import *
    from ui.dialogs import InstantToolTipFilter
    from ui.forms import ChivalryWaitingDialog
    from ui.main_window import AdminDashboard
    from core import autoupdater
except Exception as _import_error:
    _log_exception("Erreur pendant les imports", type(_import_error), _import_error, _import_error.__traceback__)
    _show_startup_error(str(_import_error))
    raise


def main():
    _log_startup("Entrée dans main()")

    is_first_launch = not localconfig.exists()

    try:
        if "--apply-update" in sys.argv:
            if autoupdater.handle_update_flow():
                sys.exit(0)
    except Exception:

        if "--apply-update" in sys.argv:
            sys.exit(0)

    _log_startup("Création de QApplication")
    app = QApplication(sys.argv)
    _log_startup("QApplication créée")

    update_dialog = None
    update_label = None
    try:
        is_frozen = bool(getattr(sys, "frozen", False))
        if is_frozen and ("--skip-update" not in sys.argv):
            update_dialog = QDialog()
            update_dialog.setWindowTitle("AdminDashboard")
            update_dialog.setFixedSize(460, 130)

            layout = QVBoxLayout(update_dialog)
            update_label = QLabel("Checking for updates...")
            update_label.setWordWrap(True)
            bar = QProgressBar()
            bar.setRange(0, 0)
            layout.addWidget(update_label)
            layout.addWidget(bar)
            update_dialog.show()
            app.processEvents()

            def _update_status(msg: str) -> None:
                if update_label is not None:
                    update_label.setText(str(msg))
                app.processEvents()

            from core import autoupdater
            _log_startup("Vérification des mises à jour")
            if autoupdater.handle_update_flow(status_callback=lambda msg: (_log_startup("[UPDATE] " + str(msg)), _update_status(msg))):
                try:
                    app.processEvents()
                except Exception:
                    pass
                sys.exit(0)
    except Exception as e:
        _log_exception("Erreur du module de mise a jour (ignoree)", type(e), e, e.__traceback__)
        try:
            print(f"[UPDATE] Auto-update skipped/failed: {e}")
        except Exception:
            pass
    finally:
        try:
            if update_dialog is not None:
                update_dialog.close()
                app.processEvents()
        except Exception:
            pass

    app._instant_tt = InstantToolTipFilter(delay_ms=300)
    app.installEventFilter(app._instant_tt)

    is_dark_theme = load_theme_preference()
    if is_dark_theme:
        apply_dark_theme(app)
    else:
        apply_light_theme(app)

    _warm_log_cache_async()

    _log_startup("Thème et cache initialisés")
    if "--no-wait" not in sys.argv and not check_chivalry_window():
        _log_startup("Chivalry 2 non détecté : ouverture de la fenêtre d’attente")
        waiting_dialog = ChivalryWaitingDialog()
        result = waiting_dialog.exec_()
        if result == QDialog.Rejected:
            _log_startup("Fenêtre d’attente fermée par l’utilisateur ; arrêt normal")
            sys.exit(0)
        _log_startup("Fenêtre d’attente validée")

    import core.wehbooks as wehbooks
    webhook_initialized = wehbooks.initialize_webhook()
    if webhook_initialized:
        print("[STARTUP] Discord webhook(s) initialized successfully")
    else:
        print("[STARTUP] Discord webhooks not configured or failed to initialize")

    if os.path.exists(DISCORD_LOG_FILE):
        print("[STARTUP] Discord logs history file found — parsing in background")
    else:
        print("[STARTUP] Discord logs history file not found — will be created on first scrape")

    _log_startup("Création de la fenêtre principale")
    window = AdminDashboard()
    _log_startup("Fenêtre principale créée")
    window.show()

    _schedule_silent_discord_scrape(window)

    if _should_show_post_update_notes():
        try:
            _show_release_notes_dialog(window)
        except Exception as e:
            print(f"[POST-UPDATE] Release notes dialog failed: {e}")

    if is_first_launch and get_persisted_value('first_time_guide_shown', '') == '':
        set_persisted_value('first_time_guide_shown', 'pending')

    if get_persisted_value('first_time_guide_shown', '') == 'pending':

        QTimer.singleShot(0, lambda: _run_first_time_setup_flow(window))

    _log_startup("Entrée dans la boucle Qt")
    exit_code = app.exec_()
    _log_startup(f"Fermeture de la boucle Qt : code={exit_code}")
    sys.exit(exit_code)

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as _startup_error:
        _log_exception("Erreur fatale dans main()", type(_startup_error), _startup_error, _startup_error.__traceback__)
        _show_startup_error(str(_startup_error))
        raise
