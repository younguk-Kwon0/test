# 문제 2 회원가 검증 기준 — 지킬 기능과 재현 테스트

- 검증 기준 = 고치기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 1단계(문제 재현)에서 본 문제를 재현하는 조건(재현 테스트)의 목록이다. 회귀 테스트가 「지킬 기능」 표를, 재현 테스트가 「재현 테스트」 표를 검사한다.
- 개선 요청서: `docs/request-2.md` · 업무 규칙: `docs/rules-2.md`(P1~P4 · 제약 사항)
- 테스트가 「맞다」고 볼 금액은 **업무 규칙으로 계산한 값**이다. 지금 화면에 나오는 금액을 베끼지 않는다(베끼면 버그까지 정답이 된다).
- 표의 번호(R4 · C1 …)는 「기능 한 줄 → 테스트(`test_r4_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 문제 기록 · 재현 | 1단계 문제 재현 | Claude(재서 채우고 내가 승인) |
| 문제 기록 · 원인 분석 추천안, 영향 범위 표의 앞 세 칸 | 2단계 원인 · 범위 | Claude(내가 읽고 판단) |
| 지킬 기능 · 재현 테스트 표의 비어 있는 칸, 영향 범위 표의 마지막 칸, 비교표 | 3단계 기능 중심 테스트 | Claude(내가 쓰기 확인 창에서 확인) |

## 문제 기록

### 재현 — 1단계에 Claude가 재서 채운다(쓰기 확인 창에서 내가 보고 승인한다)

보낼 말: 교안 「1단계 문제 재현」 장의 측정 프롬프트를 내가 Claude 창에 보낸다. 측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 화면 | 보인 금액·문구 |
|---|---|
| 목록(식빵·하드빵)의 골드 회원가 | 3,910원 |
| 상세 회원가 | 3,910원 |
| 장바구니 단가 / 합계 | 3,920원 / 7,840원 |
| 주문 완료 금액 | 7,820원 |
| 헤더 배너 문구 | 「골드 회원 10% 할인」 |

- 업무 규칙으로 계산한 회원가와 다른 화면: 규칙(P2)으로 계산한 회원가 = 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원, 2개 줄 금액·합계(P3) = 3,910 × 2 = 7,820원. 목록(3,910원) · 상세(3,910원) · 주문 완료(7,820원)는 규칙과 같고, **장바구니**가 다르다: 단가 3,920원(규칙 3,910원), 합계 7,840원(규칙 7,820원). 헤더 배너는 현재 설정(10%)에서는 「골드 회원 10% 할인」으로 P4와 같다. 참고: 할인율을 15%로 덮어쓰면 장바구니 · 주문 · 헤더 배너 3곳이 따라가지 않는다(설정 반영 2/5). 주문 완료는 지금 설정에서 금액이 맞지만 설정을 따르지 않는다.

### 원인 분석 추천안 — 2단계(원인 · 범위)에 분석이 끝나면 Claude가 채운다(내가 쓰기 확인 창에서 읽고 판단한다)

「함께 영향받는 화면」 = 바꿀 코드를 함께 쓰는 다른 화면이다(예: 문제 1에서는 상품 상세의 별점 · 홈의 종류 메뉴).

- 원인: 회원가 계산이 네 곳에 따로 있다. 설정 `MEMBER_DISCOUNT_RATES`를 읽는 곳은 상세(`catalog/shop_views.py:17-19`)와 목록 필터(`catalog/templatetags/member.py:16-18`) 둘뿐이고, 같은 값을 `(price × (100 − 할인율) // 100)`에서 10원 미만 버림한다. 장바구니(`shop_views.py:70`)와 주문(`shop_views.py:92`)은 설정을 읽지 않고 `0.9`를 직접 적었고 끝자리 처리도 서로 다르다. 장바구니: `4350 × 0.9 = 3915.0` → `Decimal(3915.0).quantize(Decimal("1E1"), ROUND_HALF_UP)`(10원 단위 반올림) = 3,920원, 2개 7,840원. 주문: `int(3915.0) // 10 * 10`(버림) = 3,910원, 2개 7,820원. 상세: `4350 × 90 // 100 = 3915`, `3915 − 3915 % 10` = 3,910원. 헤더 배너 문구 「골드 회원 10% 할인」도 템플릿에 적혀 있다(`templates/partials/header_extra.html:11`). 그래서 15%로 바꾸면 설정 1곳 + 코드 3곳(`shop_views.py:70` · `:92` · `header_extra.html:11`) = 4곳이 걸린다(측정 「15%로 바꿀 곳」 4와 같다).
- 추천 방법과 이유: **A안(수정) — 할인율을 읽고 금액을 계산하는 곳을 `catalog/templatetags/member.py` 한 곳으로 모은다.** `member.py`에 `discount_rate(tier)`(설정 `MEMBER_DISCOUNT_RATES`를 읽는 유일한 곳)를 두고 `member_price`가 이를 쓰게 한다. 상세(`shop_views.product_detail`, `:17-19`) · 장바구니(`cart_view`, `:68-72`) · 주문(`order_create`, `:91-94`)의 골드 계산은 `member_price`를 부르게 바꾸고(일반 등급은 지금처럼 `product.price` 그대로 — P1), `catalog/context_processors.py`의 `member()`는 `discount_rate`로 `member_discount_rate`를 넘기며, 배너는 `골드 회원 {{ member_discount_rate }}% 할인`으로 적는다. 파일 4개를 바꾸고 화면 값(3,910원 · 7,820원 · 배너 문구)과 형식은 그대로다(제약 4). 설정 참조 2곳 → 1곳(`member.py`), 하드코딩 3곳 → 0곳이라 G2(설정 참조 1곳 · 하드코딩 0곳)를 만족하고, 15%로 바꾸면 4350 × 85 // 100 = 3697 → 3,690원이 목록 · 상세 · 장바구니 · 주문에, 배너에 「골드 회원 15% 할인」이 나와 G1(5/5)도 만족한다(읽은 대로 계산, 돌려 보지 않음 — 추측). 설정값 자체를 15%로 바꾸는 방법은 제약 3, 뷰마다 `* 0.9`를 계속 두는 방법은 제약 1 · 2, 템플릿에 「15%」를 적는 방법은 제약 2를 어겨 처음부터 뺐다. B안(새 `catalog/pricing.py`에 모으고 뷰 · 필터 · 컨텍스트 프로세서가 모두 그것을 부름)은 파일이 5개이고 화면 값은 같아서 바꾸는 파일이 적은 A안을 추천한다. 뷰와 컨텍스트 프로세서가 `templatetags` 모듈의 함수를 가져다 쓰는 점(함수 이름 · 위치에 의존)은 A안의 약점이다. **정정:** 문제 2 담당이 처음 낸 A안(파일 3개, 컨텍스트 프로세서가 설정을 새로 읽음)은 설정 참조가 3곳이 되어 G2를 통과하지 못해 위와 같이 고쳤다. 비교는 `notes/analysis-2.md` 4절.
- 수정 파일(이 파일만 수정 스킬이 고친다 — 경로만): catalog/templatetags/member.py · catalog/shop_views.py · catalog/context_processors.py · templates/partials/header_extra.html
- 건드리지 않을 파일: templates/catalog/cart.html · templates/catalog/order_complete.html · templates/catalog/product_list.html · templates/catalog/product_detail.html · templates/base.html · bakery/settings.py(제약 3: 할인율 설정값) · catalog/models.py · catalog/views.py · catalog/urls.py · reservations/ 전체 · 테스트와 제공 도구 · harness의 .py · seed
- 함께 영향받는 화면: 헤더 배너(`header_extra.html`)와 컨텍스트 프로세서(`member()`)는 모든 화면이 실행한다 — 홈 `/` · 목록 `/products/` · 상세 `/products/<slug>/` · 장바구니 `/cart/` · 주문 완료 `/order/<번호>/` · 예약 `/reservations/new/` · 예약 완료(모두 `base.html:57`이 포함하고 `render(request, …)`로 그려서 컨텍스트 프로세서가 실행된다, `reservations/views.py:27 · 39 · 75 · 84`). 값이 바뀌는 화면은 장바구니와 주문 완료뿐이고 나머지는 키가 하나 늘 뿐 보이는 글자가 같아야 한다.
- 영향 요약(한 문장 — 기능마다의 근거는 아래 「영향 범위」 표): 파일 4개를 바꾸면 장바구니의 골드 단가 · 줄 금액 · 합계, 주문 완료의 골드 금액, 상품 목록 · 상세의 골드 회원가(값은 그대로), 모든 화면 헤더 배너의 할인율 문구가 영향을 받는다.
- 자세한 분석: `notes/analysis-2.md`

## 지킬 기능 (회귀 테스트: 고치기 전후 모두 통과)

데이터 · 금액 칸은 3단계(기능 중심 테스트)에 테스트 스킬이 채운다. 금액은 업무 규칙으로 계산한 값과 그 식이다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 확인할 화면과 입력 | 규칙으로 계산한 금액·문구 (식) |
|---|---|---|---|
| P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | 일반 등급, 정가 4,350원 상품 2개 / 정가 2,995원 상품 3개: 목록 → 상세 → 장바구니 → 주문 완료. 같은 4,350원 상품을 골드로 목록 · 상세 · 주문 완료 | 일반: 단가 4,350원(줄 금액 4,350 × 2 = 8,700원) · 2,995원 3개는 줄 금액 2,995 × 3 = 8,985원 · 배너 없음 / 골드: 4,350 × 90 ÷ 100 = 3,915 → 3,910원 |
| P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 골드 등급, 정가 4,350원 · 5,000원 · 2,990원 상품 1개씩: 목록 · 상세 · 주문 완료 단가(5,000원 · 2,990원은 장바구니 단가도. 4,350원의 장바구니 단가는 C1이 맡는다) | 4,350 × 90 ÷ 100 = 3,915 → 3,910원 / 5,000 × 90 ÷ 100 = 4,500 → 4,500원 / 2,990 × 90 ÷ 100 = 2,691 → 2,690원 |
| P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 골드 등급: ① 4,350원 상품 2개 주문 ② 5,000원 상품 2개의 장바구니 줄 금액 · 합계 · 주문 금액 ③ 4,350원 2개 + 5,000원 1개 주문(화면 주문 금액 · 저장된 주문 합계와 줄 금액) | ① 3,910 × 2 = 7,820원 ② 4,500 × 2 = 9,000원 ③ 7,820 + 4,500 = 12,320원(저장된 줄 금액 7,820원 · 4,500원) |
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 할인율 10%(설정 그대로)인 골드 등급: 홈 · 목록 · 상세 · 장바구니 · 예약 new · 주문 완료 | 「골드 회원 10% 할인」 |
| P5 | 일반 등급에는 헤더 배너가 보이지 않는다 | 같은 상품 상세를 일반 등급으로, 이어서 골드 등급으로 | 일반: 배너 없음 / 골드: 배너 있음 (추측: 규칙에 문장이 없고 `header_extra.html:11`에서 끌어냈다) |
| P6 | 머리글에서 회원 등급을 적용하면 보던 화면으로 돌아온다 | 일반 등급으로 상품 상세를 보다가 골드를 적용(next = 보던 주소) | 같은 상품 상세로 돌아오고 골드 회원가 4,350 × 90 ÷ 100 = 3,915 → 3,910원이 보인다 (추측: `header_extra.html:3` · `shop_views.py:31-37`에서 끌어냈다) |

## 재현 테스트 (1단계의 문제를 재현: 고치기 전에는 실패가 정상, 고친 뒤 통과)

| 번호 | 문제 (한 줄) | 확인할 화면과 입력 | 통과 조건 |
|---|---|---|---|
| C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개: 상세 → 장바구니 → 주문 | 골드, 호두 깜빠뉴 2개: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 |
| G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개, 할인율 15%로 덮어쓴 설정: 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 | 테스트 안에서만 할인율을 15%로 덮어쓰고(`override_settings`) `follow_report()`로 다섯 곳 모두 따름(5/5) |
| G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 입력 없음: 앱 코드(`catalog/`의 `.py` · `templates/`의 `.html`)를 훑는다 | `source_report()`: 설정 참조 1곳, 하드코딩 0곳 |

- C1은 지금 틀린 **알려진 버그**다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
- 설정 참조 = 앱 코드가 할인율 설정 `MEMBER_DISCOUNT_RATES`에 접근하는 곳이다. 하드코딩 = 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)에 할인 숫자나 문구(`0.9`, `10%` 등)를 직접 적은 곳이다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

이번 수정이 어디까지 영향을 주는지를 **기능의 말로** 적는 표다. 왼쪽에서 오른쪽으로 읽는다: 무엇을 바꾸나 → 어느 기능이 영향을 받나 → 근거 → 그 기능을 어느 테스트가 지키나.

- 2단계(원인 · 범위): 원인 분석이 앞의 세 칸을 채운다. 바꿀 함수 · 템플릿마다 그것을 쓰는 곳을 검색해, 영향을 받는 기능을 화면의 말로 적는다. 「지킬 기능」 표에 있는 기능이면 번호를 괄호에 적고, 없으면 「새 기능」이라고 적는다.
- 3단계(기능 중심 테스트): 테스트 스킬이 마지막 칸을 채운다. 영향을 받는 기능마다 그 코드를 실행하는 테스트 번호를 적고, 테스트가 없는 기능은 이유를 적는다.
- 영향을 받는 기능이 내 체크리스트(`notes/keep-2.md`)에 없으면 ★ 줄로 더한다. 검사 출력은 이 표의 기능에 ★를 붙이고, 테스트가 없는 기능을 `[영향 범위]` 줄로 알린다.

| 바꿀 코드 (파일:함수) | 영향을 받는 기능 (어느 화면의 무엇) | 근거 (쓰는 곳 파일:줄) | 실행하는 테스트 |
|---|---|---|---|
| catalog/shop_views.py:cart_view | 장바구니에서 골드 회원의 단가 (P2 · C1) | 단가 계산 `shop_views.py:68-72`, 화면 `templates/catalog/cart.html:13` | P2 → test_p2_gold_cart_unit_for_prices_the_cart_already_gets_right (4,350원 단가는 C1 → test_c1_cart_unit_equals_detail_price_and_cart_total_equals_order_total) |
| catalog/shop_views.py:cart_view | 장바구니의 줄 금액과 합계 (P3) | `shop_views.py:73-74`(단가 × 수량 · 합계), `cart.html:15 · 19` | P3 → test_p3_gold_cart_line_and_total_for_price_the_cart_gets_right · test_p1_basic_sees_list_price_on_every_screen |
| catalog/shop_views.py:cart_view | 장바구니에서 일반 등급의 정가 단가 (P1) | `shop_views.py:71-72`(else 분기 — 골드 분기만 바꾸므로 그대로여야 한다) | P1 → test_p1_basic_sees_list_price_on_every_screen · test_p1_basic_three_items_at_2995 |
| catalog/shop_views.py:order_create | 주문 완료에서 골드 회원의 단가 (P2) | 단가 계산 `shop_views.py:91-94`, 화면 `templates/catalog/order_complete.html:12` | P2 → test_p2_gold_price_floors_to_10won |
| catalog/shop_views.py:order_create | 주문 완료의 줄 금액과 주문 금액, 저장되는 주문 줄 · 합계 (P3) | `shop_views.py:95-99`, `order_complete.html:14 · 18` | P3 → test_p3_gold_order_line_is_unit_times_quantity · test_p3_gold_order_total_is_sum_of_lines |
| catalog/shop_views.py:order_create | 주문 완료에서 일반 등급의 정가 단가 (P1) | `shop_views.py:93-94`(else 분기) | P1 → test_p1_basic_sees_list_price_on_every_screen · test_p1_basic_three_items_at_2995 |
| catalog/templatetags/member.py:member_price · discount_rate(새) | 상품 목록의 골드 회원가 칸(P2) — 값은 그대로, 설정을 읽는 유일한 곳이 된다(G1 · G2) | 필터 호출 `templates/catalog/product_list.html:22`, 계산 `member.py:14-18` | P2 → test_p2_gold_price_floors_to_10won · test_p1_same_product_gold_shows_member_price_not_list_price. G1 → test_g1_all_five_screens_follow_the_discount_setting · G2 → test_g2_discount_rate_read_from_one_setting_and_not_hardcoded |
| catalog/shop_views.py:product_detail | 상품 상세의 골드 회원가(P2) — 값은 그대로, 설정을 직접 읽던 줄을 함수 호출로 바꾼다(G2) | `shop_views.py:14-19`, 화면 `templates/catalog/product_detail.html:9` | P2 → test_p2_gold_price_floors_to_10won · test_p6_applying_tier_returns_to_same_page. G2 → test_g2_discount_rate_read_from_one_setting_and_not_hardcoded |
| catalog/shop_views.py:cart_view · order_create | 장바구니 · 주문이 할인율 설정 한 곳만 따른다 (G1 · G2) | 호출처: 장바구니 `catalog/urls.py:12`, 주문 `catalog/urls.py:15`(`cart.html:20`의 주문하기 버튼이 보냄) | G1 → test_g1_all_five_screens_follow_the_discount_setting · G2 → test_g2_discount_rate_read_from_one_setting_and_not_hardcoded · C1 → test_c1_cart_unit_equals_detail_price_and_cart_total_equals_order_total |
| catalog/context_processors.py:member (공용) | 헤더 배너의 할인율 문구 (P4) — 모든 화면 | `settings.py:43`(모든 템플릿 렌더에서 실행), `header_extra.html:11`이 읽는다 | P4 → test_p4_banner_shows_applied_rate_on_every_screen · G1 → test_g1_all_five_screens_follow_the_discount_setting |
| catalog/context_processors.py:member (공용) | 새 기능: 일반 등급 · 골드 모두 화면의 등급 이름 · 목록 회원가 칸 표시 · 헤더 장바구니 개수가 그대로인지(키만 하나 추가) | `member_tier`: `header_extra.html:6 · 7 · 11`; `member_tier_label`: `cart.html:5`; `show_member_price`: `product_list.html:14 · 22`, `product_detail.html:9`; `member_tier`: `product_list.html:22`; `cart_count`: `nav_extra.html:1` | 일반 · 골드 화면 표시는 test_p1_basic_sees_list_price_on_every_screen · test_p1_same_product_gold_shows_member_price_not_list_price · test_p6_applying_tier_returns_to_same_page가 함께 실행한다. 등급 이름 · 헤더 장바구니 개수 표시는 전용 테스트 없음(체크리스트에 없는 기능이라 만들지 않았다 — 추측) |
| templates/partials/header_extra.html:11 (공용) | 헤더 배너의 할인율 문구 (P4) — `base.html:57`이 포함하므로 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 예약 new · 예약 done(`templates/reservations/new.html:1` · `done.html:1` · `catalog/home.html:1`이 `base.html`을 확장) 모두에서 실행 | `templates/base.html:57`, `reservations/views.py:27 · 39 · 75 · 84` | P4 → test_p4_banner_shows_applied_rate_on_every_screen (홈 · 목록 · 상세 · 장바구니 · 예약 new · 주문 완료를 연다. 예약 done 화면은 열지 않는다) |
| templates/partials/header_extra.html (공용) | 새 기능: 일반 등급에는 배너가 안 보이고, 등급 선택(일반/골드)을 누르면 그 화면으로 돌아온다 | `header_extra.html:2-11`(등급 폼 · `if member_tier == "gold"`), `shop_views.py:31-37`(set_tier) | P5 → test_p5_banner_hidden_for_basic_shown_for_gold · P6 → test_p6_applying_tier_returns_to_same_page |

## 비교표 — 규칙으로 계산한 값과 지금 코드가 낸 값 (3단계에 테스트를 돌린 뒤 Claude가 채운다)

회귀는 같아야 하고(지금 코드도 규칙을 지킨다), 재현은 지금 달라야 한다(4단계 수정에서 고칠 이번 문제다). 회귀인데 다르면 Claude가 멈추고 묻는다.

| 번호 | 규칙으로 계산한 값 | 지금 코드가 낸 값 | 같나 | 뜻 |
|---|---|---|---|---|
| P1 | 일반: 4,350원 · 2,995원 그대로(줄 금액 8,700원 · 8,985원), 배너 없음 / 골드 4,350원: 3,910원 | 같음(테스트 3개 통과) | 같다 | 일반 등급 정가는 지금도 규칙대로다. 지킬 기능 |
| P2 | 4,350원 → 3,910원 · 5,000원 → 4,500원 · 2,990원 → 2,690원 | 같음(목록 · 상세 · 주문 완료 단가, 5,000원 · 2,990원의 장바구니 단가까지 통과) | 같다 | 4,350원의 장바구니 단가만 3,920원으로 다르고 C1이 맡는다 |
| P3 | 3,910원 × 2 = 7,820원 · 4,500원 × 2 = 9,000원 · 7,820원 + 4,500원 = 12,320원(저장된 줄 금액 7,820원 · 4,500원) | 같음(테스트 3개 통과) | 같다 | 주문 금액과 저장된 값은 규칙대로다 |
| P4 | 할인율 10% → 「골드 회원 10% 할인」(홈 · 목록 · 상세 · 장바구니 · 예약 new · 주문 완료) | 같음(통과) | 같다 | 지금 설정(10%)에서는 맞다. 설정을 따르는지는 G1이 맡는다 |
| P5 | 일반: 배너 없음 / 골드: 배너 있음 | 같음(통과) | 같다 | 지킬 기능(추측: 규칙에 문장이 없다) |
| P6 | 골드 적용 → 같은 상세로 돌아오고 회원가 3,910원 | 같음(통과) | 같다 | 지킬 기능(추측: 규칙에 문장이 없다) |
| C1 | 장바구니 단가 = 상세 회원가(3,910원), 장바구니 합계 = 주문 금액(7,820원) | 장바구니 단가 3,920원 · 상세 회원가 3,910원 (합계 7,840원 · 주문 7,820원) | 다르다 | 알려진 버그가 재현됨(고치기 전 실패가 정상) |
| G1 | 할인율 15%에서 다섯 화면 모두 3,690원 · 「골드 회원 15% 할인」(5/5) | 설정 반영 화면 2/5 (장바구니 3,920원 · 주문 3,910원 · 배너 「골드 회원 10% 할인」이 따르지 않음) | 다르다 | 알려진 버그가 재현됨(고치기 전 실패가 정상) |
| G2 | 설정 참조 1곳 · 하드코딩 0곳 | 설정 참조 2곳 · 하드코딩 3곳 | 다르다 | 알려진 버그가 재현됨(고치기 전 실패가 정상) |

## 테스트 작성 규칙

- 테스트 파일: `catalog/tests/test_2_features.py`(회귀) · `catalog/tests/test_2_problem.py`(재현). 테스트 이름은 이 문서의 번호로 시작한다(`test_p2_…` · `test_c1_…` · `test_g1_…`).
- 제공 도구(고치지 않는다):
  - `catalog/tests/pricing_flow.py`: `screen_prices(client, slug, quantity, tier)` — 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 하고, 다섯 곳에 보이는 금액과 문구를 읽는다
  - `harness/problems/p2_member_price.py`: `follow_report(seen)`(할인율 15%일 때 다섯 곳이 따르는가), `source_report()`(설정 참조와 하드코딩 위치)
  - `catalog/tests/factories.py`: `make_category` · `make_product`

## 하지 말 것

- 베이스라인 커밋(`baseline-2` 태그) 뒤 테스트 · 검증 기준(「문제 기록」 절은 빼고) · 검증 도구 · seed 수정
