"""
Search bar component - search by name, phone, reservation number or date.
"""
from datetime import datetime

import streamlit as st

import reservations
from utils import format_date_ar, period_label, status_label


def render_search_bar(key_prefix="search"):
    """Renders a search input; clicking a result jumps the calendar to that date."""
    query = st.text_input(
        "بحث",
        key=f"{key_prefix}_input",
        placeholder="🔍 بحث بالاسم أو الهاتف أو رقم الحجز أو التاريخ (15/12/2026)",
        label_visibility="collapsed",
    )

    if not query or not query.strip():
        return

    results = reservations.search_reservations(query)
    if not results:
        st.caption("لا توجد نتائج مطابقة")
        return

    with st.container():
        for r in results[:8]:
            try:
                d = datetime.strptime(r["date"], "%Y-%m-%d").date()
            except ValueError:
                continue
            icon = {"confirmed": "🟢", "pending": "🟡", "cancelled": "🔴"}.get(r["status"], "⚪")
            label = (
                f"{icon} {r['customer_name']} — #{r['reservation_number']} — "
                f"{format_date_ar(r['date'])} ({period_label(r['period'])}) — {status_label(r['status'])}"
            )
            st.markdown('<div class="wh-result-marker"></div>', unsafe_allow_html=True)
            if st.button(label, key=f"{key_prefix}_result_{r['id']}", use_container_width=True):
                st.session_state.cal_year = d.year
                st.session_state.cal_month = d.month
                st.session_state.selected_date = r["date"]
                st.session_state.panel_open = True
                st.rerun()
