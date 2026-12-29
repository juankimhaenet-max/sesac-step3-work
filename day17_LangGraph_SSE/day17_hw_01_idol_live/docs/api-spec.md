# 버추얼 아이돌 API 최종 명세

## 공통 규칙

- 로그인이 필요한 요청에는 Authorization: Bearer <token> 헤더를 붙입니다. 권한이 필요한 기능은 API에서 역할을 확인합니다.
- 정수 ID는 경로에, 일정 목록 필터는 쿼리에 넣습니다. month는 실제 월을 나타내는 YYYY-MM 형식입니다.
- 등록 시각은 시간대가 포함된 ISO 8601 형식입니다. 달별 조회는 한국시간 기준이며 같은 순간에 겹치는 일정은 중복으로 처리합니다.
- 응답 예시의 사진 주소는 API 서버 주소를 기준으로 엽니다. 사진이 없는 대화 응답은 photo_url이 null입니다.
- 오류 본문은 {"detail":"오류 메시지"}를 사용합니다. 422의 detail은 필드별 검증 오류 배열입니다.

## 대화 · `chat.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| POST | `/idols/{idol_number}/chat` | 아이돌에게 말 보내기 | 로그인한 회원 | `/idols/4/chat + {"message":"다음 라이브 언제야?"}` | `{"reply":"1월 10일 밤 10시에 봐!","photo_url":null}` | 200 답변 반환<br>401 토큰 누락, 오류 또는 만료<br>404 아이돌 없음<br>422 메시지가 비었거나 공백뿐이거나 경로 값 오류 |
| GET | `/idols/{idol_number}/chat` | 지난 대화와 사진 조회 | 로그인한 회원 | `/idols/4/chat` | `[{"role":"user","content":"사진 보내 줘","photo_url":null},{"role":"assistant","content":"여기 있어!","photo_url":"/photos/a1b2.png"}]` | 200 본인 대화 목록 반환. 대화가 없으면 []<br>401 토큰 누락, 오류 또는 만료<br>404 아이돌 없음<br>422 경로 값 오류 |

### 실시간 대화

| 메서드 | 주소 | 쓰는 사람 | 요청 본문 | 성공 응답 |
|---|---|---|---|---|
| POST | `/idols/{idol_number}/chat/stream` | 로그인한 회원 | `{"message":"다음 라이브 언제야?"}` | `200`, `Content-Type: text/event-stream` |

Next.js 화면은 `POST /api/idol/idols/{idol_number}/chat/stream`에 같은 JSON 본문을 보내고 `Accept: text/event-stream` 헤더를 붙입니다. Next.js는 로그인 쿠키에서 토큰을 읽어 FastAPI에 `Authorization: Bearer <token>`으로 전달하고, 스트림 본문을 그대로 화면으로 보냅니다. 화면은 `fetch`로 이벤트를 읽습니다. 기존 대화 전송과 조회 API는 그대로 유지합니다.

| 상태 코드 | 반환 조건 |
|---|---|
| 401 | 토큰 누락, 오류 또는 만료 |
| 404 | 아이돌 없음 |
| 422 | 메시지가 비었거나 공백뿐이거나 경로 값이 정수가 아님 |

위 오류는 첫 이벤트를 보내기 전에 기존 JSON 오류 형식으로 반환합니다.

| 이벤트 | JSON 데이터 예시 | 보내는 때 |
|---|---|---|
| `status` | `{"tool":"find_schedule","message":"일정을 찾고 있어요."}` | 도구 실행 직전. 도구 이름은 `find_schedule`, `remember_fan`, `send_photo` 중 하나입니다. 도구를 사용하지 않으면 생략합니다. |
| `delta` | `{"text":"다음 라이브는 "}` | 팬에게 보여 줄 답변의 새 글 조각이 나올 때마다 보냅니다. 화면은 받은 순서대로 덧붙입니다. |
| `done` | `{"photo_url":"/photos/example.png"}` 또는 `{"photo_url":null}` | 답변과 사진 주소를 대화 기록에 저장한 뒤 한 번 보내고 스트림을 닫습니다. |

이벤트는 `event`와 JSON `data`를 각각 한 줄에 쓰고 빈 줄로 구분합니다. 모델의 내부 출력과 도구의 원본 응답은 보내지 않습니다.

- **인사** — `delta` 한 번 이상 → `done` (`photo_url: null`)
- **일정** — `status` (`find_schedule`) → `delta` 한 번 이상 → `done` (`photo_url: null`)
- **사진** — `status` (`send_photo`, 사진 생성 전) → 생성 완료 후 `delta` 한 번 이상 → `done` (사진 주소 또는 `null`)

사진 요청의 전송 예시는 아래와 같습니다.

```text
event: status
data: {"tool":"send_photo","message":"사진을 그리고 있어요."}

event: delta
data: {"text":"새벽 라디오 하는 모습이야!"}

event: done
data: {"photo_url":"/photos/example.png"}
```

스트림 시작 뒤 연결이 끊기거나 모델 오류가 나면 `done` 없이 종료합니다. 화면은 답변을 미완료로 표시하고 같은 메시지를 자동 재전송하지 않습니다.


## 매니저 · `manager.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| POST | `/manager/schedules` | 아이돌 일정 등록 | 매니저 | `{"idol_number":4,"title":"새벽 라이브","starts_at":"2027-01-10T22:00:00+09:00"}` | `{"id":9,"idol_number":4,"title":"새벽 라이브","starts_at":"2027-01-10T22:00:00+09:00"}` | 201 일정 등록<br>401 토큰 누락, 오류 또는 만료<br>403 매니저 권한 없음<br>404 아이돌 없음<br>409 같은 아이돌의 같은 시각에 일정이 있음<br>422 필수 값 누락 또는 시각 형식 오류 |

## 메모 · `memories.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| GET | `/memories` | 내 메모 조회 | 로그인한 회원 | `입력 없음` | `[{"id":12,"idol_number":4,"content":"다음 주 면접을 앞두고 있음"}]` | 200 본인 메모 목록 반환. 메모가 없으면 []<br>401 토큰 누락, 오류 또는 만료 |
| DELETE | `/memories/{memory_id}` | 내 메모 삭제 | 로그인한 회원 | `/memories/12` | `응답 본문 없음` | 204 삭제 완료<br>401 토큰 누락, 오류 또는 만료<br>403 다른 팬의 메모<br>404 메모 없음<br>422 경로 값 오류 |

## 아이돌 조회 · `idols.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| GET | `/idols` | 아이돌 목록 | 누구나 | `입력 없음` | `[{"idol_number":4,"name":"해온","image_url":"/profiles/my_idol.png"}]` | 200 목록 반환 |
| GET | `/idols/{idol_number}` | 아이돌 프로필과 사진 | 누구나 | `/idols/4` | `{"idol_number":4,"name":"해온","age":23,"personality":"차분하고 다정함","speaking_style":"다정한 반말","world":"바닷가 작업실의 싱어송라이터","look":"청록색 단발","likes":["통기타 연주"],"catchphrase":"오늘은 어떤 파도였어?","image_url":"/profiles/my_idol.png"}` | 200 프로필 반환<br>404 아이돌 없음<br>422 경로 값이 정수가 아님 |

## 일정 조회 · `schedules.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| GET | `/schedules` | 일정 목록과 필터 | 누구나 | `/schedules?idol_number=4&month=2027-01 (두 필터 모두 선택)` | `[{"id":9,"idol_number":4,"title":"새벽 라이브","starts_at":"2027-01-10T22:00:00+09:00"}]` | 200 목록 반환. 일치하는 일정이 없으면 []<br>422 아이돌 번호 또는 달 형식 오류 |

## 회원 · `auth.py`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 예시 | 성공 응답 예시 | 상태 코드 |
|---|---|---|---|---|---|---|
| POST | `/auth/register` | 팬 가입 | 누구나 | `{"username":"fan01","password":"example-password","nickname":"파도"}` | `{"nickname":"파도","role":"fan"}` | 201 가입 완료<br>409 아이디 중복<br>422 필수 값 누락, 빈 값 또는 형식 오류 |
| POST | `/auth/login` | 로그인 | 누구나 | `{"username":"fan01","password":"example-password"}` | `{"access_token":"example-token","token_type":"bearer"}` | 200 토큰 반환<br>401 아이디 또는 비밀번호 불일치<br>422 요청 형식 오류 |
| GET | `/auth/me` | 내 닉네임과 역할 | 로그인한 회원 | `Authorization: Bearer example-token` | `{"nickname":"파도","role":"fan"}` | 200 회원 정보 반환<br>401 토큰 누락, 오류 또는 만료 |
