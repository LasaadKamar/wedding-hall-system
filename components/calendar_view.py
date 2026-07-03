"""
Calendar view component - the calendar-centric main page.
Top bar (navigation + search + new booking), the month grid, and the month summary.
"""
import calendar
from datetime import date

import streamlit as st

import financial
import reservations
from components import booking_wizard, day_details, search_bar
from styles import page_header
from utils import WEEKDAYS_SHORT_AR, format_currency, month_label


def _init_state():
    today = date.today()
    st.session_state.setdefault("cal_year", today.year)
    st.session_state.setdefault("cal_month", today.month)
    st.session_state.setdefault("selected_date", None)
    st.session_state.setdefault("panel_open", False)
    st.session_state.setdefault("wizard_open", False)
    st.session_state.setdefault("wizard_mode", None)
    st.session_state.setdefault("wizard_res_id", None)
    st.session_state.setdefault("wizard_step", 1)
    st.session_state.setdefault("wizard_data", {})
    st.session_state.setdefault("wizard_data_loaded", False)
    st.session_state.setdefault("wizard_prefill_date", None)
    st.session_state.setdefault("wizard_prefill_period", None)


def _shift_month(delta):
    m = st.session_state.cal_month + delta
    y = st.session_state.cal_year
    if m < 1:
        m = 12
        y -= 1
    elif m > 12:
        m = 1
        y += 1
    st.session_state.cal_month = m
    st.session_state.cal_year = y


def _render_topbar():
    settings = financial.get_hall_settings()
    st.markdown(page_header(f"💍 {settings['hall_name']}", "التقويم الشهري"), unsafe_allow_html=True)

    nav_cols = st.columns([0.7, 2.2, 0.7, 1.6, 1.3, 1.4])
    with nav_cols[0]:
        if st.button("◀", key="prev_month", use_container_width=True, help="الشهر السابق"):
            _shift_month(-1)
            st.rerun()
    with nav_cols[1]:
        st.markdown(
            f"<h3 style='text-align:center;margin:4px 0;'>{month_label(st.session_state.cal_month)} "
            f"{st.session_state.cal_year}</h3>",
            unsafe_allow_html=True,
        )
    with nav_cols[2]:
        if st.button("▶", key="next_month", use_container_width=True, help="الشهر التالي"):
            _shift_month(1)
            st.rerun()
    with nav_cols[3]:
        month_idx = st.selectbox(
            "الشهر", options=list(range(1, 13)), index=st.session_state.cal_month - 1,
            format_func=month_label, key="month_dropdown", label_visibility="collapsed",
        )
        st.session_state.cal_month = month_idx
    with nav_cols[4]:
        current_year = date.today().year
        years = list(range(current_year - 2, current_year + 4))
        year_index = years.index(st.session_state.cal_year) if st.session_state.cal_year in years else 2
        sel_year = st.selectbox(
            "السنة", options=years, index=year_index, key="year_dropdown", label_visibility="collapsed",
        )
        st.session_state.cal_year = sel_year
    with nav_cols[5]:
        if st.button("📍 اليوم", key="today_btn", use_container_width=True):
            today = date.today()
            st.session_state.cal_year = today.year
            st.session_state.cal_month = today.month
            st.session_state.selected_date = str(today)
            st.session_state.panel_open = True
            st.rerun()

    st.markdown("""
    <div class="wh-legend">
        <span>🟢 مؤكدة</span>
        <span>🟡 معلقة</span>
        <span>⚪ متاحة</span>
        <span>🔴 ملغاة</span>
    </div>
    """, unsafe_allow_html=True)

    search_col, new_col = st.columns([4, 1])
    with search_col:
        search_bar.render_search_bar(key_prefix="cal_search")
    with new_col:
        if st.button("➕ حجز جديد", key="new_booking_btn", type="primary", use_container_width=True):
            prefill = date.today()
            if st.session_state.selected_date:
                prefill = date.fromisoformat(st.session_state.selected_date)
            st.session_state.wizard_open = True
            st.session_state.wizard_mode = "new"
            st.session_state.wizard_res_id = None
            st.session_state.wizard_prefill_date = prefill
            st.session_state.wizard_prefill_period = "morning"
            st.session_state.wizard_step = 1
            st.session_state.wizard_data = {}
            st.session_state.wizard_data_loaded = False
            st.rerun()


def _period_icon(r):
    if not r:
        return "⚪"
    return {"confirmed": "🟢", "pending": "🟡", "cancelled": "🔴"}.get(r["status"], "⚪")


def _day_status_classes(morning, evening, is_past):
    classes = []
    if is_past:
        classes.append("status-past")
    else:
        statuses_present = {r["status"] for r in (morning, evening) if r}
        if not statuses_present:
            classes.append("status-available")
        elif statuses_present == {"cancelled"}:
            classes.append("status-cancelled")
        elif len(statuses_present) == 1:
            classes.append(f"status-{next(iter(statuses_present))}")
        else:
            classes.append("status-mixed")
    return classes


def _render_day_cell(year, month, day_num, matrix, today):
    d = date(year, month, day_num)
    date_str = str(d)
    day_data = matrix.get(date_str, {"morning": None, "evening": None})
    morning = day_data.get("morning")
    evening = day_data.get("evening")

    is_past = d < today
    is_today = d == today
    is_selected = st.session_state.get("selected_date") == date_str and st.session_state.get("panel_open")

    status_classes = _day_status_classes(morning, evening, is_past)
    if is_today:
        status_classes.append("is-today")
    if is_selected:
        status_classes.append("is-selected")

    names = []
    if morning:
        names.append(morning["customer_name"][:10])
    if evening:
        names.append(evening["customer_name"][:10])
    name_line = " / ".join(names)

    label = f"{day_num}\n🌅{_period_icon(morning)} 🌆{_period_icon(evening)}\n{name_line}"

    marker_class = " ".join(status_classes)
    st.markdown(f'<div class="wh-cell-marker {marker_class}"></div>', unsafe_allow_html=True)
    if st.button(label, key=f"day_{date_str}", use_container_width=True):
        st.session_state.selected_date = date_str
        st.session_state.panel_open = True
        st.rerun()


def _render_grid():
    year, month = st.session_state.cal_year, st.session_state.cal_month
    matrix = reservations.get_month_matrix(year, month)
    today = date.today()

    header_cols = st.columns(7)
    for i, wd in enumerate(WEEKDAYS_SHORT_AR):
        header_cols[i].markdown(f'<div class="wh-weekday-header">{wd}</div>', unsafe_allow_html=True)

    cal = calendar.Calendar(firstweekday=5)  # Saturday start
    weeks = cal.monthdayscalendar(year, month)

    for week in weeks:
        cols = st.columns(7)
        for i, day_num in enumerate(week):
            with cols[i]:
                if day_num == 0:
                    st.markdown('<div style="height:92px;"></div>', unsafe_allow_html=True)
                    continue
                _render_day_cell(year, month, day_num, matrix, today)


def _render_month_summary():
    year, month = st.session_state.cal_year, st.session_state.cal_month
    matrix = reservations.get_month_matrix(year, month)
    total_days = calendar.monthrange(year, month)[1]

    confirmed_count = 0
    pending_count = 0
    total_revenue = 0.0
    total_collected = 0.0

    for day_data in matrix.values():
        for period in ("morning", "evening"):
            r = day_data.get(period)
            if not r:
                continue
            if r["status"] == "confirmed":
                confirmed_count += 1
            elif r["status"] == "pending":
                pending_count += 1
            elif r["status"] == "cancelled":
                continue
            invoice = financial.calculate_full_invoice(r["id"])
            if invoice:
                total_revenue += invoice["total_cost"]
                total_collected += invoice["deposit"]

    total_remaining = max(total_revenue - total_collected, 0)
    available_slots = total_days * 2 - confirmed_count - pending_count

    st.markdown("### 📊 ملخص الشهر")
    stats = [
        ("📆", "عدد أيام الشهر", total_days),
        ("🟢", "حجوزات مؤكدة", confirmed_count),
        ("🟡", "حجوزات معلقة", pending_count),
        ("⚪", "فترات متاحة", available_slots),
        ("💵", "إجمالي الإيرادات", format_currency(total_revenue)),
        ("✅", "المبلغ المحصل", format_currency(total_collected)),
        ("⏳", "المبلغ المتبقي", format_currency(total_remaining)),
    ]
    cards = "".join(
        f"""<div class="wh-stat-card">
            <div class="icon">{icon}</div>
            <div class="value wh-tnum">{value}</div>
            <div class="label">{label}</div>
        </div>"""
        for icon, label, value in stats
    )
    st.markdown(f'<div class="wh-stat-grid">{cards}</div>', unsafe_allow_html=True)


def render_calendar_page():
    _init_state()

    success_msg = st.session_state.pop("wizard_success", None)
    if success_msg:
        st.markdown(f'<div class="wh-success-box">✅ {success_msg}</div>', unsafe_allow_html=True)

    if st.session_state.wizard_open:
        booking_wizard.render_wizard()
        return

    _render_topbar()
    st.markdown("---")
    _render_grid()
    st.markdown("---")
    _render_month_summary()

    if st.session_state.panel_open and st.session_state.selected_date:
        st.markdown("---")
        day_details.render_day_panel(st.session_state.selected_date)
