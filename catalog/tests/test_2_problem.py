"""문제 2 재현 테스트 — 골드 회원 금액이 화면마다 다르다(harness/CONTRACT-2.md 「재현 테스트」).

고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblem(TestCase):
    def setUp(self):
        self.product = make_product("호두 깜빠뉴", make_category("케이크", "cake", 1), price=4350)

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price_and_cart_total_equals_order_total(self):
        seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")  # Given · When: 골드, 호두 깜빠뉴 2개
        self.assertEqual(seen["cart_unit"], seen["detail"],  # Then: 장바구니 단가 = 상세 회원가
                         f"장바구니 단가 {seen['cart_unit']}, 상세 회원가 {seen['detail']} (같아야 한다)")
        self.assertEqual(seen["cart_total"], seen["order_total"],  # Then: 장바구니 합계 = 주문 금액
                         f"장바구니 합계 {seen['cart_total']}, 주문 금액 {seen['order_total']} (같아야 한다)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_five_screens_follow_the_discount_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 이 테스트 안에서만 15%
            seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")  # When
        report = follow_report(seen)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))  # Then: 5/5

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_discount_rate_read_from_one_setting_and_not_hardcoded(self):
        found = source_report()  # Given · When: 앱 코드를 훑는다
        self.assertEqual(len(found["setting_reads"]), 1,  # Then: 설정 참조 1곳
                         f"설정 참조 {len(found['setting_reads'])}곳(1곳이어야 한다): {found['setting_reads']}")
        self.assertEqual(found["literals"], [],  # Then: 하드코딩 0곳
                         f"하드코딩 {len(found['literals'])}곳(0곳이어야 한다): {found['literals']}")
