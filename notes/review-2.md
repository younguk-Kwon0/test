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
