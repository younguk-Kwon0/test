# 문제 2 코드 리뷰 — review-diff 결과

수정 대화를 모르는 서브에이전트(`review-diff`, `agent: Explore`)가 `baseline-2`부터 작업 폴더까지의 `git diff` · `git status`와 검사 출력을 직접 읽고 낸 결과다. 이 파일은 부른 쪽(수정)이 저장했다.

**결론: 필수 수정 없음.**

| 항목 | 판정 | 근거 |
|---|---|---|
| 약속한 범위 | 지킴 | `git status`와 `git diff baseline-2 --stat`에서 바뀐 파일은 4개뿐이다: `catalog/context_processors.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`. `harness/CONTRACT-2.md`의 「수정 파일」과 같다. `bakery/settings.py`(제약 3) · 테스트 · `harness/`의 `.py` · seed · `bakery/diagnostics.py`는 바뀌지 않았다. 추적되지 않는 새 파일도 없다 |
| 기능 그대로 | 유지 | `check.py 2`에서 회귀 테스트 6개 중 6개 통과(P1~P6). `test_2_ids.py` 3개 중 3개 통과. 영향 범위 표의 기능 9개 중 테스트가 없는 기능 0개 |
| 계산 규칙 | 안 바뀜 | `member_price`의 식(`price*(100-rate)//100`, 10원 미만 버림)은 원래대로다. 상세 화면과 목록은 같은 식을 그대로 쓴다 |
| 일반 등급(P1) | 유지 | 장바구니와 주문의 `else` 분기는 `product.price` 그대로다 |
| 요청 완료 조건 | 충족 | 재현 테스트 C1 · G1 · G2가 모두 통과. 배너는 `{{ member_discount_rate }}%`로 바뀌었다(P4) |
| 일반적인 코드 | 맞음 | 테스트 값에 맞춘 분기나 상수가 없다. 할인율은 `discount_rate()` 한 곳에서만 설정을 읽는다. 장바구니 · 주문의 `0.9` 부동소수 계산은 사라졌다 |
| 제약 | 지킴 | 제약 1: 설정은 한 곳에서만 읽는다. 제약 2: 뷰와 템플릿에 숫자나 문구가 남지 않았다. 제약 3: 설정값은 그대로다. 제약 4: 금액 표시 형식과 화면 구성은 그대로다 |

## 필수 수정

없음

## 참고

- `catalog/templatetags/member.py:17`: `discount_rate`가 `.get(tier, 0)`을 쓴다. 이전 코드는 알 수 없는 등급이면 `KeyError`가 났다. 지금은 할인 없이 넘어간다. 등급은 `shop_views.py`의 `TIERS`로 제한되어 실제로 닿을 일은 거의 없다. 그래도 설정에서 등급을 빼면 오류가 드러나지 않고 조용히 정가로 처리된다.
  - (저장한 쪽의 설명) `.get`을 쓴 이유: `discount_rate`를 모든 화면이 실행하는 컨텍스트 프로세서가 부르기 때문이다. `[]`를 쓰면 알 수 없는 등급 하나가 모든 화면을 500으로 만들 수 있다. 조용히 정가로 처리되는 것이 싫으면 `[]`로 되돌릴 수 있다. 사람이 정할 일이다.
- `catalog/context_processors.py:3`: 컨텍스트 프로세서가 `templatetags.member` 모듈 함수를 가져다 쓴다. `notes/analysis-2.md` 4절에서 정한 A안 그대로이고 범위 안이다. 나중에 `pricing.py`로 옮기면 의존 방향이 더 자연스럽다.
- 작업 폴더의 줄바꿈이 LF여서 git이 CRLF 경고를 낸다. 내용과는 관계없다.

## 리뷰가 확인하지 못한 것

- `[범위]` 줄은 리뷰가 직접 돌리지 않고 `git diff`로 확인했다. 수정한 쪽이 돌린 출력은 `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`다.

---

# 두 번째 리뷰 — code-review 절차(Standards · Spec)

리뷰 범위: `baseline-2` ~ `fixed-2`. 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 CLAUDE.md로 봤다(이슈 트래커 · 용어집 · 설계 결정 기록은 이 저장소에 없어 건너뜀). 담당 서브에이전트가 낸 보고를 메인 대화가 덧붙였다.

**결론: 필수 수정 없음.** `git diff baseline-2 fixed-2`는 앱 파일 4개와 `notes` · `FEATURE_MAP`뿐이고, 두 축 모두 위반을 찾지 못했다.

## Standards
- **필수 수정: 없음.** 원인에 직접 관련된 코드만 고쳤고, 제약 1~4를 지켰다. 설정을 읽는 곳은 `catalog/templatetags/member.py:17` 한 곳이고, 배너는 `{{ member_discount_rate }}`(`templates/partials/header_extra.html:11`)로 바뀌었다. 금지 파일(테스트 · 제공 도구 · `harness`의 `.py` · seed · `bakery/diagnostics.py`)은 diff에 없다.
- 참고
  1. `catalog/shop_views.py:7`: `member_price as discounted_price` 별칭. 같은 함수에 이름이 둘이라 헷갈릴 수 있는 정도(판단 사항).
  2. `catalog/shop_views.py:63-66` · `:85-88`: `if tier == "gold": … else: product.price` 분기가 장바구니와 주문에 같은 모양으로 남았다(중복 가능성). 일반 등급은 할인율 0이라 분기 없이도 같은 값이지만, 이 구조는 이번 수정 이전부터 있었고 원인과 직접 관련이 없어 범위를 지킨 것이 맞다. **앞 리뷰에 없던 새 참고.**
  3. `catalog/context_processors.py:3`: `templatetags.member`를 가져다 쓴다 — 앞 리뷰와 같음(`notes/analysis-2.md` A안, 범위 안).
  4. `catalog/templatetags/member.py:17`: `.get(tier, 0)` — 앞 리뷰와 같음.

## Spec
- **필수 수정: 없음.** 「골드 금액이 모든 화면에서 P1~P4대로 같다」 충족: 목록 3,910 / 상세 3,910 / 장바구니 3,910원 · 합계 7,820원 / 주문 7,820원 / 배너 「골드 회원 10% 할인」. 「설정 한 곳만 바꾸면 다섯 화면이 따라간다」 충족: 설정 반영 5/5 · 하드코딩 0곳 · 15%로 바꿀 곳 1곳. P1(일반 등급 정가)은 `else` 분기가 `product.price` 그대로다.
- 참고: `discount_rate`의 `.get(tier, 0)`은 이전 `KeyError`를 정가 처리로 바꾼다. 요청에는 없는 동작 변화지만 실사용 경로(`TIERS` 제한)에서는 닿지 않는다 — 앞 리뷰와 같음.

## 확인하지 못한 것 · 알아 둘 일
- 이 리뷰는 `[범위]`를 직접 확인하지 않았다. 담당이 리뷰 중 `check.py 2 --label after`를 돌렸는데, 그때 HEAD에는 이미 문제 3 수정(`6c95c30`)이 들어 있어서 `[범위] 실패 — 범위 밖 1개(reservations/views.py)`가 나왔다. 교안이 미리 경고한 현상이고 문제 2 수정의 위반이 아니다. 문제 2의 `[범위]`는 `fixed-2` 시점에서 `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개`로 확인했다. **이 명령은 문제 2에 다시 돌리지 않는다**(`harness/results/2/measure-after.json`이 덮어써질 수 있다).
- 뮤테이션 검사(`mutate.py 2`)는 이 리뷰에서 돌리지 않았다.
