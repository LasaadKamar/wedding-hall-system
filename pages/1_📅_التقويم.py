"""
التقويم - Calendar page (MAIN interface)
"""
from components.calendar_view import render_calendar_page
from components.keyboard_shortcuts import inject_keyboard_shortcuts
from components.layout import setup_page

setup_page("التقويم", "📅")
inject_keyboard_shortcuts()
render_calendar_page()
