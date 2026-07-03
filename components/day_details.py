"""
Day details panel - shown when a calendar day is clicked.
Shows morning + evening period sections with full booking info and actions.
"""
from datetime import datetime

import streamlit as st

import reservations
import financial
from components.invoice_pdf import generate_invoice_pdf
from utils import format_currency, format_date_full_ar, status_badge_html


def _open_wizard(mode, res_id=None, prefill_date=None, prefill_period=None):
    st.session_state.wizard_open = True
    st.session_state.wizard_mode = mode
    st.session_state.wizard_res_id = res_id
    st.session_state.wizard_prefill_date = prefill_date
    st.session_state.wizard_prefill_period = prefill_period
    st.session_state.wizard_step = 1
    st.session_state.wizard_data = {}


def _render_booked_period(r):
    invoice = financial.calculate_full_invoice(r["id"])

    st.markdown(f"""
    <div class="wh-period-card">
        <div class="head">
            <span class="customer-name">👰 {r['customer_name']}</span>
            {status_badge_html(r['status'])}
        </div>
        <div class="wh-info-row"><span class="wh-info-label">📞 الهاتف</span><span class="wh-info-value">{r['phone'] or '-'}</span></div>
        <div class="wh-info-row"><span class="wh-info-label">🔢 رقم الحجز</span><span class="wh-info-value">#{r['reservation_number']}</span></div>
        <div class="wh-info-row"><span class="wh-info-label">👥 عدد الضيوف</span><span class="wh-info-value">{r['guests_count']}</span></div>
        <div class="wh-info-row financial total"><span class="wh-info-label">💵 المبلغ الإجمالي</span><span class="wh-info-value">{format_currency(invoice['total_cost'])}</span></div>
        <div class="wh-info-row financial"><span class="wh-info-label">✅ المبلغ المدفوع</span><span class="wh-info-value">{format_currency(invoice['deposit'])}</span></div>
        <div class="wh-info-row financial"><span class="wh-info-label">⏳ المبلغ المتبقي</span><span class="wh-info-value">{format_currency(max(invoice['remaining'], 0))}</span></div>
        <div class="wh-info-row"><span class="wh-info-label">📸 باقة التصوير</span><span class="wh-info-value">{invoice['photography_package']['name_ar'] if invoice['photography_package'] else '-'}</span></div>
        <div class="wh-info-row"><span class="wh-info-label">📝 ملاحظات</span><span class="wh-info-value">{r['notes'] or '-'}</span></div>
    </div>
    """, unsafe_allow_html=True)

    if invoice["dish_list"] or invoice["service_list"]:
        with st.expander("👁️ التفاصيل الكاملة (الأطباق والخدمات)"):
            if invoice["dish_list"]:
                st.markdown("**🍽️ الأطباق المختارة**")
                for d in invoice["dish_list"]:
                    st.markdown(f"- {d['name_ar']}: {d['quantity']} × {format_currency(d['cost_per_person'])} = {format_currency(d['quantity'] * d['cost_per_person'])}")
            if invoice["service_list"]:
                st.markdown("**🎉 الخدمات الإضافية**")
                for s in invoice["service_list"]:
                    st.markdown(f"- {s['name_ar']}: {format_currency(s['price'])}")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("✏️ تعديل", key=f"edit_{r['id']}", use_container_width=True):
            _open_wizard("edit", res_id=r["id"])
            st.rerun()
    with c2:
        pdf_buffer = generate_invoice_pdf(invoice)
        st.download_button(
            "🖨️ طباعة الفاتورة", data=pdf_buffer,
            file_name=f"invoice_{r['reservation_number']}.pdf",
            mime="application/pdf", key=f"print_{r['id']}", use_container_width=True,
        )
    with c3:
        if st.button("🗑️ حذف", key=f"del_{r['id']}", use_container_width=True):
            st.session_state[f"confirm_delete_{r['id']}"] = True

    c4, c5 = st.columns(2)
    with c4:
        if r["status"] == "confirmed":
            if st.button("⏸️ إلغاء التأكيد", key=f"unconfirm_{r['id']}", use_container_width=True):
                reservations.update_status(r["id"], "pending")
                st.rerun()
        elif r["status"] == "pending":
            if st.button("✅ تأكيد", key=f"confirm_{r['id']}", use_container_width=True):
                reservations.update_status(r["id"], "confirmed")
                st.rerun()
    with c5:
        if r["status"] != "cancelled":
            if st.button("❌ إلغاء الحجز", key=f"cancel_{r['id']}", use_container_width=True):
                reservations.update_status(r["id"], "cancelled")
                st.rerun()
        else:
            if st.button("↩️ استعادة الحجز", key=f"restore_{r['id']}", use_container_width=True):
                reservations.update_status(r["id"], "pending")
                st.rerun()

    if st.session_state.get(f"confirm_delete_{r['id']}"):
        st.markdown(f'<div class="wh-warning-box">⚠️ هل أنت متأكد من حذف حجز {r["customer_name"]}؟ لا يمكن التراجع عن هذا الإجراء.</div>', unsafe_allow_html=True)
        cc1, cc2 = st.columns(2)
        with cc1:
            if st.button("نعم، احذف نهائياً", key=f"yes_del_{r['id']}", use_container_width=True):
                reservations.delete_reservation(r["id"])
                del st.session_state[f"confirm_delete_{r['id']}"]
                st.rerun()
        with cc2:
            if st.button("إلغاء", key=f"no_del_{r['id']}", use_container_width=True):
                del st.session_state[f"confirm_delete_{r['id']}"]
                st.rerun()


def _render_empty_period(date_str, period):
    st.markdown('<div class="wh-available-badge">⚪ متاحة</div>', unsafe_allow_html=True)
    if st.button("➕ إنشاء حجز جديد", key=f"new_{date_str}_{period}", use_container_width=True):
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        _open_wizard("new", prefill_date=d, prefill_period=period)
        st.rerun()


def render_day_panel(date_str):
    d = datetime.strptime(date_str, "%Y-%m-%d").date()
    matrix = reservations.get_month_matrix(d.year, d.month)
    day_bookings = matrix.get(date_str, {"morning": None, "evening": None})

    header_col, close_col = st.columns([6, 1])
    with header_col:
        st.markdown(f'<div class="wh-day-panel-header">📅 {format_date_full_ar(d)}</div>', unsafe_allow_html=True)
    with close_col:
        if st.button("✕ إغلاق", key="close_day_panel", use_container_width=True):
            st.session_state.panel_open = False
            st.rerun()

    col_morning, col_evening = st.columns(2)

    with col_morning:
        st.markdown(f'<div class="wh-period-header">🌅 الفترة الصباحية</div>', unsafe_allow_html=True)
        r = day_bookings.get("morning")
        if r:
            _render_booked_period(r)
        else:
            _render_empty_period(date_str, "morning")

    with col_evening:
        st.markdown(f'<div class="wh-period-header">🌆 الفترة المسائية</div>', unsafe_allow_html=True)
        r = day_bookings.get("evening")
        if r:
            _render_booked_period(r)
        else:
            _render_empty_period(date_str, "evening")
