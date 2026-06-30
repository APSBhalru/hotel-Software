"""Shared UI constants and color palette."""

APP_FONT = ("Segoe UI", 10)
HEADING_FONT = ("Segoe UI", 14, "bold")

class SafeColorDict(dict):
    """Dictionary that returns a fallback color if a key is missing to prevent crashes."""
    def __getitem__(self, key):
        if key not in self:
            return "#808080"  # Default fallback grey
        return super().__getitem__(key)

CLR = SafeColorDict({
    # Professional, accounting-oriented palette
    "menubar_bg": "#102840",     # deep navy for strong header
    "menubar_fg": "#FFFFFF",
    "menu_hover": "#2B6F8F",
    "menu_active": "#2B6F8F",
    "dropdown_bg": "#FFFFFF",
    "dropdown_fg": "#22303A",
    "dropdown_hover": "#F2F6F8",
    "separator": "#D6DFE6",
    "header_bg": "#102840",
    "content_bg": "#F7F9FB",
    "white": "#FFFFFF",
    "text_light": "#72808A",
    "text_dark": "#16232B",
    "accent": "#2B6F8F",        # muted teal
    "success": "#1F8A70",
    "warning": "#D49A2A",
    "danger": "#B83B3B",
    "border": "#D6DFE6",
    "input_bg": "#FFFFFF",
    "hdr": "#102840",
    "bg": "#F7F9FB",
    "dark": "#16232B",
    "muted": "#72808A",
    "input": "#FFFFFF",
    "dis_bg": "#ECEFF1",
    "dis_fg": "#9AA3A9",
    "yellow": "#D49A2A",
    "green": "#1F8A70",
    "blue": "#2B6F8F",
    "red": "#B83B3B",
    "alt": "#F3F7F9",
    "header": "#102840",
    "text": "#16232B",
})
