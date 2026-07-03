"""
Wedding Hall Management System - نظام إدارة قاعة الأفراح
Main entry point: renders the calendar directly (the main interface).

Note: st.switch_page() to the unicode-named pages/1 file is unreliable on
Windows (os.path.realpath produces inconsistent representations for the
emoji/Arabic filename, so Streamlit's page-matching silently fails), so
instead of redirecting we just render the same calendar page here.
"""
from components.calendar_view import render_calendar_page
from components.keyboard_shortcuts import inject_keyboard_shortcuts
from components.layout import setup_page

setup_page("التقويم", "📅")
inject_keyboard_shortcuts()
render_calendar_page()
