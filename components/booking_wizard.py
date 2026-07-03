"""
Multi-step booking wizard - new/edit reservation with double-booking prevention.
"""
from datetime import date

import streamlit as st

import catering
import financial
import reservations
import services
from utils import (
    category_label,
    format_currency,
    period_label,
    validate_customer_name,
    validate_guests_count,
    validate_phone,
)

STEP_TITLES = ["بيانات العميل", "التاريخ والفترة", "القائمة", "المطبخ", "الخدمات", "الدفع والملخص"]
CATEGORIES = [("appetizer", "🥗"), ("main", "🍖"), ("dessert", "🍰"), ("drink", "🥤")]


def _err(msg):
    st.markdown(f'<div class="wh-error-box">⚠️ {msg}</div>', unsafe_allow_html=True)


def _close_wizard():
    st.session_state.wizard_open = False
    st.session_state.wizard_data_loaded = False
    st.session_state.wizard_data = {}
    st.session_state.wizard_step = 1
    st.session_state.wizard_res_id = None
    st.session_state.wizard_mode = None


def _ensure_data_loaded():
    if st.session_state.get("wizard_data_loaded"):
        return
    data = {}
    if st.session_state.wizard_mode == "edit" and st.session_state.wizard_res_id:
        r = reservations.get_reservation(st.session_state.wizard_res_id)
        data["customer_name"] = r["customer_name"]
        data["phone"] = r["phone"] or ""
        data["guests_count"] = int(r["guests_count"] or 100)
        data["res_date"] = date.fromisoformat(r["date"])
        data["period"] = r["period"]
        data["notes"] = r["notes"] or ""
        data["deposit"] = float(r["deposit"] or 0)
        dishes = catering.get_reservation_dishes(r["id"])
        data["dishes"] = {d["id"]: d["quantity"] for d in dishes}
        kitchen = catering.get_kitchen_costs(r["id"]) or {}
        data["chef_fee"] = float(kitchen.get("chef_fee") or 0)
        data["workers_count"] = int(kitchen.get("workers_count") or 0)
        data["worker_daily_wage"] = float(kitchen.get("worker_daily_wage") or 0)
        pkg = services.get_reservation_package(r["id"])
        data["photography_package_id"] = pkg["id"] if pkg else None
        svc = services.get_reservation_services(r["id"])
        data["service_ids"] = [s["id"] for s in svc]
    else:
        data["customer_name"] = ""
        data["phone"] = ""
        data["guests_count"] = 100
        data["res_date"] = st.session_state.get("wizard_prefill_date") or date.today()
        data["period"] = st.session_state.get("wizard_prefill_period") or "morning"
        data["notes"] = ""
        data["deposit"] = 0.0
        data["dishes"] = {}
        data["chef_fee"] = 0.0
        data["workers_count"] = 0
        data["worker_daily_wage"] = 0.0
        data["photography_package_id"] = None
        data["service_ids"] = []
    st.session_state.wizard_data = data
    st.session_state.wizard_data_loaded = True


def _render_step_indicator():
    step = st.session_state.wizard_step
    parts = []
    for i in range(1, 7):
        cls = "done" if i < step else ("active" if i == step else "")
        parts.append(f'<div class="step-dot {cls}">{i}</div>')
        if i < 6:
            line_cls = "done" if i < step else ""
            parts.append(f'<div class="step-line {line_cls}"></div>')
    st.markdown(f'<div class="wh-wizard-step">{"".join(parts)}</div>', unsafe_allow_html=True)
    st.markdown(
        f"<p style='text-align:center;font-weight:800;color:#6B7280;margin-top:-8px;'>"
        f"الخطوة {step} من 6: {STEP_TITLES[step - 1]}</p>",
        unsafe_allow_html=True,
    )


def _nav_row(step, back=True, next_label="التالي ▶"):
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    cols = st.columns([1, 1, 2])
    cancel_clicked = cols[0].button("❌ إلغاء", key=f"wiz_cancel_{step}", use_container_width=True)
    back_clicked = cols[1].button("◀ السابق", key=f"wiz_back_{step}", use_container_width=True, disabled=not back)
    next_clicked = cols[2].button(next_label, key=f"wiz_next_{step}", type="primary", use_container_width=True)
    return cancel_clicked, back_clicked, next_clicked


def _all_dishes_flat():
    return [d for cat, _ in CATEGORIES for d in catering.get_all_dishes(cat)]


# ---------------- Steps ----------------

def _step1_customer():
    data = st.session_state.wizard_data
    st.markdown("### 👤 بيانات العميل")
    name = st.text_input("اسم العميل *", value=data.get("customer_name", ""), key="wiz_name")
    phone = st.text_input("رقم الهاتف", value=data.get("phone", ""), key="wiz_phone")
    guests = st.number_input(
        "عدد الضيوف *", min_value=1, value=int(data.get("guests_count", 100)), step=10, key="wiz_guests"
    )

    cancel, _, next_ = _nav_row(1, back=False)
    if cancel:
        _close_wizard()
        st.rerun()
    if next_:
        ok1, msg1 = validate_customer_name(name)
        ok2, msg2 = validate_phone(phone)
        ok3, msg3 = validate_guests_count(guests)
        if not ok1:
            _err(msg1)
        elif not ok2:
            _err(msg2)
        elif not ok3:
            _err(msg3)
        else:
            data.update(customer_name=name.strip(), phone=phone.strip(), guests_count=int(guests))
            st.session_state.wizard_step = 2
            st.rerun()


def _step2_date_period():
    data = st.session_state.wizard_data
    st.markdown("### 📅 التاريخ والفترة")
    c1, c2 = st.columns(2)
    with c1:
        res_date = st.date_input("تاريخ الحفل *", value=data.get("res_date") or date.today(), key="wiz_date")
    with c2:
        period_options = ["morning", "evening"]
        current_period = data.get("period", "morning")
        idx = period_options.index(current_period) if current_period in period_options else 0
        period = st.selectbox(
            "الفترة *", options=period_options, index=idx, format_func=period_label, key="wiz_period"
        )

    exclude_id = st.session_state.wizard_res_id if st.session_state.wizard_mode == "edit" else None
    conflict = reservations.check_availability(res_date, period, exclude_id=exclude_id)
    if conflict:
        st.markdown(
            f'<div class="wh-double-book-banner">⚠️ التاريخ محجوز للعميل '
            f'{conflict["customer_name"]} - رقم #{conflict["reservation_number"]}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="wh-success-box">✅ هذا التاريخ والفترة متاحان</div>', unsafe_allow_html=True)

    cancel, back, next_ = _nav_row(2, back=True)
    if cancel:
        _close_wizard()
        st.rerun()
    if back:
        data.update(res_date=res_date, period=period)
        st.session_state.wizard_step = 1
        st.rerun()
    if next_:
        if conflict:
            _err("لا يمكن المتابعة، الرجاء اختيار تاريخ أو فترة أخرى")
        else:
            data.update(res_date=res_date, period=period)
            st.session_state.wizard_step = 3
            st.rerun()


def _step3_menu():
    data = st.session_state.wizard_data
    st.markdown("### 🍽️ اختيار القائمة")
    st.caption(f"👥 عدد الضيوف: {data.get('guests_count', 0)}")
    dishes_qty = dict(data.get("dishes", {}))

    for cat, icon in CATEGORIES:
        dishes = catering.get_all_dishes(cat)
        if not dishes:
            continue
        st.markdown(f"#### {icon} {category_label(cat)}")
        for d in dishes:
            cols = st.columns([3, 2, 2])
            cols[0].markdown(f"**{d['name_ar']}** ({format_currency(d['cost_per_person'])}/فرد)")
            qty = cols[1].number_input(
                "الكمية", min_value=0, value=int(dishes_qty.get(d["id"], 0)),
                key=f"wiz_dish_{d['id']}", label_visibility="collapsed",
            )
            dishes_qty[d["id"]] = qty
            cols[2].markdown(format_currency(qty * d["cost_per_person"]))

    cancel, back, next_ = _nav_row(3)
    if cancel:
        _close_wizard()
        st.rerun()
    if back:
        data["dishes"] = dishes_qty
        st.session_state.wizard_step = 2
        st.rerun()
    if next_:
        data["dishes"] = dishes_qty
        st.session_state.wizard_step = 4
        st.rerun()


def _step4_kitchen():
    data = st.session_state.wizard_data
    st.markdown("### 👨‍🍳 المطبخ")
    c1, c2, c3 = st.columns(3)
    chef_fee = c1.number_input(
        "أجرة الشيف (دج)", min_value=0.0, value=float(data.get("chef_fee", 0)), step=500.0, key="wiz_chef"
    )
    workers_count = c2.number_input(
        "عدد العمال", min_value=0, value=int(data.get("workers_count", 0)), key="wiz_workers"
    )
    worker_wage = c3.number_input(
        "أجرة العامل اليومية (دج)", min_value=0.0, value=float(data.get("worker_daily_wage", 0)),
        step=500.0, key="wiz_wage",
    )

    cancel, back, next_ = _nav_row(4)
    if cancel:
        _close_wizard()
        st.rerun()
    if back:
        data.update(chef_fee=chef_fee, workers_count=int(workers_count), worker_daily_wage=worker_wage)
        st.session_state.wizard_step = 3
        st.rerun()
    if next_:
        data.update(chef_fee=chef_fee, workers_count=int(workers_count), worker_daily_wage=worker_wage)
        st.session_state.wizard_step = 5
        st.rerun()


def _step5_services():
    data = st.session_state.wizard_data
    st.markdown("### 🎊 الخدمات الإضافية")

    packages = services.get_all_packages()
    pkg_options = {"بدون باقة": None}
    pkg_options.update({f"📸 {p['name_ar']} - {format_currency(p['price'])}": p["id"] for p in packages})
    current_pkg_id = data.get("photography_package_id")
    labels = list(pkg_options.keys())
    idx = 0
    for i, (label, pid) in enumerate(pkg_options.items()):
        if pid == current_pkg_id:
            idx = i
            break
    selected_label = st.selectbox("📸 باقة التصوير", options=labels, index=idx, key="wiz_pkg")
    selected_pkg_id = pkg_options[selected_label]

    st.markdown("---")
    all_services = services.get_all_services()
    current_service_ids = set(data.get("service_ids", []))
    selected_ids = []
    for s in all_services:
        checked = st.checkbox(
            f"{s['name_ar']} - {format_currency(s['price'])}",
            value=s["id"] in current_service_ids, key=f"wiz_svc_{s['id']}",
        )
        if checked:
            selected_ids.append(s["id"])

    cancel, back, next_ = _nav_row(5)
    if cancel:
        _close_wizard()
        st.rerun()
    if back:
        data.update(photography_package_id=selected_pkg_id, service_ids=selected_ids)
        st.session_state.wizard_step = 4
        st.rerun()
    if next_:
        data.update(photography_package_id=selected_pkg_id, service_ids=selected_ids)
        st.session_state.wizard_step = 6
        st.rerun()


def _step6_summary():
    data = st.session_state.wizard_data
    st.markdown("### 💳 الدفع والملخص")

    all_dishes = {d["id"]: d for d in _all_dishes_flat()}
    dishes_total = sum(all_dishes[did]["cost_per_person"] * qty for did, qty in data.get("dishes", {}).items() if did in all_dishes)
    hall_price = financial.get_hall_base_price(data["period"])
    chef_fee = float(data.get("chef_fee", 0))
    workers_total = float(data.get("workers_count", 0)) * float(data.get("worker_daily_wage", 0))

    pkg_id = data.get("photography_package_id")
    all_packages = {p["id"]: p for p in services.get_all_packages()}
    photography_total = float(all_packages[pkg_id]["price"]) if pkg_id in all_packages else 0

    all_services_map = {s["id"]: s for s in services.get_all_services()}
    services_total = sum(all_services_map[sid]["price"] for sid in data.get("service_ids", []) if sid in all_services_map)

    total_cost = hall_price + dishes_total + chef_fee + workers_total + photography_total + services_total

    rows = [
        ("🏛️ سعر القاعة الأساسي", hall_price),
        ("🍽️ تكلفة الأطباق", dishes_total),
        ("👨‍🍳 أجرة الشيف", chef_fee),
        ("👷 تكلفة العمال", workers_total),
        ("📸 باقة التصوير", photography_total),
        ("🎉 الخدمات الإضافية", services_total),
    ]
    for label, value in rows:
        c1, c2 = st.columns([3, 1])
        c1.markdown(label)
        c2.markdown(f"**{format_currency(value)}**")

    st.markdown("---")
    c1, c2 = st.columns([3, 1])
    c1.markdown("### 💵 التكلفة الإجمالية")
    c2.markdown(f"### {format_currency(total_cost)}")

    deposit = st.number_input(
        "💰 المبلغ المدفوع (دج)", min_value=0.0, value=float(data.get("deposit", 0)), step=1000.0, key="wiz_deposit"
    )
    remaining = max(total_cost - deposit, 0)
    st.caption(f"المبلغ المتبقي: {format_currency(remaining)}")
    notes = st.text_area("📝 ملاحظات", value=data.get("notes", ""), key="wiz_notes")

    mode = st.session_state.wizard_mode
    final_label = "💾 حفظ التعديلات" if mode == "edit" else "✅ تأكيد الحجز"
    cancel, back, next_ = _nav_row(6, next_label=final_label)
    if cancel:
        _close_wizard()
        st.rerun()
    if back:
        data.update(deposit=deposit, notes=notes)
        st.session_state.wizard_step = 5
        st.rerun()
    if next_:
        data.update(deposit=deposit, notes=notes)
        _submit(data)


def _submit(data):
    mode = st.session_state.wizard_mode
    if mode == "new":
        ok, result = reservations.create_reservation(
            data["customer_name"], data["phone"], data["res_date"], data["period"],
            0, data["guests_count"], data["notes"],
        )
        if not ok:
            _err(result)
            return
        res_id = result
    else:
        res_id = st.session_state.wizard_res_id
        ok, msg = reservations.update_reservation(
            res_id, data["customer_name"], data["phone"], data["res_date"], data["period"],
            0, data["guests_count"], data["notes"],
        )
        if not ok:
            _err(msg)
            return

    for d in _all_dishes_flat():
        catering.set_reservation_dish(res_id, d["id"], data.get("dishes", {}).get(d["id"], 0))
    catering.set_kitchen_costs(res_id, data.get("chef_fee", 0), data.get("workers_count", 0), data.get("worker_daily_wage", 0))
    services.set_reservation_package(res_id, data.get("photography_package_id"))
    services.set_reservation_services(res_id, data.get("service_ids", []))
    financial.record_payment(res_id, data.get("deposit", 0))

    res_date = data["res_date"]
    st.session_state.cal_year = res_date.year
    st.session_state.cal_month = res_date.month
    st.session_state.selected_date = str(res_date)
    st.session_state.panel_open = True
    st.session_state.wizard_success = "تم حفظ الحجز بنجاح 🎉" if mode == "new" else "تم تحديث الحجز بنجاح ✅"
    _close_wizard()
    st.rerun()


def render_wizard():
    _ensure_data_loaded()
    title = "➕ حجز جديد" if st.session_state.wizard_mode == "new" else "✏️ تعديل الحجز"
    st.markdown(f"## {title}")
    _render_step_indicator()

    step = st.session_state.wizard_step
    if step == 1:
        _step1_customer()
    elif step == 2:
        _step2_date_period()
    elif step == 3:
        _step3_menu()
    elif step == 4:
        _step4_kitchen()
    elif step == 5:
        _step5_services()
    elif step == 6:
        _step6_summary()
