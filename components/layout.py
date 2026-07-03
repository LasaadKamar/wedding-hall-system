"""
Shared page bootstrap: page config, CSS injection, DB init, sidebar branding.
Each page in pages/ calls setup_page() once at the top.
"""
from datetime import datetime

import streamlit as st

from database import init_database
from styles import get_custom_css

_INITIALIZED_KEY = "_wh_db_initialized"


def setup_page(title, icon):
    st.set_page_config(
        page_title=f"{title} | قاعة الأفراح",
        page_icon=icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.session_state.setdefault("dark_mode", False)
    if not st.session_state.get(_INITIALIZED_KEY):
        init_database()
        st.session_state[_INITIALIZED_KEY] = True
    st.markdown(get_custom_css(dark=st.session_state.dark_mode), unsafe_allow_html=True)
    _render_sidebar()


def _render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div class="wh-sidebar-brand">
            <h2>💍 قاعة الأفراح</h2>
            <p>Wedding Hall Management</p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("---")
        st.page_link("pages/1_📅_التقويم.py", label="التقويم", icon="📅")
        st.page_link("pages/2_📋_قائمة_الحجوزات.py", label="قائمة الحجوزات", icon="📋")
        st.page_link("pages/3_🍽️_القوائم_والأسعار.py", label="القوائم والأسعار", icon="🍽️")
        st.page_link("pages/4_⚙️_الإعدادات.py", label="الإعدادات", icon="⚙️")
        st.markdown("---")
        st.markdown('<div class="wh-theme-toggle">', unsafe_allow_html=True)
        toggle_label = "☀️ الوضع الفاتح" if st.session_state.dark_mode else "🌙 الوضع الداكن"
        if st.button(toggle_label, key="theme_toggle_btn", use_container_width=True):
            st.session_state.dark_mode = not st.session_state.dark_mode
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="wh-sidebar-footer">
            {datetime.now().strftime('%Y')} © جميع الحقوق محفوظة
        </div>
        """, unsafe_allow_html=True)
