from datetime import datetime

import streamlit as st
from api_client import CHAT_READ_TIMEOUT, ApiError, image_url, request
from styles import KST, format_time, heading, preferred_idol


def show_message(role: str, content: str, photo: str | None, idol_name: str) -> None:
    avatar = ":material/person:" if role == "user" else ":material/waves:"
    with st.chat_message(role, avatar=avatar):
        st.markdown(content)
        url = image_url(photo)
        if url:
            st.image(url, width=300, alt=f"{idol_name}이 대화에서 보낸 사진")


def show_chat(idol_number: int, idol_name: str, token: str) -> None:
    path = f"/idols/{idol_number}/chat"
    history = request("GET", path, token=token)
    with st.container(height=490, border=True, autoscroll=True):
        if not history:
            st.caption(f"{idol_name}에게 오늘 있었던 일이나 궁금한 일정을 물어보세요.")
        for row in history:
            show_message(row["role"], row["content"], row["photo_url"], idol_name)
        waiting = st.container()
    message = st.chat_input(
        f"{idol_name}에게 메시지 보내기", key=f"message_{idol_number}"
    )
    if message and message.strip():
        with waiting:
            show_message("user", message, None, idol_name)
            try:
                with st.spinner(
                    f"{idol_name}이 답을 준비하고 있어요. 사진은 시간이 더 걸릴 수 있어요.",
                    show_time=True,
                ):
                    response = request(
                        "POST",
                        path,
                        token=token,
                        data={"message": message},
                        read_timeout=CHAT_READ_TIMEOUT,
                    )
            except ApiError as exc:
                if exc.status == 401:
                    raise
                st.error(str(exc))
            else:
                show_message(
                    "assistant", response["reply"], response["photo_url"], idol_name
                )


def show_schedule(idol_number: int) -> None:
    schedules = request("GET", "/schedules", params={"idol_number": idol_number})
    now = datetime.now(KST)
    upcoming = [
        row for row in schedules if datetime.fromisoformat(row["starts_at"]) >= now
    ]
    if not upcoming:
        st.caption("예정된 일정이 없어요.")
    for row in upcoming:
        with st.container(border=True):
            st.text(row["title"])
            st.caption(format_time(row["starts_at"]) + " KST")


def show_memories(idol_number: int, token: str) -> None:
    memories = [
        row
        for row in request("GET", "/memories", token=token)
        if row["idol_number"] == idol_number
    ]
    if not memories:
        st.caption("아직 저장된 메모가 없어요.")
    for row in memories:
        with st.container(
            border=True, horizontal=True, horizontal_alignment="distribute"
        ):
            st.text(row["content"])
            if st.button("지우기", icon=":material/delete:", key=f"memory_{row['id']}"):
                request("DELETE", f"/memories/{row['id']}", token=token)
                st.rerun()


heading("파도편지", "아이돌과 나눈 대화, 받은 사진, 다가오는 일정")
names = {row["idol_number"]: row["name"] for row in request("GET", "/idols")}
if not names:
    st.info("등록된 아이돌이 없어요.")
    st.stop()

profile_column, desk = st.columns([1, 2.5], gap="large")
with profile_column:
    selected = st.selectbox(
        "아이돌 선택",
        list(names),
        index=preferred_idol(names),
        format_func=names.__getitem__,
    )
    profile = request("GET", f"/idols/{selected}")
    with st.container(border=True):
        portrait = image_url(profile["image_url"])
        if portrait:
            st.image(portrait, width="stretch", alt=f"{profile['name']}의 프로필")
        st.header(profile["name"])
        st.caption(profile["world"])
        st.text(f"“{profile['catchphrase']}”")

with desk:
    conversation, schedule_tab, memory_tab = st.tabs(
        ["대화", "일정", "메모"],
        key=f"fan_view_{selected}",
        on_change="rerun",
    )
    token = st.session_state.token
    if conversation.open:
        with conversation:
            show_chat(selected, profile["name"], token)
    if schedule_tab.open:
        with schedule_tab:
            show_schedule(selected)
    if memory_tab.open:
        with memory_tab:
            show_memories(selected, token)
