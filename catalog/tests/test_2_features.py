"""문제 2 회귀 테스트 — 회원가가 지켜야 할 기능(harness/CONTRACT-2.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)과 notes/keep-2.md의 정답 데이터셋으로 계산했다.
화면에 보이는 글자와 저장된 데이터만 확인한다. 고치기 전 · 후 모두 통과해야 한다.
장바구니의 골드 단가는 4,350원처럼 끝자리가 걸리는 정가에서 지금 틀리게 나온다(알려진 버그 → 재현 테스트 C1).
그래서 골드 장바구니 값은 규칙과 지금 화면이 같은 정가(5,000원 · 2,990원)로만 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier

BANNER = re.compile(r'id="member-banner"[^>]*>([^<]*)<')
MEMBER_PRICE = re.compile(r'id="member-price"[^>]*>([^<]*)<')


def banner_text(response):
    found = BANNER.search(response.content.decode("utf-8"))
    return found.group(1).strip() if found else None


class PricingFeatures(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_on_every_screen(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 정가 4,350원, 일반 등급, 2개
        seen = screen_prices(self.client, product.slug, quantity=2, tier="basic")  # When: 목록 → 상세 → 장바구니 → 주문
        for screen in ["list", "detail", "cart_unit", "order_unit"]:  # Then: 정가 그대로 · 배너 없음
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "4,350원", f"일반 등급 {screen} 화면: 정가 4,350원이어야 하는데 {seen[screen]}")
        self.assertEqual(seen["cart_line"], "8,700원", f"장바구니 줄 금액: 4,350원 × 2개 = 8,700원인데 {seen['cart_line']}")
        self.assertEqual(seen["order_total"], "8,700원", f"주문 금액: 8,700원인데 {seen['order_total']}")
        self.assertEqual(seen["banner"], "", f"일반 등급에 배너가 보인다: {seen['banner']}")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_basic_three_items_at_2995(self):
        product = make_product("소금빵", self.cake, price=2995)  # Given: 정가 2,995원, 일반 등급, 3개
        seen = screen_prices(self.client, product.slug, quantity=3, tier="basic")  # When
        expected = {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                    "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}
        for screen, want in expected.items():  # Then: 단가 2,995원 · 줄 금액 8,985원(2,995 × 3) · 배너 없음
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], want, f"일반 등급 3개 {screen} 화면: {want}이어야 하는데 {seen[screen]}")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-003
    def test_p1_same_product_gold_shows_member_price_not_list_price(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 같은 상품을 골드 등급으로
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When
        for screen in ["list", "detail", "order_unit"]:  # Then: 정가가 아니라 회원가 3,910원(장바구니 단가는 C1이 맡는다)
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "3,910원", f"골드 {screen} 화면: 회원가 3,910원이어야 하는데 {seen[screen]}")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (정가, 규칙으로 계산한 회원가)
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                product = make_product(f"상품{price}", self.cake, price=price)
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When
                for screen in ["list", "detail", "order_unit"]:  # Then: 목록 · 상세 · 주문 완료
                    self.assertEqual(seen[screen], expected,
                                     f"정가 {price:,}원 골드 {screen} 화면: {expected}이어야 하는데 {seen[screen]}")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_gold_cart_unit_for_prices_the_cart_already_gets_right(self):
        # Given: 지금 장바구니도 규칙대로 나오는 정가만(4,350원은 알려진 버그라 재현 테스트 C1이 맡는다)
        for price, expected in [(5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                product = make_product(f"상품{price}", self.cake, price=price)
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When
                self.assertEqual(seen["cart_unit"], expected,  # Then: 장바구니 단가
                                 f"정가 {price:,}원 골드 장바구니 단가: {expected}이어야 하는데 {seen['cart_unit']}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_gold_order_line_is_unit_times_quantity(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 골드, 회원가 3,910원 상품 2개
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When
        self.assertEqual(seen["order_total"], "7,820원",  # Then: 3,910원 × 2 = 7,820원
                         f"골드 3,910원 × 2개 주문 금액: 7,820원이어야 하는데 {seen['order_total']}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_gold_cart_line_and_total_for_price_the_cart_gets_right(self):
        product = make_product("우유 식빵", self.cake, price=5000)  # Given: 골드, 회원가 4,500원 상품 2개(장바구니 단가가 맞는 정가)
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When
        for screen in ["cart_line", "cart_total", "order_total"]:  # Then: 4,500원 × 2 = 9,000원
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "9,000원", f"골드 4,500원 × 2개 {screen}: 9,000원이어야 하는데 {seen[screen]}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-003
    def test_p3_gold_order_total_is_sum_of_lines(self):
        a = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 골드 주문, 3,910원 2개 + 4,500원 1개
        b = make_product("우유 식빵", self.cake, price=5000)
        set_tier(self.client, "gold")
        self.client.post(f"/cart/add/{a.slug}/", {"quantity": 2})
        self.client.post(f"/cart/add/{b.slug}/", {"quantity": 1})
        response = self.client.post("/order/", follow=True)  # When: 주문한다
        self.assertContains(response, 'id="order-total">12,320원<',  # Then: 화면의 주문 금액
                            msg_prefix="골드 3,910원 × 2개 + 4,500원 × 1개 주문 금액: 12,320원이어야 한다")
        order = Order.objects.get()  # Then: 저장된 주문 합계와 줄 금액
        self.assertEqual(order.total, 12320, f"저장된 주문 합계: 12,320원이어야 하는데 {order.total:,}원")
        lines = sorted(OrderLine.objects.filter(order=order).values_list("line_total", flat=True))
        self.assertEqual(lines, [4500, 7820], f"저장된 줄 금액: [4,500원, 7,820원]이어야 하는데 {lines}")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate_on_every_screen(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 할인율 10%인 골드 등급
        set_tier(self.client, "gold")
        pages = ["/", "/products/", f"/products/{product.slug}/", "/cart/", "/reservations/new/"]
        for url in pages:  # When: 화면마다 연다
            with self.subTest(url=url):
                text = banner_text(self.client.get(url))
                self.assertEqual(text, "골드 회원 10% 할인", f"{url} 배너: 「골드 회원 10% 할인」이어야 하는데 「{text}」")  # Then
        self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
        order_page = self.client.post("/order/", follow=True)
        text = banner_text(order_page)
        self.assertEqual(text, "골드 회원 10% 할인", f"주문 완료 배너: 「골드 회원 10% 할인」이어야 하는데 「{text}」")

    # 기능: 일반 등급에는 헤더 배너가 보이지 않는다 (P5) · F-PRICING-008 · T-PRICING-008-FUNC-001
    def test_p5_banner_hidden_for_basic_shown_for_gold(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 같은 상품 상세
        url = f"/products/{product.slug}/"
        set_tier(self.client, "basic")
        text = banner_text(self.client.get(url))  # When: 일반 등급으로 연다
        self.assertIsNone(text, f"일반 등급 상세에 배너가 보인다: 「{text}」")  # Then: 배너가 없다
        set_tier(self.client, "gold")
        self.assertIsNotNone(banner_text(self.client.get(url)), "골드 등급 상세에 배너가 없다")  # 골드는 있다

    # 기능: 머리글에서 회원 등급을 적용하면 보던 화면으로 돌아온다 (P6) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_p6_applying_tier_returns_to_same_page(self):
        product = make_product("호두 깜빠뉴", self.cake, price=4350)  # Given: 일반 등급으로 상품 상세를 보는 중
        url = f"/products/{product.slug}/"
        # When: 머리글에서 골드를 적용한다(폼이 보내는 next = 보던 주소)
        response = self.client.post("/member/tier/", {"tier": "gold", "next": url}, follow=True)
        self.assertEqual(response.redirect_chain[-1][0], url,  # Then: 같은 상품 상세로 돌아온다
                         f"등급 적용 뒤 이동한 곳: {url}이어야 하는데 {response.redirect_chain}")
        found = MEMBER_PRICE.search(response.content.decode("utf-8"))
        self.assertIsNotNone(found, "골드 적용 뒤 상세에 회원가가 안 보인다")
        self.assertEqual(found.group(1).strip(), "3,910원", f"골드 회원가: 3,910원이어야 하는데 {found.group(1).strip()}")
