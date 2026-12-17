"""문제 3 회귀 테스트 — 픽업 예약이 지켜야 할 기능(harness/CONTRACT-3.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-3.md의 RP1~RP6 · 제약 · 결정 테이블)과 notes/keep-3.md의 정답 데이터셋으로 계산했다.
화면에 보이는 문구와 저장된 수만 확인한다. 고치기 전 · 후 모두 통과해야 한다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다(월요일 · 일요일은 재현 테스트 C1이 맡는다). 한도 테스트는 같은 시각 데이터만 쓴다(다른 시각 합계는 C2가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DATE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatures(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_one_notification(self):
        # Given: E1 — 12-02(수) 11:00, 2개, 그날 이미 예약 0
        with frozen_now(NOW):
            # When
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then
        self.assertTrue(result["ok"], f"규칙을 지킨 예약이 거절됨: {result['message']}")
        self.assertRegex(result["message"], DONE, "예약 완료 문구가 다름")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "저장된 예약 · 알림 수(건)가 1건씩이 아님")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_closing(self):
        # Given: 12-02(수) 2개. 받는 값 08:00 · 19:30, 한 칸 넘은 값 07:59 · 19:31
        rows = [("19:30", None), ("19:31", MSG_HOURS), ("08:00", None), ("07:59", MSG_HOURS)]
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                # Then
                if expected is None:
                    self.assertRegex(result["message"], DONE, f"{pickup_time} 픽업이 거절됨: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected, f"{pickup_time} 픽업의 안내가 다름")

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        # Given: 지금 14:00(12-01 화). 받는 값 오늘 16:00, 한 칸 넘은 값 오늘 15:59
        rows = [("16:00", None), ("15:59", MSG_LEAD)]
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                # Then
                if expected is None:
                    self.assertRegex(result["message"], DONE, f"오늘 {pickup_time} 픽업이 거절됨: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected, f"오늘 {pickup_time} 픽업의 안내가 다름")

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 7일째 12-08(화)은 받고, 8일째 12-09(수)는 안내
        rows = [("2026-12-08", None), ("2026-12-09", MSG_DATE)]
        for pickup_date, expected in rows:
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                # Then
                if expected is None:
                    self.assertRegex(result["message"], DONE, f"{pickup_date} 픽업이 거절됨: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected, f"{pickup_date} 픽업의 안내가 다름")

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten_only(self):
        # Given: 받는 값 1개 · 10개(날짜를 달리해 하루 합계가 한도 12개를 넘지 않게), 한 칸 넘은 값 0개 · 11개
        rows = [(1, "2026-12-02", None), (10, "2026-12-03", None), (0, "2026-12-04", MSG_QUANTITY), (11, "2026-12-04", MSG_QUANTITY)]
        for quantity, pickup_date, expected in rows:
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "11:00")
                # Then
                if expected is None:
                    self.assertRegex(result["message"], DONE, f"{quantity}개 예약이 거절됨: {result['message']}")
                else:
                    self.assertEqual(result["message"], expected, f"{quantity}개 예약의 안내가 다름")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_is_rejected_with_remaining(self):
        # Given: 한도 12개, 12-02 11:00에 10개가 이미 있다(E8 · E9의 같은 시각 판)
        with frozen_now(NOW):
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            self.assertTrue(first["ok"], f"먼저 둘 10개 예약이 거절됨: {first['message']}")
            # When · Then: 한 칸 넘은 값 3개 → 남은 수량 2개 안내, 저장 늘지 않음
            over = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "11:00")
            self.assertEqual(over["message"], MSG_LIMIT_2, "같은 시각 10개 + 3개(한도 12개 초과)의 안내가 다름")
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "거절했는데 저장된 수(건)가 늘었음")
            # 받는 값 2개 → 10 + 2 = 12개로 한도를 딱 채워 예약 완료
            exact = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
            self.assertRegex(exact["message"], DONE, f"10 + 2 = 12개(한도 딱 채움)가 거절됨: {exact['message']}")
            self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 2}, "저장된 예약 · 알림 수(건)가 2건씩이 아님")

    # 기능: 여러 규칙을 함께 어겨도 안내는 우선순위가 가장 높은 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        # Given: 제약 1 순서 수량(RP5) → 날짜 범위(RP4) → 휴무(RP1) → 영업시간(RP2) → 2시간(RP3) → 한도(RP6)
        # 휴무(RP1)가 낀 조합은 C1이 걸려 있어 쓰지 않는다.
        rows = [
            ("수량 11개 + 8일째 + 07:59", 11, "2026-12-09", "07:59", MSG_QUANTITY),
            ("8일째 + 07:59(수량 정상)", 2, "2026-12-09", "07:59", MSG_DATE),
            ("영업시간 밖 + 2시간 안(오늘 07:59)", 2, "2026-12-01", "07:59", MSG_HOURS),
        ]
        for label, quantity, pickup_date, pickup_time, expected in rows:
            with self.subTest(case=label):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                # Then
                self.assertEqual(result["message"], expected, f"{label}: 가장 높은 우선순위 안내 하나가 아님")

    # 기능: 다른 날 · 다른 상품의 예약은 세지 않고, 한도가 없는 상품은 기본 한도 20개로 본다 (LIM) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_lim_other_day_and_other_product_not_counted_and_default_limit_20(self):
        # Given: 한도 행이 없는 상품(기본 20개), 같은 시각 데이터만 쓴다
        plain = make_product("우유 식빵", make_category("식빵", "loaf"), slug="milk-loaf")
        with frozen_now(NOW):
            # 다른 날: 12-03 11:00에 10개 → 12-02 12:00에 10개는 예약 완료
            self.assertTrue(reserve(self.client, self.store, SLUG, 10, "2026-12-03", "11:00")["ok"])
            other_day = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "12:00")
            self.assertRegex(other_day["message"], DONE, f"다른 날 10개가 세어져 거절됨: {other_day['message']}")
            # 다른 상품: 12-04 11:00 우유 식빵 10개 → 12-04 12:00 호두 깜빠뉴 10개는 예약 완료
            self.assertTrue(reserve(self.client, self.store, "milk-loaf", 10, "2026-12-04", "11:00")["ok"])
            other_product = reserve(self.client, self.store, SLUG, 10, "2026-12-04", "12:00")
            self.assertRegex(other_product["message"], DONE, f"다른 상품 10개가 세어져 거절됨: {other_product['message']}")
            # 기본 한도 20개: 12-05 11:00에 18개가 이미 있을 때 같은 시각 2개는 완료, 3개는 안내
            Reservation.objects.create(store=self.store, product=plain, quantity=18, pickup_at=at("2026-12-05 11:00"), created_at=at(NOW))
            over = reserve(self.client, self.store, "milk-loaf", 3, "2026-12-05", "11:00")
            self.assertEqual(over["message"], MSG_LIMIT_2, "기본 한도 20개: 18 + 3개 초과의 안내가 다름")
            exact = reserve(self.client, self.store, "milk-loaf", 2, "2026-12-05", "11:00")
            self.assertRegex(exact["message"], DONE, f"기본 한도 20개: 18 + 2 = 20개가 거절됨: {exact['message']}")

    # 기능: 거절된 예약은 아무것도 저장하지 않는다 (REJ) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_rej_rejected_reservation_saves_nothing(self):
        # Given: 같은 시각 10개가 이미 있다(저장 1건 · 알림 1건) + 거절될 입력들
        with frozen_now(NOW):
            self.assertTrue(reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")["ok"])
        before = saved_counts()
        rows = [
            ("수량 11개", 11, "2026-12-02", "11:00"),
            ("수량 0개", 0, "2026-12-02", "11:00"),
            ("8일째", 2, "2026-12-09", "11:00"),
            ("19:31", 2, "2026-12-02", "19:31"),
            ("오늘 15:59", 2, "2026-12-01", "15:59"),
            ("한도 초과(10 + 3 > 12)", 3, "2026-12-02", "11:00"),
        ]
        for label, quantity, pickup_date, pickup_time in rows:
            with self.subTest(case=label):
                with frozen_now(NOW):
                    # When
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                # Then
                self.assertFalse(result["ok"], f"{label}: 거절돼야 하는데 예약 완료: {result['message']}")
                self.assertEqual(saved_counts(), before, f"{label}: 거절했는데 저장된 수(건)가 달라짐")
