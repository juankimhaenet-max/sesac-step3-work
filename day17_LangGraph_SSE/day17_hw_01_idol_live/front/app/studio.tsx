"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { streamChat } from "./chat-stream";
import {
  api, ApiError, dateLabel, media,
  type Idol, type Member, type Memory, type Message, type Profile, type Reply, type Schedule,
} from "./api";

function messageOf(error: unknown) {
  return error instanceof Error ? error.message : "요청을 처리하지 못했어요.";
}

function Wave() {
  return <svg viewBox="0 0 28 28" fill="none" aria-hidden="true"><path d="M3 9c4 0 4-4 8-4s4 4 8 4 4-4 6-4M3 15c4 0 4-4 8-4s4 4 8 4 4-4 6-4M3 21c4 0 4-4 8-4s4 4 8 4 4-4 6-4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"/></svg>;
}

function Auth({ onLogin, offline }: { onLogin: (member: Member) => void; offline: boolean }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const fields = Object.fromEntries(form);
    setPending(true);
    setError("");
    setNotice("");
    try {
      await api("auth/" + mode, "POST", fields);
      if (mode === "register") {
        setNotice("가입했어요. 만든 계정으로 로그인해 주세요.");
        setMode("login");
      } else {
        onLogin(await api<Member>("auth/me"));
      }
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setPending(false);
    }
  }

  return <section className="welcome">
    <div className="intro">
      <div className="intro-copy"><p className="eyebrow"><Wave /> 바닷가 작업실</p>
        <h1>해온의<br/>파도편지</h1>
        <p>오늘은 어떤 파도였어?</p>
      </div>
      <img src="/haeon.png" alt="청록색 단발과 조개 브로치가 있는 해온" fetchPriority="high"/>
      <span className="artist">해온 · 버추얼 싱어송라이터</span>
    </div>
    <div className="auth">
      <h2>작업실에 들어가기</h2>
      <p className="muted">해온에게 말을 걸고, 다가오는 방송과 지난 대화를 확인해 보세요.</p>
      {offline && <p className="notice" role="status">현재는 소개 화면을 볼 수 있어요. 로그인과 대화는 서버가 연결되면 이용할 수 있습니다.</p>}
      <div className="choices" role="group" aria-label="계정 메뉴">
        <button type="button" aria-pressed={mode === "login"} disabled={pending} onClick={() => {setMode("login"); setError("");}}>로그인</button>
        <button type="button" aria-pressed={mode === "register"} disabled={pending} onClick={() => {setMode("register"); setError("");}}>팬 가입</button>
      </div>
      <form onSubmit={submit} key={mode}>
        {mode === "register" && <label>닉네임<input name="nickname" autoComplete="nickname" required /></label>}
        <label>아이디<input name="username" autoComplete="username" required /></label>
        <label>비밀번호<input name="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} required /></label>
        {notice && <p role="status" className="notice">{notice}</p>}
        {error && <p role="alert" className="error">{error}</p>}
        <button className="primary" disabled={pending || offline}>{pending ? "확인하는 중…" : mode === "login" ? "로그인" : "가입하기"}</button>
      </form>
    </div>
  </section>;
}

function ScheduleList({ rows }: { rows: Schedule[] }) {
  if (!rows.length) return <p className="empty">표시할 일정이 없어요.</p>;
  return <ul className="rows">{rows.map(row => <li key={row.id}><strong>{row.title}</strong><time dateTime={row.starts_at}>{dateLabel(row.starts_at)} KST</time></li>)}</ul>;
}

function Manager({ idols, onError }: { idols: Idol[]; onError: (error: unknown) => void }) {
  const [selected, setSelected] = useState(idols.find(idol => idol.idol_number === 4)?.idol_number ?? idols[0]?.idol_number);
  const [rows, setRows] = useState<Schedule[]>([]);
  const [loadedFor, setLoadedFor] = useState<number>();
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    api<Schedule[]>("schedules?idol_number=" + selected).then(result => {
      if (active) { setRows(result); setLoadedFor(selected); }
    }).catch(error => { if (active) onError(error); });
    return () => { active = false; };
  }, [selected, onError]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setNotice("");
    try {
      await api("manager/schedules", "POST", {
        idol_number: selected, title: form.get("title"),
        starts_at: form.get("starts") + ":00+09:00",
      });
      setNotice("일정을 등록했어요.");
      setRows(await api<Schedule[]>("schedules?idol_number=" + selected));
      setLoadedFor(selected);
    } catch (error) {
      onError(error);
    } finally {
      setSaving(false);
    }
  }

  return <section className="manager panel">
    <p className="eyebrow">매니저 페이지</p><h1>일정 관리</h1>
    <div className="manager-grid">
      <form onSubmit={submit}>
        <label>아이돌<select value={selected} disabled={saving} onChange={e => setSelected(Number(e.target.value))}>
          {idols.map(idol => <option key={idol.idol_number} value={idol.idol_number}>{idol.name}</option>)}
        </select></label>
        <label>일정 제목<input name="title" placeholder="예: 해온의 새벽 라이브" required /></label>
        <label>날짜와 시각 (한국시간)<input name="starts" type="datetime-local" required /></label>
        <button className="primary" disabled={saving || !selected}>{saving ? "등록 중…" : "일정 등록"}</button>
        {notice && <p role="status" className="notice">{notice}</p>}
      </form>
      <div><h2>등록된 일정</h2>{loadedFor === selected ? <ScheduleList rows={rows} /> : <p className="empty">일정을 불러오는 중이에요.</p>}</div>
    </div>
  </section>;
}

type View = "chat" | "schedules" | "memories";

type LiveTurn = { text: string; notice: string; interrupted: boolean };

function Fan({ idols, onError, streamEnabled }: {
  idols: Idol[]; onError: (error: unknown) => void; streamEnabled: boolean;
}) {
  const [selected, setSelected] = useState(idols.find(idol => idol.idol_number === 4)?.idol_number ?? idols[0]?.idol_number);
  const [view, setView] = useState<View>("chat");
  const [profile, setProfile] = useState<Profile>();
  const [messages, setMessages] = useState<Message[]>([]);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [ready, setReady] = useState("");
  const [text, setText] = useState("");
  const [pending, setPending] = useState(false);
  const [turn, setTurn] = useState<LiveTurn | null>(null);
  const request = useRef<AbortController | null>(null);
  const path = "idols/" + selected + "/chat";
  const panel = selected + ":" + view;

  useEffect(() => () => request.current?.abort(), []);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    api<Profile>("idols/" + selected).then(result => { if (active) setProfile(result); }).catch(error => { if (active) onError(error); });
    return () => { active = false; };
  }, [selected, onError]);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    async function load() {
      if (view === "chat") {
        const rows = await api<Message[]>(path);
        if (active) setMessages(rows);
      } else if (view === "schedules") {
        const rows = await api<Schedule[]>("schedules?idol_number=" + selected);
        if (active) setSchedules(rows.filter(row => new Date(row.starts_at).getTime() >= Date.now()));
      } else {
        const rows = await api<Memory[]>("memories");
        if (active) setMemories(rows.filter(row => row.idol_number === selected));
      }
      if (active) setReady(panel);
    }
    load().catch(error => { if (active) onError(error); });
    return () => { active = false; };
  }, [selected, panel, path, view, onError]);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const draft = text.trim();
    if (!draft || pending || ready !== panel) return;
    if (request.current) return;
    const before = messages;
    const sent: Message[] = [...before, { role: "user", content: draft, photo_url: null }];
    setPending(true);
    setMessages(sent);
    setText("");
    setTurn(null);
    if (!streamEnabled) {
      try {
        const reply = await api<Reply>(path, "POST", { message: draft });
        setMessages([...sent, { role: "assistant", content: reply.reply, photo_url: reply.photo_url }]);
      } catch (error) {
        setMessages(before);
        setText(draft);
        onError(error);
      } finally {
        setPending(false);
      }
      return;
    }

    const controller = new AbortController();
    request.current = controller;
    let reply = "";
    setTurn({ text: "", notice: name + "이 답을 준비하고 있어요.", interrupted: false });
    try {
      await streamChat(selected, draft, controller.signal, event => {
        if (controller.signal.aborted) return;
        if (event.type === "status") {
          setTurn({ text: reply, notice: event.message, interrupted: false });
        } else if (event.type === "delta") {
          reply += event.text;
          setTurn({ text: reply, notice: "", interrupted: false });
        } else {
          setMessages([...sent, { role: "assistant", content: reply, photo_url: event.photoUrl }]);
          setTurn(null);
        }
      });
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error instanceof ApiError) {
        setMessages(before);
        setText(draft);
        setTurn(null);
        onError(error);
      } else {
        setTurn({ text: reply, notice: "", interrupted: true });
      }
    } finally {
      request.current = null;
      if (!controller.signal.aborted) setPending(false);
    }
  }

  async function refreshHistory() {
    setPending(true);
    try {
      setMessages(await api<Message[]>(path));
      setTurn(null);
    } catch (error) { onError(error); }
    finally { setPending(false); }
  }

  async function erase(id: number) {
    try {
      await api("memories/" + id, "DELETE");
      setMemories(rows => rows.filter(row => row.id !== id));
    } catch (error) { onError(error); }
  }

  const current = profile?.idol_number === selected ? profile : undefined;
  const name = current?.name ?? idols.find(idol => idol.idol_number === selected)?.name ?? "아이돌";
  if (!selected) return <p className="empty">등록된 아이돌이 없어요.</p>;
  return <section className="desk">
    <aside className="panel profile">
      <label>아이돌 선택<select value={selected} disabled={pending} onChange={e => {
        setSelected(Number(e.target.value)); setReady(""); setText(""); setTurn(null);
      }}>{idols.map(idol => <option key={idol.idol_number} value={idol.idol_number}>{idol.name}</option>)}</select></label>
      {current && <><img src={media(current.image_url)} alt={current.name + "의 프로필"} />
        <h2>{current.name}</h2><p>{current.world}</p><blockquote>{current.catchphrase}</blockquote></>}
    </aside>
    <div className="panel room">
      <div className="room-heading"><h1>{name}의 작업실</h1><Wave /></div>
      <div className="choices" role="group" aria-label="작업실 메뉴">
        {(["chat", "schedules", "memories"] as const).map((value, i) =>
          <button key={value} type="button" aria-pressed={view === value} disabled={pending} onClick={() => {
            if (view !== value) { setReady(""); setView(value); setTurn(null); }
          }}>{["대화", "일정", "메모"][i]}</button>)}
      </div>
      {ready !== panel && <p className="empty" role="status">불러오는 중이에요.</p>}
      {ready === panel && view === "chat" && <>
        <div className="messages" aria-label="대화 기록" aria-live="polite">
          {!messages.length && <p className="empty">오늘 있었던 일이나 궁금한 일정을 물어보세요.</p>}
          {messages.map((row, index) => <div className={"bubble " + row.role} key={index}>
            {row.role === "assistant" && <strong>{name}</strong>}
            <p>{row.content}</p>
            {row.photo_url && <img src={media(row.photo_url)} alt={name + "이 대화에서 보낸 사진"} />}
          </div>)}
          {turn && <div className="bubble assistant live-turn">
            <strong>{name}</strong>
            {turn.text && <p>{turn.text}</p>}
            {turn.notice && <p role="status" className="waiting"><span className="spinner" aria-hidden="true" />{turn.notice}</p>}
            {turn.interrupted && <div className="interrupted">
              <p role="status">답변이 완료되기 전에 연결이 끊겼어요.</p>
              <button type="button" className="small" onClick={refreshHistory} disabled={pending}>대화 기록 확인</button>
            </div>}
          </div>}
          {!streamEnabled && pending && <p role="status" className="waiting"><span className="spinner" aria-hidden="true" />{name}이 답을 준비하고 있어요. 사진 요청은 조금 더 걸릴 수 있어요.</p>}
        </div>
        <form className="composer" onSubmit={send}>
          <label className="sr-only" htmlFor="chat-message">{name}에게 메시지 보내기</label>
          <input id="chat-message" placeholder="오늘의 이야기를 보내 주세요" value={text} onChange={e => setText(e.target.value)} disabled={pending} />
          <button className="primary" disabled={pending || !text.trim()}>보내기</button>
        </form>
      </>}
      {ready === panel && view === "schedules" && <ScheduleList rows={schedules} />}
      {ready === panel && view === "memories" && (!memories.length ? <p className="empty">저장된 메모가 없어요.</p> : <ul className="rows">{memories.map(row =>
        <li key={row.id}><span>{row.content}</span><button className="small" onClick={() => erase(row.id)}>지우기</button></li>)}</ul>)}
    </div>
  </section>;
}

export function Studio({ streamEnabled }: { streamEnabled: boolean }) {
  const [member, setMember] = useState<Member | null>(null);
  const [offline, setOffline] = useState(false);
  const [idols, setIdols] = useState<Idol[] | null>(null);
  const [view, setView] = useState<"fan" | "manager">("fan");
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    api<Member>("auth/me").then(user => { if (active) setMember(user); }).catch(err => {
      if (active && (!(err instanceof ApiError) || err.status !== 401)) setOffline(true);
    }).finally(() => { if (active) setReady(true); });
    return () => { active = false; };
  }, []);

  const onError = useState(() => (err: unknown) => {
    if (err instanceof ApiError && err.status === 401) { setMember(null); setView("fan"); }
    setError(messageOf(err));
  })[0];

  useEffect(() => {
    if (!member) return;
    let active = true;
    api<Idol[]>("idols").then(rows => { if (active) setIdols(rows); }).catch(err => { if (active) onError(err); });
    return () => { active = false; };
  }, [member, onError]);

  async function logout() {
    try {
      await api("auth/logout", "POST");
      setMember(null);
      setIdols(null);
      setView("fan");
      setError("");
    } catch (err) { onError(err); }
  }

  return <div className="site">
    <header className="top">
      <a href="/" className="brand"><Wave />파도편지</a>
      {member ? <nav aria-label="페이지">
        <button aria-current={view === "fan" ? "page" : undefined} onClick={() => {setView("fan"); setError("");}}>팬 페이지</button>
        {member.role === "manager" && <button aria-current={view === "manager" ? "page" : undefined} onClick={() => {setView("manager"); setError("");}}>매니저 페이지</button>}
        <span className="nickname">{member.nickname} 님</span><button onClick={logout}>로그아웃</button>
      </nav> : <span className="masthead">해온의 바닷가 작업실</span>}
    </header>
    <main>
      {error && <div className="error banner" role="alert">{error}<button className="small" onClick={() => setError("")}>닫기</button></div>}
      {!ready ? <p className="empty" role="status">작업실을 여는 중이에요.</p> : !member ?
        <Auth onLogin={user => {setMember(user); setError("");}} offline={offline} /> :
        !idols ? <p className="empty" role="status">아이돌 목록을 불러오는 중이에요.</p> :
        view === "manager" && member.role === "manager" ? <Manager idols={idols} onError={onError} /> : <Fan idols={idols} onError={onError} streamEnabled={streamEnabled} />}
    </main>
  </div>;
}