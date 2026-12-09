from __future__ import annotations

UI_PAD_OUTER   = 18

UI_PAD_SECTION = 12

UI_PAD_INNER   = 8

UI_PAD_TIGHT   = 6

UI_SPACING_SECTION = 14

UI_SPACING_INNER   = 8

UI_RADIUS       = 6

UI_RADIUS_SMALL = 4

UI_ACCENT            = '#6487D7'

UI_ACCENT_HOVER      = '#7899E4'

UI_ACCENT_PRESSED    = '#5274C4'

UI_COLOR_BAN    = '#e74c3c'

UI_COLOR_KICK   = '#f39c12'

UI_COLOR_WARN   = '#d4ac0d'

UI_COLOR_UNBAN  = '#2ecc71'

UI_COLOR_INFO   = '#3498db'

UI_COLOR_MUTED  = '#95a5a6'

UI_STATUS_OK      = '#27ae60'

UI_STATUS_WARN    = '#d4901a'

UI_STATUS_DANGER  = '#c0392b'

def _build_stylesheet(palette: dict) -> str:
    """Build the app-wide QSS from a palette. Both themes share the same structure — only colours differ."""
    p = palette
    return f"""

    QWidget {{
        background-color: {p['bg']};
        color: {p['fg']};
        selection-background-color: {p['accent']};
        selection-color: #ffffff;
    }}
    QDialog, QMessageBox, QInputDialog {{
        background-color: {p['bg']};
        color: {p['fg']};
    }}

    QLabel#NavigationBrand {{
        color: {p['fg_muted']};
        font-size: 11px;
        font-weight: 800;
    }}
    QMenu {{
        background-color: {p['surface']};
        color: {p['fg']};
        border: 1px solid {p['border']};
        border-radius: 9px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 9px 24px;
        border-radius: 6px;
    }}
    QMenu::item:selected {{
        background-color: {p['accent']};
        color: #ffffff;
    }}
    QToolButton {{
        background-color: {p['surface_alt']};
        color: {p['fg']};
        border: 1px solid {p['border']};
        border-radius: 9px;
        padding: 9px 16px;
        font-weight: 700;
    }}
    QToolButton:hover {{
        border-color: {p['accent']};
        background-color: {p['btn_bg_hover']};
    }}

    QGroupBox {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS}px;
        margin-top: 14px;
        padding: 14px 10px 10px 10px;
        font-weight: 600;
        color: {p['fg']};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 12px;
        padding: 0 6px;
        color: {p['fg_muted']};
        background-color: {p['surface']};
    }}

    QPushButton {{
        background-color: {p['btn_bg']};
        border: 1px solid {p['btn_border']};
        border-radius: {UI_RADIUS_SMALL}px;
        padding: 7px 14px;
        color: {p['fg']};
        font-weight: 600;
        min-height: 20px;
    }}
    QPushButton:hover {{
        background-color: {p['btn_bg_hover']};
        border: 1px solid {p['btn_border_hover']};
    }}
    QPushButton:pressed {{
        background-color: {p['btn_bg_pressed']};
    }}
    QPushButton:focus {{
        outline: none;
        border: 1px solid {p['accent']};
    }}
    QPushButton:disabled {{
        background-color: {p['btn_bg_disabled']};
        color: {p['fg_disabled']};
        border: 1px solid {p['border']};
    }}

    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
        background-color: {p['input_bg']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS_SMALL}px;
        padding: 6px 8px;
        color: {p['fg']};
        selection-background-color: {p['accent']};
        selection-color: #ffffff;
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
    QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
        border: 1px solid {p['accent']};
    }}
    QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{
        background-color: {p['input_bg_disabled']};
        color: {p['fg_disabled']};
    }}
    QLineEdit[readOnly="true"] {{
        background-color: {p['input_bg_readonly']};
        color: {p['fg_muted']};
    }}

    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        selection-background-color: {p['accent']};
        selection-color: #ffffff;
    }}

    QCheckBox {{
        spacing: 8px;
        color: {p['fg']};
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border: 1px solid {p['border']};
        border-radius: 3px;
        background-color: {p['input_bg']};
    }}
    QCheckBox::indicator:hover {{
        border: 1px solid {p['accent']};
    }}
    QCheckBox::indicator:checked {{
        background-color: {p['accent']};
        border: 1px solid {p['accent']};
        image: none;
    }}
    QCheckBox::indicator:disabled {{
        background-color: {p['input_bg_disabled']};
        border: 1px solid {p['border']};
    }}

    QLabel {{
        color: {p['fg']};
        background-color: transparent;
    }}

    QListWidget {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS_SMALL}px;
        color: {p['fg']};
        selection-background-color: {p['accent']};
        selection-color: #ffffff;
        alternate-background-color: {p['surface_alt']};
        outline: 0;
    }}
    QListWidget::item {{
        padding: 7px 8px;
        border-bottom: 1px solid {p['row_sep']};
    }}
    QListWidget::item:selected {{
        background-color: {p['accent']};
        color: #ffffff;
    }}
    QListWidget::item:hover {{
        background-color: {p['row_hover']};
    }}

    QTableView, QTableWidget {{
        background-color: {p['surface']};
        alternate-background-color: {p['surface_alt']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS_SMALL}px;
        color: {p['fg']};
        gridline-color: {p['row_sep']};
        selection-background-color: {p['accent']};
        selection-color: #ffffff;
        outline: 0;
    }}
    QTableView::item, QTableWidget::item {{
        padding: 4px 6px;
        border: none;
    }}
    QTableView::item:selected, QTableWidget::item:selected {{
        background-color: {p['accent']};
        color: #ffffff;
    }}
    QTableView::item:hover, QTableWidget::item:hover {{
        background-color: {p['row_hover']};
    }}
    QHeaderView {{
        background-color: {p['surface_alt']};
        border: none;
    }}
    QHeaderView::section {{
        background-color: {p['surface_alt']};
        color: {p['fg_muted']};
        padding: 6px 8px;
        border: none;
        border-right: 1px solid {p['row_sep']};
        border-bottom: 1px solid {p['border']};
        font-weight: 600;
    }}
    QHeaderView::section:last {{
        border-right: none;
    }}
    QHeaderView::section:hover {{
        background-color: {p['row_hover']};
        color: {p['fg']};
    }}
    QTableCornerButton::section {{
        background-color: {p['surface_alt']};
        border: none;
        border-right: 1px solid {p['row_sep']};
        border-bottom: 1px solid {p['border']};
    }}

    QProgressBar {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS_SMALL}px;
        text-align: center;
        color: {p['fg']};
        min-height: 18px;
    }}
    QProgressBar::chunk {{
        background-color: {p['accent']};
        border-radius: 3px;
    }}

    QDialogButtonBox {{
        button-layout: 2;
    }}
    QDialogButtonBox QPushButton {{
        min-width: 96px;
    }}
    QMessageBox QPushButton {{
        min-width: 80px;
        min-height: 26px;
    }}

    QToolTip {{
        background-color: {p['tooltip_bg']};
        color: {p['tooltip_fg']};
        border: 1px solid {p['border']};
        border-radius: {UI_RADIUS_SMALL}px;
        padding: 5px 8px;
    }}

    QScrollBar:vertical {{
        background-color: {p['scroll_track']};
        width: 11px;
        border-radius: 5px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background-color: {p['scroll_handle']};
        border-radius: 5px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {p['scroll_handle_hover']};
    }}
    QScrollBar:horizontal {{
        background-color: {p['scroll_track']};
        height: 11px;
        border-radius: 5px;
        margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background-color: {p['scroll_handle']};
        border-radius: 5px;
        min-width: 24px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background-color: {p['scroll_handle_hover']};
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        border: none;
        background: none;
        width: 0;
        height: 0;
    }}
    QScrollBar::add-page, QScrollBar::sub-page {{
        background: none;
    }}

    QScrollArea {{
        background-color: transparent;
        border: none;
    }}
    """

def apply_dark_theme(app):
    """Apply the dark theme to the whole app."""
    palette = {
        'bg':                   '#43347D',
        'surface':              '#293649',
        'surface_alt':          '#334258',
        'border':               '#3D4D63',
        'row_sep':              '#34445A',
        'row_hover':            '#35465E',
        'fg':                   '#E8EDF5',
        'fg_muted':             '#AAB8CC',
        'fg_disabled':          '#718198',
        'accent':               UI_ACCENT,
        'btn_bg':               '#33445B',
        'btn_bg_hover':         '#405570',
        'btn_bg_pressed':       '#29394E',
        'btn_bg_disabled':      '#273548',
        'btn_border':           '#465A75',
        'btn_border_hover':     '#6487D7',
        'input_bg':             '#263548',
        'input_bg_disabled':    '#263246',
        'input_bg_readonly':    '#2B3A50',
        'tooltip_bg':           '#182230',
        'tooltip_fg':           '#E8EDF5',
        'scroll_track':         '#293649',
        'scroll_handle':        '#526783',
        'scroll_handle_hover':  '#7189A8',
    }
    app.setStyleSheet(_build_stylesheet(palette))

def apply_light_theme(app):
    """Apply the light theme to the whole app."""
    palette = {
        'bg':                   '#F2F5FA',
        'surface':              '#FFFFFF',
        'surface_alt':          '#EAF0F8',
        'border':               '#D8E1ED',
        'row_sep':              '#E5EBF3',
        'row_hover':            '#EAF0F8',
        'fg':                   '#26364A',
        'fg_muted':             '#64758B',
        'fg_disabled':          '#9AA8B8',
        'accent':               UI_ACCENT,
        'btn_bg':               '#ffffff',
        'btn_bg_hover':         '#EAF0F8',
        'btn_bg_pressed':       '#DCE5F1',
        'btn_bg_disabled':      '#f6f7f8',
        'btn_border':           '#D3DDE9',
        'btn_border_hover':     '#8EA6C8',
        'input_bg':             '#FFFFFF',
        'input_bg_disabled':    '#EEF2F7',
        'input_bg_readonly':    '#f7f8fa',
        'tooltip_bg':           '#26364A',
        'tooltip_fg':           '#ffffff',
        'scroll_track':         '#E7EDF5',
        'scroll_handle':        '#B7C5D7',
        'scroll_handle_hover':  '#91A4BC',
    }
    app.setStyleSheet(_build_stylesheet(palette))

__all__ = [name for name in globals() if not name.startswith("__")]
