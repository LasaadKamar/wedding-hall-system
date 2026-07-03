"""
الإعدادات - Hall name and base period prices.
"""
import streamlit as st

import financial
from components.layout import setup_page

setup_page("الإعدادات", "⚙️")

st.markdown("## ⚙️ الإعدادات")
st.caption("اسم القاعة وأسعار الفترات الأساسية")

settings = financial.get_hall_settings()
with st.form("hall_settings_form"):
    hall_name = st.text_input("اسم القاعة", value=settings["hall_name"])
    c1, c2 = st.columns(2)
    with c1:
        morning_price = st.number_input(
            "🌅 سعر الفترة الصباحية (دج)", min_value=0.0, value=float(settings["morning_price"]), step=1000.0
        )
    with c2:
        evening_price = st.number_input(
            "🌆 سعر الفترة المسائية (دج)", min_value=0.0, value=float(settings["evening_price"]), step=1000.0
        )
    if st.form_submit_button("💾 حفظ الإعدادات"):
        financial.update_hall_settings(hall_name.strip(), morning_price, evening_price)
        st.markdown('<div class="wh-success-box">✅ تم حفظ الإعدادات</div>', unsafe_allow_html=True)
        st.rerun()
