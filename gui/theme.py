"""
gui/theme.py - Hệ thống màu sắc Light/Dark Mode, QSS toàn cục và các helper định dạng.

Bảng màu chuẩn dựa trên palette:
  #00171F (Deep Abyss) · #003459 (Prussian Blue) · #007EA7 (Cerulean)
  #00A8E8 (Vivid Sky Blue) · #E6F9FF (Ice Cyan)
"""

from dataclasses import dataclass
import hashlib
from typing import Tuple


@dataclass(frozen=True)
class ThemePalette:
    """Bộ token màu sắc nhất quán cho toàn bộ ứng dụng."""

    mode: str
    bg_app: str
    bg_sidebar: str
    bg_surface: str
    bg_surface_alt: str
    bg_chat_canvas: str
    bg_hover: str
    bg_selected: str
    border: str
    border_strong: str

    text_primary: str
    text_secondary: str
    text_muted: str

    accent: str
    accent_bright: str
    accent_dark: str

    bubble_out_start: str
    bubble_out_end: str
    bubble_out_text: str
    bubble_out_time: str
    bubble_in_bg: str
    bubble_in_border: str
    bubble_in_text: str

    status_online: str
    status_away: str
    status_offline: str

    badge_bg: str
    badge_text: str

    error: str
    success: str
    warning: str
    info: str

    scrollbar_handle: str
    scrollbar_hover: str

    drawer_bg: str
    drawer_text: str

    banner_warn_bg: str
    banner_warn_border: str
    banner_warn_text: str

    overlay_rgba: Tuple[int, int, int, int]
    shadow_rgba: str


LIGHT_PALETTE = ThemePalette(
    mode="light",
    bg_app="#F5FBFE",
    bg_sidebar="#FFFFFF",
    bg_surface="#FFFFFF",
    bg_surface_alt="#E6F9FF",
    bg_chat_canvas="#F0F9FC",
    bg_hover="#EDF8FC",
    bg_selected="#E6F9FF",
    border="#D0E8F2",
    border_strong="#9BD2E8",
    text_primary="#00171F",
    text_secondary="#35596B",
    text_muted="#638496",
    accent="#007EA7",
    accent_bright="#00A8E8",
    accent_dark="#003459",
    bubble_out_start="#007EA7",
    bubble_out_end="#00A8E8",
    bubble_out_text="#FFFFFF",
    bubble_out_time="#DFF6FF",
    bubble_in_bg="#FFFFFF",
    bubble_in_border="#CBE7F2",
    bubble_in_text="#00171F",
    status_online="#10B981",
    status_away="#F59E0B",
    status_offline="#94A3B8",
    badge_bg="#E11D48",
    badge_text="#FFFFFF",
    error="#E11D48",
    success="#059669",
    warning="#D97706",
    info="#007EA7",
    scrollbar_handle="#B8DCEB",
    scrollbar_hover="#007EA7",
    drawer_bg="#FFFFFF",
    drawer_text="#00171F",
    banner_warn_bg="#FFFBEB",
    banner_warn_border="#FDE68A",
    banner_warn_text="#92400E",
    overlay_rgba=(240, 249, 252, 232),
    shadow_rgba="rgba(0, 23, 31, 0.08)",
)

DARK_PALETTE = ThemePalette(
    mode="dark",
    bg_app="#00171F",
    bg_sidebar="#002233",
    bg_surface="#002A42",
    bg_surface_alt="#003459",
    bg_chat_canvas="#00171F",
    bg_hover="#002F49",
    bg_selected="#003459",
    border="#0A4668",
    border_strong="#0E618F",
    text_primary="#E6F9FF",
    text_secondary="#9EC8DC",
    text_muted="#6D9BB3",
    accent="#00A8E8",
    accent_bright="#00A8E8",
    accent_dark="#003459",
    bubble_out_start="#007EA7",
    bubble_out_end="#00A8E8",
    bubble_out_text="#FFFFFF",
    bubble_out_time="#DFF6FF",
    bubble_in_bg="#003459",
    bubble_in_border="#0A4D75",
    bubble_in_text="#E6F9FF",
    status_online="#34D399",
    status_away="#FBBF24",
    status_offline="#64748B",
    badge_bg="#FB7185",
    badge_text="#00171F",
    error="#FB7185",
    success="#34D399",
    warning="#FBBF24",
    info="#00A8E8",
    scrollbar_handle="#0D4E73",
    scrollbar_hover="#00A8E8",
    drawer_bg="#001E2C",
    drawer_text="#E6F9FF",
    banner_warn_bg="#2B210B",
    banner_warn_border="#78530E",
    banner_warn_text="#FDE68A",
    overlay_rgba=(0, 23, 31, 232),
    shadow_rgba="rgba(0, 0, 0, 0.35)",
)


def get_palette(mode: str) -> ThemePalette:
    """Trả về ThemePalette tương ứng ('light' hoặc 'dark')."""
    if str(mode).lower() == "dark":
        return DARK_PALETTE
    return LIGHT_PALETTE


_AVATAR_GRADIENTS: Tuple[Tuple[str, str], ...] = (
    ("#007EA7", "#00A8E8"),  # Cerulean -> Vivid Sky
    ("#003459", "#007EA7"),  # Prussian -> Cerulean
    ("#0D9488", "#2DD4BF"),  # Teal -> Mint
    ("#0284C7", "#38BDF8"),  # Ocean -> Sky
    ("#2563EB", "#60A5FA"),  # Cobalt -> Blue
    ("#4F46E5", "#818CF8"),  # Indigo -> Periwinkle
    ("#7C3AED", "#A78BFA"),  # Violet -> Lavender
    ("#DB2777", "#F472B6"),  # Rose -> Pink
    ("#EA580C", "#FB923C"),  # Amber-Coral -> Peach
    ("#059669", "#34D399"),  # Emerald -> Jade
)


def avatar_colors_for_name(name: str) -> Tuple[str, str]:
    """Chọn cặp màu gradient ổn định theo tên bằng MD5 (không phụ thuộc PYTHONHASHSEED)."""
    digest = hashlib.md5(name.strip().lower().encode("utf-8")).digest()
    idx = digest[0] % len(_AVATAR_GRADIENTS)
    return _AVATAR_GRADIENTS[idx]


def format_bytes(num_bytes: int) -> str:
    """Định dạng kích thước byte thành chuỗi dễ đọc (B, KB, MB, GB)."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.2f} {unit}" if unit in ("MB", "GB", "TB") else f"{size:.1f} {unit}"
        size /= 1024.0
    return "0 B"


def build_stylesheet(p: ThemePalette) -> str:
    """Sinh QSS toàn cục đồng bộ theo ThemePalette."""
    return f"""
QMainWindow {{
    background-color: {p.bg_app};
}}

QWidget {{
    font-family: "Segoe UI", "Inter", "SF Pro Display", Roboto, sans-serif;
    font-size: 13px;
    color: {p.text_primary};
}}

QLabel {{
    background: transparent;
}}

QSplitter::handle {{
    background-color: {p.border};
}}

QSplitter::handle:hover {{
    background-color: {p.accent_bright};
}}

/* Thanh cuộn mảnh hiện đại */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 4px 1px 4px 1px;
}}

QScrollBar::handle:vertical {{
    background: {p.scrollbar_handle};
    border-radius: 3px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: {p.scrollbar_hover};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {{
    height: 0px;
    background: none;
    border: none;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
    margin: 1px 4px 1px 4px;
}}

QScrollBar::handle:horizontal {{
    background: {p.scrollbar_handle};
    border-radius: 3px;
    min-width: 28px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {p.scrollbar_hover};
}}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {{
    width: 0px;
    background: none;
    border: none;
}}

/* Tooltip & Menu */
QToolTip {{
    background-color: {p.accent_dark};
    color: #E6F9FF;
    border: 1px solid {p.accent};
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}}

QMenu {{
    background-color: {p.bg_surface};
    color: {p.text_primary};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 14px;
    border-radius: 6px;
}}

QMenu::item:selected {{
    background-color: {p.bg_selected};
    color: {p.accent};
}}

/* Sidebar & Profile */
#MainSidebar {{
    background-color: {p.bg_sidebar};
}}

#ProfileCard {{
    background-color: {p.bg_surface_alt};
    border: 1px solid {p.border};
    border-radius: 12px;
}}

#UserDisplayName {{
    font-size: 14px;
    font-weight: 700;
    color: {p.text_primary};
}}

#NetworkAddressBadge {{
    font-size: 11px;
    color: {p.text_secondary};
    background-color: {p.bg_surface};
    border: 1px solid {p.border};
    border-radius: 6px;
    padding: 2px 7px;
}}

QComboBox#StatusCombo {{
    background-color: {p.bg_surface};
    color: {p.text_primary};
    border: 1px solid {p.border};
    border-radius: 7px;
    padding: 2px 24px 2px 7px;
    font-size: 12px;
    font-weight: 500;
    min-height: 22px;
    min-width: 82px;
}}

QComboBox#StatusCombo:hover {{
    border-color: {p.accent_bright};
}}

QComboBox#StatusCombo::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox#StatusCombo::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
}}

QComboBox#StatusCombo QAbstractItemView {{
    background-color: {p.bg_surface};
    color: {p.text_primary};
    border: 1px solid {p.border};
    border-radius: 8px;
    selection-background-color: {p.bg_selected};
    selection-color: {p.text_primary};
    outline: none;
}}

QPushButton#IconToolBtn {{
    background-color: {p.bg_surface};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 5px 8px;
    color: {p.text_secondary};
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#IconToolBtn:hover {{
    background-color: {p.bg_hover};
    border-color: {p.accent_bright};
    color: {p.accent};
}}

QPushButton#IconToolBtn[active="true"] {{
    background-color: {p.bg_selected};
    border-color: {p.accent};
    color: {p.accent};
}}

#SidebarSectionLabel {{
    font-size: 11px;
    font-weight: 700;
    color: {p.text_muted};
    letter-spacing: 0.5px;
}}

#SearchBoxFrame {{
    background-color: {p.bg_app};
    border: 1px solid {p.border};
    border-radius: 9px;
}}

#SearchBoxFrame:hover {{
    border-color: {p.border_strong};
}}

QLineEdit#PeerSearchInput {{
    background: transparent;
    border: none;
    color: {p.text_primary};
    font-size: 12.5px;
    padding: 4px 2px;
}}

QScrollArea#PeerScrollArea,
QScrollArea#ChatScrollArea {{
    background: transparent;
    border: none;
}}

#PeerListContainer {{
    background: transparent;
}}

#EmptyPeerHint {{
    color: {p.text_muted};
    font-size: 12.5px;
}}

/* Chat Workspace */
#ChatWorkspace {{
    background-color: {p.bg_chat_canvas};
}}

#ChatHeader {{
    background-color: {p.bg_surface};
    border-bottom: 1px solid {p.border};
}}

#ChatTargetName {{
    font-size: 15px;
    font-weight: 700;
    color: {p.text_primary};
}}

#ChatTargetSub {{
    font-size: 12px;
    color: {p.text_secondary};
}}

#StatusPill {{
    border-radius: 10px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 600;
}}

QPushButton#HeaderActionBtn {{
    background-color: {p.bg_surface_alt};
    color: {p.accent};
    border: 1px solid {p.border};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12.5px;
    font-weight: 600;
}}

QPushButton#HeaderActionBtn:hover {{
    background-color: {p.accent};
    color: #FFFFFF;
    border-color: {p.accent};
}}

QPushButton#HeaderActionBtn:disabled {{
    background-color: {p.bg_app};
    color: {p.text_muted};
    border-color: {p.border};
}}

#OfflineBanner {{
    background-color: {p.banner_warn_bg};
    border-bottom: 1px solid {p.banner_warn_border};
}}

#OfflineBannerText {{
    color: {p.banner_warn_text};
    font-size: 12px;
    font-weight: 500;
}}

#ChatCanvasContainer {{
    background-color: {p.bg_chat_canvas};
}}

QPushButton#ScrollBottomBtn {{
    background-color: {p.bg_surface};
    color: {p.accent};
    border: 1px solid {p.border_strong};
    border-radius: 16px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#ScrollBottomBtn:hover {{
    background-color: {p.bg_surface_alt};
    border-color: {p.accent_bright};
}}
"""
