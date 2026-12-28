import streamlit as st
from api_client import ApiError, request
from styles import heading

st.set_page_config(
    page_title="해온의 파도편지", page_icon=":material/waves:", layout="wide"
)


def sign_in() -> None:
    with st.form("sign_in", clear_on_submit=True):
        username = st.text_input("아이디", key="login_username")
        password = st.text_input("비밀번호", type="password", key="login_password")
        submitted = st.form_submit_button("로그인", type="primary", width="stretch")
    if submitted:
        try:
            login = request(
                "POST", "/auth/login", data={"username": username, "password": password}
            )
            member = request("GET", "/auth/me", token=login["access_token"])
        except ApiError as exc:
            st.error(
                "아이디 또는 비밀번호를 확인해 주세요."
                if exc.status == 401
                else str(exc)
            )
        else:
            st.session_state.token = login["access_token"]
            st.session_state.member = member
            st.rerun()


def sign_up() -> None:
    with st.form("sign_up", clear_on_submit=True):
        nickname = st.text_input("닉네임", key="register_nickname")
        username = st.text_input("아이디", key="register_username")
        password = st.text_input("비밀번호", type="password", key="register_password")
        submitted = st.form_submit_button("팬 가입", type="primary", width="stretch")
    if submitted:
        try:
            request(
                "POST",
                "/auth/register",
                data={
                    "username": username,
                    "password": password,
                    "nickname": nickname,
                },
            )
        except ApiError as exc:
            st.error("이미 사용 중인 아이디예요." if exc.status == 409 else str(exc))
        else:
            st.success("가입했어요. 로그인 탭에서 방금 만든 계정으로 로그인해 주세요.")


def welcome() -> None:
    _, center, _ = st.columns([1, 2, 1], gap="small")
    with center:
        heading("해온의 파도편지", "바닷가 작업실에서 만나는 버추얼 아이돌")
        if st.session_state.pop("expired", False):
            st.warning("로그인이 만료됐어요. 다시 로그인해 주세요.")
        login_tab, register_tab = st.tabs(["로그인", "팬 가입"])
        with login_tab:
            sign_in()
        with register_tab:
            sign_up()


st.session_state.setdefault("token", None)
st.session_state.setdefault("member", None)
member = st.session_state.member
if member is None:
    page = st.navigation(
        [st.Page(welcome, title="로그인", default=True)], position="hidden"
    )
else:
    pages = [
        st.Page("fan.py", title="팬 페이지", icon=":material/waves:", default=True)
    ]
    if member["role"] == "manager":
        pages.append(
            st.Page(
                "manager.py", title="매니저 페이지", icon=":material/calendar_month:"
            )
        )
    page = st.navigation(pages)
    with st.sidebar:
        st.markdown("### 해온의 파도편지")
        st.text(member["nickname"])
        st.caption("매니저 계정" if member["role"] == "manager" else "팬 계정")
        if st.button("로그아웃", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()

try:
    page.run()
except ApiError as exc:
    if exc.status == 401 and member is not None:
        st.session_state.clear()
        st.session_state.expired = True
        st.rerun()
    st.error(str(exc))
