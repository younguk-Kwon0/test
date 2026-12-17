# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

문제 2 담당 서브에이전트가 코드를 읽고 낸 분석을 메인 대화가 `catalog/shop_views.py` · `bakery/settings.py` · `header_extra.html`과 대조해 확인한 뒤 기록했다(서브에이전트는 `notes/`를 쓰지 못한다). 코드는 고치지 않았다. 계산값은 읽은 코드로 계산한 값이며 직접 돌려 본 것이 아니다. 추천 방법은 재현 테스트 G2의 기준(설정 참조 1곳)을 따져 담당의 처음 추천을 **고쳤다**(4절).

## 1. 요청 주소에서 코드까지

| 화면 | 주소 → 뷰 | 금액을 만드는 곳 |
|---|---|---|
| 목록 | `/products/` → `catalog/views.py:product_list` | 템플릿 `product_list.html:22`의 필터 `member_price` → `templatetags/member.py:14-18`. 설정 `MEMBER_DISCOUNT_RATES[tier]`를 읽는다(`:16`) |
| 상세 | `/products/<slug>/` → `shop_views.py:14` `product_detail` | `:17-19`. 설정을 읽고 `price*(100-rate)//100`에서 `-%10`으로 버림 |
| 장바구니 | `/cart/` → `shop_views.py:59` `cart_view` | `:68-72`. **설정을 읽지 않는다.** `Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)` |
| 주문 | `/order/` POST → `shop_views.py:78` `order_create` → `/order/<번호>/` | `:91-94`. **설정을 읽지 않는다.** `int(price*0.9)//10*10` |
| 헤더 배너 | 모든 화면 → `templates/base.html:57` → `partials/header_extra.html:11` | 문구 「골드 회원 10% 할인」이 템플릿에 적혀 있다. 컨텍스트 프로세서(`context_processors.py`)는 등급만 넘기고 할인율은 넘기지 않는다 |

## 2. 3,910원과 3,920원이 나오는 계산(정가 4,350원, 골드)

- 상세: 4350 × (100−10) // 100 = 3915 → 3915 − 3915 % 10 = **3,910원**
- 목록: 같은 식(`member.py:17-18`) = **3,910원**
- 장바구니: 4350 × 0.9 = 3915.0 → 10원 단위 반올림(ROUND_HALF_UP). 3915는 3910과 3920의 한가운데라서 올림 → **3,920원**, 2개 = 7,840원
- 주문: int(3915.0) = 3915 → 3915 // 10 × 10 = **3,910원**, 2개 = 7,820원
- 규칙(P2 · P3)의 정답은 3,910원과 7,820원이다. 틀린 곳은 장바구니 하나다. 1단계 재현 표(3,910 / 3,910 / 3,920 · 7,840 / 7,820 / 「10%」)와 모두 맞는다.

## 3. 15%로 바꿀 곳

설정 `bakery/settings.py:69` 1곳 + 코드 3곳(`shop_views.py:70` · `shop_views.py:92` · `header_extra.html:11`) = **4곳**. 측정(`15%로 바꿀 곳: 4곳`, 설정 참조 2 · 하드코딩 3)과 같다. 15%로 덮어쓰면 목록 · 상세는 3,690원(따름), 장바구니 3,920원 · 주문 3,910원 · 배너 「10%」는 따르지 않는다(설정 반영 2/5).

## 4. 어떻게 고치나 — 방법 비교

처음부터 뺀 방법: 설정값을 15%로 바꾸기(제약 3) · 뷰마다 `*0.9`를 계속 두기(제약 1 · 2) · 템플릿에 「15%」를 적기(제약 2).

재현 테스트 G2의 통과 조건은 **설정 참조 1곳 · 하드코딩 0곳**이다(`harness/problems/p2_member_price.py`의 `source_report()`가 `settings.MEMBER_DISCOUNT_RATES`를 읽는 줄을 센다). 지금은 `shop_views.py:17`과 `member.py:16` 두 곳이다.

| | A안(추천, 정정) | B안 |
|---|---|---|
| 하는 일 | `member.py`에 `discount_rate(tier)`를 두어 설정을 읽는 유일한 곳으로 만들고, 상세 · 장바구니 · 주문이 `member_price`를 부르게 하며, 컨텍스트 프로세서가 `discount_rate`로 배너 할인율을 넘긴다 | 새 모듈 `catalog/pricing.py`에 계산과 할인율 함수를 만들고 뷰 · 필터 · 컨텍스트 프로세서가 모두 거기를 부른다 |
| 바꾸는 파일 | **4개**: `templatetags/member.py` · `shop_views.py` · `context_processors.py` · `header_extra.html` | 5개: `pricing.py`(새) + 위 4개 |
| 설정 참조 · 하드코딩 | 2곳 → 1곳 · 3곳 → 0곳 | 같음 |
| 잰 값(읽은 대로 계산) | 장바구니 3,920 → 3,910원, 합계 7,840 → 7,820원. 15%: 4350 × 85 // 100 = 3697 → 3,690원이 네 곳, 배너 「15% 할인」(5/5) | 같음 |
| 깨지기 쉬운 곳 | 뷰와 컨텍스트 프로세서가 `templatetags` 모듈 함수에 기댄다. 일반 등급에 이 함수를 부르면 정가의 끝자리가 버려지므로 일반 분기는 `product.price` 그대로 둔다(P1) | 파일이 늘어 범위 이탈 위험이 크다 |

**정정:** 담당이 처음 추천한 A안(3개 파일: 컨텍스트 프로세서가 설정을 새로 읽음)은 설정 참조가 2곳에서 3곳이 되어 G2를 영원히 통과하지 못한다. 담당은 제약 1~4만 보고 G2까지 따지지 않았다. 설정을 읽는 곳을 `member.py`로 모으는 방식으로 고치면 파일이 4개가 된다.

**추천: A안(수정).** 화면 값은 같고 G2를 만족하며 바꾸는 파일이 B안보다 적다.

참고: `Decimal` · `ROUND_HALF_UP` import는 `cart_view`에서만 쓰이므로 장바구니 계산을 바꾸면서 같이 지워야 한다. `product_detail`의 계산식은 맞고 값도 같지만, 설정을 직접 읽는 줄이라 G2 때문에 함수 호출로 바꾼다.

## 5. 범위

- **수정 파일**: `catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- **건드리지 않을 파일**: `bakery/settings.py`(제약 3) · `templates/catalog/cart.html` · `order_complete.html` · `product_list.html` · `product_detail.html` · `templates/base.html` · `catalog/models.py` · `catalog/views.py` · `catalog/urls.py` · `reservations/` 전체 · 테스트와 제공 테스트 도구 · `harness/`의 `.py` · seed
- **함께 영향받는 화면**: `context_processors.py`와 `header_extra.html`은 모든 화면이 실행한다 — 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 예약 `/reservations/new/` · 예약 완료(`base.html:57`이 포함하고 `reservations/views.py:27 · 39 · 75 · 84`가 `render(request, …)`로 그려 컨텍스트 프로세서도 실행된다). 값이 바뀌는 화면은 장바구니와 주문 완료뿐이다.

## 6. 지킬 기능 후보

체크리스트(`notes/keep-2.md`)에는 F-PRICING-001 하나뿐이다. 없는 기능: P2 · P3 · P4 전체, 그리고 새 기능 둘 — 일반 등급에는 배너가 안 보인다(`header_extra.html:11`의 `if member_tier == "gold"`), 등급 선택을 누르면 그 화면으로 돌아온다(`header_extra.html:3` · `shop_views.py:31-37`). 정답 데이터셋에는 규칙의 5,000 → 4,500원, 2,990 → 2,690원, 4,350 → 3,910원(끝자리 5, 반올림과 버림이 갈리는 경계)을 넣을 것을 권한다.

추측(코드로 확인하지 않음): 장바구니의 `Decimal(float)` · 주문의 `int(price*0.9)` 같은 부동소수 연산은 정가에 따라 한 자리 어긋날 수 있다. 주문 완료의 7,820원은 현재 설정에서 우연히 규칙과 같고, 설정을 따르지 않는 것이 진짜 결함이다.
