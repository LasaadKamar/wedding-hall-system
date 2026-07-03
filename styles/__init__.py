"""
Style loader for Wedding Hall Management System.

Color tokens are generated here (light vs dark) and prepended as a :root
block before the static main.css, which only ever references var(--...).
"""
import os

_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.css")

_LIGHT_TOKENS = {
    "--bg-primary": "#FAFAFA",
    "--surface-1": "#FFFFFF",
    "--surface-2": "#F4F4F5",
    "--surface-glass": "rgba(255, 255, 255, 0.7)",
    "--border-subtle": "rgba(0, 0, 0, 0.06)",
    "--border-default": "rgba(0, 0, 0, 0.12)",
    "--border-strong": "rgba(0, 0, 0, 0.18)",
    "--text-primary": "#0A0A0A",
    "--text-secondary": "#52525B",
    "--text-tertiary": "#71717A",
    "--text-quaternary": "#A1A1AA",
    "--success": "#10B981",
    "--success-bg": "#ECFDF5",
    "--success-text": "#065F46",
    "--warning": "#F59E0B",
    "--warning-bg": "#FFFBEB",
    "--warning-text": "#92400E",
    "--danger": "#EF4444",
    "--danger-bg": "#FEF2F2",
    "--danger-text": "#991B1B",
    "--info": "#3B82F6",
    "--info-bg": "#EFF6FF",
    "--aurora-1": "hsla(45, 100%, 74%, 0.16)",
    "--aurora-2": "hsla(340, 100%, 74%, 0.10)",
    "--aurora-3": "hsla(280, 100%, 74%, 0.10)",
    "--aurora-4": "hsla(20, 100%, 74%, 0.10)",
}

_DARK_TOKENS = {
    "--bg-primary": "#0A0A0A",
    "--surface-1": "#18181B",
    "--surface-2": "#27272A",
    "--surface-glass": "rgba(24, 24, 27, 0.7)",
    "--border-subtle": "rgba(255, 255, 255, 0.08)",
    "--border-default": "rgba(255, 255, 255, 0.16)",
    "--border-strong": "rgba(255, 255, 255, 0.24)",
    "--text-primary": "#FAFAFA",
    "--text-secondary": "#D4D4D8",
    "--text-tertiary": "#A1A1AA",
    "--text-quaternary": "#71717A",
    "--success": "#34D399",
    "--success-bg": "rgba(16, 185, 129, 0.15)",
    "--success-text": "#6EE7B7",
    "--warning": "#FBBF24",
    "--warning-bg": "rgba(245, 158, 11, 0.15)",
    "--warning-text": "#FCD34D",
    "--danger": "#F87171",
    "--danger-bg": "rgba(239, 68, 68, 0.15)",
    "--danger-text": "#FCA5A5",
    "--info": "#60A5FA",
    "--info-bg": "rgba(59, 130, 246, 0.15)",
    "--aurora-1": "hsla(45, 100%, 60%, 0.10)",
    "--aurora-2": "hsla(340, 100%, 60%, 0.08)",
    "--aurora-3": "hsla(280, 100%, 65%, 0.08)",
    "--aurora-4": "hsla(20, 100%, 60%, 0.07)",
}

# Shared across both themes
_COMMON_TOKENS = {
    "--gold-100": "#FEF3C7",
    "--gold-500": "#D4AF37",
    "--gold-600": "#B7973A",
    "--gradient-primary": "linear-gradient(135deg, #D4AF37 0%, #E8C766 100%)",
}


def _build_root_block(dark):
    tokens = dict(_DARK_TOKENS if dark else _LIGHT_TOKENS)
    tokens.update(_COMMON_TOKENS)
    lines = "\n".join(f"    {k}: {v};" for k, v in tokens.items())
    return f":root {{\n{lines}\n}}\n"


def get_custom_css(dark=False):
    with open(_CSS_PATH, "r", encoding="utf-8") as f:
        css = f.read()
    return f"<style>\n{_build_root_block(dark)}\n{css}\n</style>"


def page_header(title_ar, subtitle_fr=""):
    return f"""
    <div class="wh-header-banner">
        <h1>{title_ar}</h1>
        {f'<p>{subtitle_fr}</p>' if subtitle_fr else ''}
    </div>
    """
