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
