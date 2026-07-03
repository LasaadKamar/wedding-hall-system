"""
قائمة الحجوزات - Full reservations list with filters, search and export.
"""
from datetime import date

import streamlit as st

import financial
import reservations
from components.invoice_pdf import generate_invoice_pdf, generate_reservations_excel
from components.layout import setup_page
from utils import format_currency, format_date_ar, period_label, status_badge_html

setup_page("قائمة الحجوزات", "📋")

st.markdown("## 📋 قائمة الحجوزات")
st.caption("جميع الحجوزات مع إمكانية التصفية والبحث والتصدير")

f1, f2, f3 = st.columns([2, 2, 1])
with f1:
    status_filter = st.selectbox("تصفية حسب الحالة", options=["الكل", "مؤكدة", "معلقة", "ملغاة"])
with f2:
    query = st.text_input("🔍 بحث بالاسم أو الهاتف أو رقم الحجز", placeholder="اكتب للبحث...")
with f3:
    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
    all_reservations_for_export = reservations.get_all_reservations()
    if all_reservations_for_export:
        excel_buffer = generate_reservations_excel(all_reservations_for_export)
        st.download_button(
            "⬇️ تصدير الكل", data=excel_buffer,
            file_name=f"reservations_report_{date.today()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

if query and query.strip():
    reservation_list = reservations.search_reservations(query)
else:
    reservation_list = reservations.get_all_reservations(status_filter)

if not reservation_list:
    st.info("لا توجد حجوزات مطابقة.")
else:
    st.caption(f"عدد النتائج: {len(reservation_list)}")
    for r in reservation_list:
        invoice = financial.calculate_full_invoice(r["id"])
        st.markdown(f"""
        <div class="wh-card">
            <div class="head">
                <span class="customer-name">👰 {r['customer_name']} <span style="color:var(--text-tertiary);font-weight:600;">#{r['reservation_number']}</span></span>
                {status_badge_html(r['status'])}
            </div>
            <div class="wh-info-row">
                <span class="wh-info-label">📅 التاريخ</span>
                <span class="wh-info-value">{format_date_ar(r['date'])} — {period_label(r['period'])}</span>
            </div>
            <div class="wh-info-row">
                <span class="wh-info-label">👥 عدد الضيوف</span>
                <span class="wh-info-value">{r['guests_count']} &nbsp; 📞 {r['phone'] or '-'}</span>
            </div>
            <div class="wh-info-row financial total">
                <span class="wh-info-label">💰 الإجمالي</span>
                <span class="wh-info-value">{format_currency(invoice['total_cost'])}</span>
            </div>
            <div class="wh-info-row financial">
                <span class="wh-info-label">✅ مدفوع</span>
                <span class="wh-info-value">{format_currency(invoice['deposit'])}</span>
            </div>
            <div class="wh-info-row financial">
                <span class="wh-info-label">⏳ متبقي</span>
                <span class="wh-info-value">{format_currency(max(invoice['remaining'], 0))}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if st.button("📅 فتح في التقويم", key=f"open_cal_{r['id']}", use_container_width=True):
                d = date.fromisoformat(r["date"])
                st.session_state.cal_year = d.year
                st.session_state.cal_month = d.month
                st.session_state.selected_date = r["date"]
                st.session_state.panel_open = True
                st.switch_page("pages/1_📅_التقويم.py")
        with c2:
            pdf_buffer = generate_invoice_pdf(invoice)
            st.download_button(
                "🖨️ فاتورة PDF", data=pdf_buffer,
                file_name=f"invoice_{r['reservation_number']}.pdf",
                mime="application/pdf", key=f"pdf_{r['id']}", use_container_width=True,
            )
        with c3:
            if r["status"] != "cancelled":
                if st.button("❌ إلغاء", key=f"cancel_list_{r['id']}", use_container_width=True):
                    reservations.update_status(r["id"], "cancelled")
                    st.rerun()
            else:
                if st.button("↩️ استعادة", key=f"restore_list_{r['id']}", use_container_width=True):
                    reservations.update_status(r["id"], "pending")
                    st.rerun()
        with c4:
            if st.button("🗑️ حذف", key=f"del_list_{r['id']}", use_container_width=True):
                st.session_state[f"confirm_del_list_{r['id']}"] = True

        if st.session_state.get(f"confirm_del_list_{r['id']}"):
            st.markdown(f'<div class="wh-warning-box">⚠️ هل أنت متأكد من حذف حجز {r["customer_name"]}؟</div>', unsafe_allow_html=True)
            cc1, cc2 = st.columns(2)
            with cc1:
                if st.button("نعم، احذف نهائياً", key=f"yes_del_list_{r['id']}", use_container_width=True):
                    reservations.delete_reservation(r["id"])
                    del st.session_state[f"confirm_del_list_{r['id']}"]
                    st.rerun()
            with cc2:
                if st.button("إلغاء", key=f"no_del_list_{r['id']}", use_container_width=True):
                    del st.session_state[f"confirm_del_list_{r['id']}"]
                    st.rerun()
