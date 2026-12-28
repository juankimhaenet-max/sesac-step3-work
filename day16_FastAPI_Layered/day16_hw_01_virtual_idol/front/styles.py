from datetime import datetime, timedelta, timezone

import streamlit as st

KST = timezone(timedelta(hours=9))


def heading(title: str, description: str) -> None:
    st.title(title)
    st.caption(description)


def format_time(value: str) -> str:
    return datetime.fromisoformat(value).astimezone(KST).strftime("%m월 %d일 · %H:%M")


def preferred_idol(names: dict[int, str]) -> int:
    return list(names).index(4) if 4 in names else 0
