from datetime import datetime, time, timedelta

import streamlit as st
from api_client import ApiError, request
from styles import KST, format_time, heading, preferred_idol


def schedule_form(names: dict[int, str], token: str) -> None:
    with st.form("manager_schedule", clear_on_submit=False, border=False):
        idol = st.selectbox(
            "아이돌",
            list(names),
            index=preferred_idol(names),
            format_func=names.__getitem__,
        )
        title = st.text_input("일정 제목", placeholder="예: 해온의 새벽 라이브")
        day, hour = st.columns(2, gap="small")
        with day:
            date = st.date_input(
                "날짜", value=datetime.now(KST).date() + timedelta(days=1)
            )
        with hour:
            clock = st.time_input("시각 (KST)", value=time(22), step=300)
        submitted = st.form_submit_button(
            "일정 등록", type="primary", icon=":material/add:", width="stretch"
        )
    if submitted:
        starts_at = datetime.combine(date, clock, tzinfo=KST).isoformat()
        try:
            request(
                "POST",
                "/manager/schedules",
                token=token,
                data={"idol_number": idol, "title": title, "starts_at": starts_at},
            )
        except ApiError as exc:
            if exc.status == 401:
                raise
            st.error(
                "이 아이돌의 같은 시각에 이미 일정이 있어요."
                if exc.status == 409
                else str(exc)
            )
        else:
            st.success("일정을 등록했어요.")


def schedule_list(names: dict[int, str]) -> None:
    idol = st.selectbox(
        "일정 필터",
        list(names),
        index=preferred_idol(names),
        format_func=names.__getitem__,
    )
    schedules = request("GET", "/schedules", params={"idol_number": idol})
    if not schedules:
        st.caption("등록된 일정이 없어요.")
    for row in schedules:
        with st.container(
            border=True, horizontal=True, horizontal_alignment="distribute"
        ):
            st.text(row["title"])
            st.caption(format_time(row["starts_at"]) + " KST")


member = st.session_state.member
if not member or member["role"] != "manager":
    st.error("매니저 계정으로 로그인해 주세요.")
    st.stop()

heading("일정 관리", "아이돌의 일정을 등록하고 공개 일정에서 바로 확인해요.")
names = {row["idol_number"]: row["name"] for row in request("GET", "/idols")}
if not names:
    st.info("일정을 등록할 아이돌이 없어요.")
    st.stop()

form_column, list_column = st.columns([1, 1.35], gap="large")
with form_column, st.container(border=True):
    st.subheader("새 일정")
    schedule_form(names, st.session_state.token)
with list_column:
    st.subheader("등록된 일정")
    schedule_list(names)
