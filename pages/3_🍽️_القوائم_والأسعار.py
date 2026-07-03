"""
القوائم والأسعار - Catalog management: dishes, photography packages, additional services.
(Per-reservation selection now happens inside the booking wizard.)
"""
import streamlit as st

import catering
import services
from components.layout import setup_page
from utils import category_label, format_currency

setup_page("القوائم والأسعار", "🍽️")

st.markdown("## 🍽️ القوائم والأسعار")
st.caption("إدارة الأطباق وباقات التصوير والخدمات الإضافية")

tab1, tab2, tab3 = st.tabs(["🍲 الأطباق", "📸 باقات التصوير", "🎉 الخدمات الإضافية"])

with tab1:
    with st.expander("➕ إضافة طبق جديد"):
        with st.form("add_dish_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                name_ar = st.text_input("اسم الطبق (عربي) *")
                cost = st.number_input("السعر للفرد (دج) *", min_value=0.0, step=10.0)
            with c2:
                name_fr = st.text_input("Nom du plat (Français)")
                category = st.selectbox("الفئة *", options=["appetizer", "main", "dessert", "drink"], format_func=category_label)
            if st.form_submit_button("✅ إضافة الطبق"):
                if name_ar.strip():
                    catering.add_dish(name_ar.strip(), name_fr.strip(), cost, category)
                    st.markdown('<div class="wh-success-box">✅ تمت إضافة الطبق بنجاح</div>', unsafe_allow_html=True)
                    st.rerun()
                else:
                    st.markdown('<div class="wh-error-box">⚠️ الرجاء إدخال اسم الطبق</div>', unsafe_allow_html=True)

    st.markdown("---")
    categories = [("appetizer", "🥗"), ("main", "🍖"), ("dessert", "🍰"), ("drink", "🥤")]
    for cat, icon in categories:
        dishes = catering.get_all_dishes(cat)
        if not dishes:
            continue
        st.markdown(f"#### {icon} {category_label(cat)}")
        for d in dishes:
            cols = st.columns([3, 2, 2, 1, 1])
            cols[0].markdown(f"**{d['name_ar']}**  \n*{d['name_fr'] or ''}*")
            cols[1].markdown(format_currency(d['cost_per_person']))
            cols[2].markdown(category_label(d['category']))
            if cols[3].button("✏️", key=f"editdish_{d['id']}"):
                st.session_state[f"editing_dish_{d['id']}"] = True
            if cols[4].button("🗑️", key=f"deldish_{d['id']}"):
                catering.delete_dish(d['id'])
                st.rerun()

            if st.session_state.get(f"editing_dish_{d['id']}"):
                with st.form(f"edit_dish_form_{d['id']}"):
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        en_ar = st.text_input("الاسم عربي", value=d['name_ar'])
                        e_cost = st.number_input("السعر", value=float(d['cost_per_person']))
                    with ec2:
                        en_fr = st.text_input("Nom Français", value=d['name_fr'] or "")
                        e_cat = st.selectbox("الفئة", options=["appetizer", "main", "dessert", "drink"],
                                              index=["appetizer", "main", "dessert", "drink"].index(d['category']),
                                              format_func=category_label)
                    sc1, sc2 = st.columns(2)
                    if sc1.form_submit_button("💾 حفظ"):
                        catering.update_dish(d['id'], en_ar.strip(), en_fr.strip(), e_cost, e_cat)
                        del st.session_state[f"editing_dish_{d['id']}"]
                        st.rerun()
                    if sc2.form_submit_button("إلغاء"):
                        del st.session_state[f"editing_dish_{d['id']}"]
                        st.rerun()
            st.markdown("<hr style='margin:4px 0;opacity:0.2;'>", unsafe_allow_html=True)

with tab2:
    with st.expander("➕ إضافة باقة تصوير"):
        with st.form("add_package_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                p_name_ar = st.text_input("اسم الباقة (عربي) *")
                p_price = st.number_input("السعر (دج) *", min_value=0.0, step=500.0)
            with c2:
                p_name_fr = st.text_input("Nom (Français)")
                p_type = st.selectbox("النوع *", options=["video", "photo", "complete"], format_func=lambda t: services.PACKAGE_TYPE_LABELS[t])
            if st.form_submit_button("✅ إضافة"):
                if p_name_ar.strip():
                    services.add_package(p_name_ar.strip(), p_name_fr.strip(), p_price, p_type)
                    st.rerun()

    for p in services.get_all_packages():
        cols = st.columns([3, 2, 2, 1])
        cols[0].markdown(f"**📸 {p['name_ar']}**  \n*{p['name_fr'] or ''}*")
        cols[1].markdown(format_currency(p['price']))
        cols[2].markdown(services.PACKAGE_TYPE_LABELS.get(p['type'], p['type']))
        if cols[3].button("🗑️", key=f"delpkg_{p['id']}"):
            services.delete_package(p['id'])
            st.rerun()
        st.markdown("<hr style='margin:4px 0;opacity:0.2;'>", unsafe_allow_html=True)

with tab3:
    with st.expander("➕ إضافة خدمة جديدة"):
        with st.form("add_service_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                s_name_ar = st.text_input("اسم الخدمة (عربي) *")
            with c2:
                s_name_fr = st.text_input("Nom (Français)")
            s_price = st.number_input("السعر (دج) *", min_value=0.0, step=500.0)
            if st.form_submit_button("✅ إضافة"):
                if s_name_ar.strip():
                    services.add_service(s_name_ar.strip(), s_name_fr.strip(), s_price)
                    st.rerun()

    for s in services.get_all_services():
        cols = st.columns([3, 2, 1])
        cols[0].markdown(f"**🎉 {s['name_ar']}**  \n*{s['name_fr'] or ''}*")
        cols[1].markdown(format_currency(s['price']))
        if cols[2].button("🗑️", key=f"delsvc_{s['id']}"):
            services.delete_service(s['id'])
            st.rerun()
        st.markdown("<hr style='margin:4px 0;opacity:0.2;'>", unsafe_allow_html=True)
