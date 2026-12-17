# 기능–코드–테스트 매핑

수정이 생길 때마다 갱신하는 문서다. 한 행 = 기능 하나. 바뀐 파일을 이 표의 「코드」 칸에서 찾아 그 기능의 테스트만 먼저 돌린다(선별 실행). 규칙은 CLAUDE.md 「공통 규칙」의 선별 규칙 · 매핑 유지 규칙을 따른다.

- 기능 ID · 테스트 ID의 형식은 CLAUDE.md 「이름 규칙」의 고유 ID를 따른다. ID 검사 테스트(`catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`)가 이 표와 테스트 주석이 맞는지 본다.
- 「코드」 칸에 **공용**이 있으면 모든 화면이 실행하는 코드다. 그 파일이 바뀌면 선별하지 않고 전체 테스트를 먼저 돌린다.
- 「테스트」 칸의 쓰는 법: `테스트 ID → 테스트 이름` (이름이 여럿이면 쉼표, 테스트 ID가 여럿이면 `;`). 테스트가 아직 없는 기능은 비워 둔다(ID 검사가 건너뛴다).
- 문제 1의 테스트는 `baseline-1`에 커밋되어 있어 위 주석에 ID를 붙일 수 없다. 그래서 문제 1(CATALOG · COMMON)은 이 표에만 ID가 있고, 주석 ID는 문제 2 · 3(PRICING · PICKUP)부터 필수다.
- 이 표는 담당 서브에이전트가 직접 쓰지 않는다. 담당의 보고를 받아 메인 대화가 한 번에 적는다.

## 공용 코드

모든 화면이 실행하는 파일이다. 이 중 하나가 바뀌면 전체 테스트를 먼저 돌린다.

- `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html`
- `catalog/context_processors.py` · `bakery/settings.py` · `bakery/urls.py` · `bakery/diagnostics.py`
- `catalog/templatetags/member.py` — 컨텍스트 프로세서가 `discount_rate`를 불러 쓰므로 모든 화면 요청에서 실행된다(헤더 배너의 할인율)

## 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed, test_r1_empty_list_message_when_no_active_product | 문제 1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_ordered_by_category_then_name, test_r2_category_filter_shows_only_that_category_in_name_order | 문제 1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html:23 | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_and_limited_to_three | 문제 1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · templates/catalog/product_list.html:24-26 | T-CATALOG-004-FUNC-001 → test_r4_stock_counts_only_open_stores_and_zero_is_soldout | 문제 1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · templates/catalog/product_list.html:27 | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_rounds_half_up | 문제 1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html:19 · catalog/urls.py | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail_page | 문제 1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_changes_show_on_next_request | 문제 1 R7 |
| F-CATALOG-008 | 각 상품 줄의 종류 칸에 그 상품의 종류 이름이 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html:20 | T-CATALOG-008-FUNC-001 → test_r8_category_column_shows_category_name | 문제 1 R8 |
| F-CATALOG-009 | 목록 제목 옆 개수는 지금 보이는 상품 줄 수와 같다 | templates/catalog/product_list.html:5 | T-CATALOG-009-FUNC-001 → test_r9_row_count_matches_visible_rows | 문제 1 R9 |
| F-CATALOG-010 | 종류 필터 옆 숫자는 그 종류의 판매 중인 상품 수다 | catalog/views.py:category_nav | T-CATALOG-010-FUNC-001 → test_r10_filter_count_is_active_products_of_category | 문제 1 R10 |
| F-CATALOG-011 | 상품 상세에서 리뷰 제목 옆에 별점이 보인다 (목록과 같은 값) | catalog/models.py:Product.rating_summary · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html:21 | T-CATALOG-011-FUNC-001 → test_r11_detail_page_shows_same_rating_as_list | 문제 1 R11 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:Product | T-CATALOG-012-REG-001 → test_g1_query_count_does_not_grow_with_product_count | 문제 1 G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류 필터 · 상품 상세가 열린다 | 공용: templates/base.html · catalog/context_processors.py · catalog/urls.py · bakery/urls.py | T-COMMON-001-FUNC-001 → test_pages_open | 기본 제공(test_smoke) |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · 공용: catalog/templatetags/member.py:member_price | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_on_every_screen; T-PRICING-001-FUNC-002 → test_p1_basic_three_items_at_2995; T-PRICING-001-FUNC-003 → test_p1_same_product_gold_shows_member_price_not_list_price | 문제 2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 공용: catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/product_list.html:22 | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won; T-PRICING-002-FUNC-002 → test_p2_gold_cart_unit_for_prices_the_cart_already_gets_right | 문제 2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_gold_order_line_is_unit_times_quantity; T-PRICING-003-FUNC-002 → test_p3_gold_cart_line_and_total_for_price_the_cart_gets_right; T-PRICING-003-FUNC-003 → test_p3_gold_order_total_is_sum_of_lines | 문제 2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 공용: catalog/context_processors.py:member · 공용: catalog/templatetags/member.py:discount_rate · 공용: templates/partials/header_extra.html:11 | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate_on_every_screen | 문제 2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price_and_cart_total_equals_order_total | 문제 2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 공용: catalog/templatetags/member.py:member_price · 공용: catalog/templatetags/member.py:discount_rate · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · 공용: catalog/context_processors.py:member · 공용: templates/partials/header_extra.html:11 | T-PRICING-006-REG-001 → test_g1_all_five_screens_follow_the_discount_setting | 문제 2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/shop_views.py · 공용: catalog/templatetags/member.py · 공용: catalog/context_processors.py · 공용: templates/partials/header_extra.html (스캔 대상 catalog/*.py · templates/*.html) | T-PRICING-007-REG-001 → test_g2_discount_rate_read_from_one_setting_and_not_hardcoded | 문제 2 G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new(저장 · 알림) · templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_one_notification | 문제 3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new(영업시간 판단) | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_closing | 문제 3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new(2시간 판단) | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now | 문제 3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new(날짜 범위 판단) | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 문제 3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new(수량 판단) | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten_only | 문제 3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new(한도 판단) · reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_is_rejected_with_remaining | 문제 3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어겨도 안내는 우선순위가 가장 높은 하나만 보인다 | reservations/views.py:reservation_new(if/elif 사슬) | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_is_shown | 문제 3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new(휴무 판단) · reservations/models.py:PickupSetting.closed_weekday | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_and_other_weekday_accepted | 문제 3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new(한도 합계) | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | 문제 3 C2 |
| F-PRICING-008 | 일반 등급에는 헤더 배너가 보이지 않는다 | 공용: templates/partials/header_extra.html:11 | T-PRICING-008-FUNC-001 → test_p5_banner_hidden_for_basic_shown_for_gold | 문제 2 새 기능(keep-2) |
| F-PRICING-009 | 머리글에서 회원 등급을 적용하면 보던 화면으로 돌아온다 | 공용: templates/partials/header_extra.html:3 · catalog/shop_views.py:set_tier | T-PRICING-009-FUNC-001 → test_p6_applying_tier_returns_to_same_page | 문제 2 새 기능(keep-2) |
| F-PICKUP-010 | 다른 날 · 다른 상품의 예약은 세지 않고, 한도가 없는 상품은 기본 한도 20개로 본다 | reservations/views.py:reservation_new(한도 합계 · 기본 한도) · reservations/models.py:DailyCapacity | T-PICKUP-010-FUNC-001 → test_lim_other_day_and_other_product_not_counted_and_default_limit_20 | 문제 3 새 기능(keep-3) |
| F-PICKUP-011 | 거절된 예약은 아무것도 저장하지 않는다 | reservations/views.py:reservation_new(거절 분기 · 저장) | T-PICKUP-011-FUNC-001 → test_rej_rejected_reservation_saves_nothing | 문제 3 새 기능(keep-3) |
