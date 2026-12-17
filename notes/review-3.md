# 문제 3 코드 리뷰 — review-diff 결과

수정 대화를 모르는 서브에이전트(`review-diff`, `agent: Explore`)가 `fixed-2`부터 작업 폴더까지의 `git diff` · `git status`와 검사 출력을 직접 읽고 낸 결과다. 비교 범위는 문제 2를 고친 커밋(`fixed-2`)부터이고, 테스트는 `baseline-3`에 커밋한 그대로다. 이 파일은 부른 쪽(수정)이 저장했다.

**결론: 필수 수정 없음.** 고친 두 줄은 원인에 직접 맞고, 범위도 지켰다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일 안에서만 변경 | 통과 | `git status`에 `reservations/views.py` 하나만 나온다. `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 | 영향 범위 표의 기능 | 통과 | `[회귀 테스트] 9개 중 9개 통과`. 9개 모두 ★: OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO · LIM · REJ |
| 기능 | 업무 규칙 계산이 바뀌었는지 | 변화 없음 | 바뀐 줄은 51줄과 67줄뿐이다. 판단 순서(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도), 안내 문구, 저장 코드, 한도 계산은 그대로다 |
| 요청 | 휴무 요일 판단(RP1, C1) | 완료 | `reservations/views.py:51`을 `pickup_date.weekday()`로 바꿨다. `closed_weekday`는 월요일이 0이라 같은 기준이다. C1 통과, `휴무 요일 경우 2건 중 2건이 규칙과 같음` |
| 요청 | 하루 한도 합계(RP6, C2) | 완료 | `reservations/views.py:67`을 `pickup_at__date=pickup_date`로 바꿨다. C2 통과, `하루 한도 경우 3건 중 3건이 규칙과 같음` |
| 요청 | 측정 | 통과 | `규칙과 같은 경우 5/5`. 전후 비교는 2에서 5로 늘었다 |
| 제약 | 제약 1~3(우선순위, 저장, 문구와 숫자) | 지킴 | PRIO · REJ · OK 테스트 통과, diff에 문구나 설정 값 변경이 없다 |
| 일반성 | 테스트 값에 맞춘 분기나 상수 | 없음 | 날짜와 요일을 비교하는 일반 식이다. `USE_TZ=True`, `TIME_ZONE="Asia/Seoul"`(`bakery/settings.py:59,61`)이라 `pickup_at__date`는 서울 시각 날짜로 견준다 |

## 필수 수정

없음

## 참고

- 검사 출력에 「커밋하지 않은 변경이 있는 상태에서 측정했다」는 알림이 두 건 나왔다. 비교는 유효하다. 커밋한 뒤 after만 다시 측정하면 기록이 깔끔하다.
- 이 리뷰에서는 `check.py all`을 돌리지 않았다(`check.py 3 --label after --base fixed-2`만 한 번). 마무리 때 호출한 쪽이 `all`을 돌린다.
- `notes/FEATURE_MAP.md`는 읽지 않았다(확인 못함). 이번 수정 파일은 `reservations/views.py` 하나이고, 매핑의 PICKUP 행은 이미 이 파일의 `reservation_new`를 가리킨다. 함수 이름이나 파일이 바뀌지 않아 매핑 수정은 필요 없다(저장한 쪽의 확인).

---

# 두 번째 리뷰 — code-review 절차(Standards · Spec)

리뷰 범위: `fixed-2` ~ HEAD(`6c95c30`). 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 CLAUDE.md로 봤다(이슈 트래커 · 용어집 · 설계 결정 기록은 이 저장소에 없어 건너뜀). 담당 서브에이전트가 낸 보고를 메인 대화가 덧붙였다.

**결론: 필수 수정 없음.** `git diff fixed-2 HEAD`에는 파일이 둘뿐이다: `notes/review-3.md`(새 파일, 메모)와 `reservations/views.py`(+3/−2). 변경은 규칙 RP1 · RP6에 맞고 시간대와 월 · 일 경계도 코드와 설정으로 따져 보니 맞다.

## Standards
- **필수 수정: 없음.** 수정 파일 밖은 건드리지 않았고, 금지 파일(seed · `bakery/diagnostics.py` · harness `.py` · 제공 테스트 도구)과 docs는 diff에 없다. 테스트 값에 맞춘 분기나 상수가 없다.
- 참고
  - `reservations/views.py:15`의 `WEEKDAYS`와 `reservations/status.py:12`의 `WEEKDAYS`는 같은 상수가 두 곳에 있다(중복 후보). 이번 diff에서 생긴 것이 아니라 원래 있던 것이고 수정 파일 범위 밖이라 기록만 한다.
  - `views.py:51`의 줄 끝 주석과 `:65`의 주석은 이유를 설명하는 쓸 만한 주석이다.

## Spec
- **필수 수정: 없음.**
  - RP1 휴무 요일(`views.py:51`): 원인이던 `strftime("%w")`는 일요일=0, 월요일=1이고 매장 설정은 월요일=0(`reservations/models.py:14`)이라 어긋났다. `date.weekday()`는 월=0…일=6이라 같은 기준이다. E2(월요일 거절)와 E3(일요일 허용)이 규칙대로 나온다. 요일을 정하는 `pickup_date`는 사용자가 입력한 날짜(`fromisoformat`)라 시간대 변환이 없다 — 「요일은 픽업 날짜의 서울 시각 기준」에 맞다. 월요일 00:00~23:59는 모두 `weekday()==0`이고 일요일 23:30도 일요일(6)이다.
  - RP6 하루 한도(`views.py:67`): `pickup_at__date=pickup_date`로 같은 날 전체를 더한다. E8 · E9와 요청서의 한도 경우(10개 + 10개 → 남은 수량 2개)가 맞는다. 합계 + 이번 수량 ≤ 한도라 한도를 딱 채우는 E9도 허용된다.
  - 시간대: `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`(`bakery/settings.py:59,61`)라 `__date`는 서울 날짜로 견준다. 08:00 서울 예약(UTC로는 전날)도 서울 날짜로 묶이고, `reservations/status.py:25`의 「예약 현황」 표도 같은 서울 날짜 기준이라 판단과 화면이 일치한다.
  - 제약 1~3: 판단 순서 · 안내 문구 · 저장과 알림 코드가 diff에서 바뀌지 않았다.
- 참고: `views.py:49`의 「오늘부터 7일 이내」 판정은 `now.date()`(서울 `localtime`)를 쓴다. 서울 기준이라 맞고 이번 수정과 무관하다.

## 확인하지 못한 것
- 이 리뷰는 검사 명령을 돌리지 않았다. 테스트 통과 수는 수정한 쪽이 잰 값(`[회귀 테스트] 9개 중 9개 통과` · `[재현 테스트] 2개 중 2개 통과`)이다.
- `pickup_at__date`가 SQLite에서 서울 시각으로 변환되는 동작은 Django의 일반 동작과 설정(`USE_TZ=True`)으로 판단했고 실제 SQL을 실행해 보지는 않았다(추측). 다만 E8 · E9를 포함한 재현 테스트 C2가 통과하고, 결과가 `status.py`와 같은 서울 날짜 기준이다.
- `notes/FEATURE_MAP.md`는 읽지 않았다.
