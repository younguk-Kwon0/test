"""문제 3 재현 테스트 — 알려진 버그(harness/CONTRACT-3.md 「재현 테스트」). 고치기 전에는 실패가 정상, 고친 뒤 통과한다.

맞다고 볼 값은 업무 규칙(RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 정했다. 지금 화면의 결과(월요일 예약 완료 ·
한도를 넘긴 예약 완료)를 정답으로 옮기지 않았다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblems(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_and_other_weekday_accepted(self):
        # Given: 본점 월요일 휴무. E2 12-07(월) 11:00 2개 / E3 12-06(일) 11:00 2개
        with frozen_now(NOW):
            # When
            monday = reserve(self.client, self.store, SLUG, 2, "2026-12-07", "11:00")
            # Then: 월요일은 휴무 안내로 거절하고 저장 0건
            self.assertEqual(monday["message"], MSG_CLOSED, "월요일(휴무) 픽업의 안내가 다름")
            self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0}, "월요일(휴무) 픽업을 거절했는데 저장된 수(건)가 0이 아님")
            # When · Then: 일요일은 휴무가 아니므로 예약 완료
            sunday = reserve(self.client, self.store, SLUG, 2, "2026-12-06", "11:00")
            self.assertRegex(sunday["message"], DONE, f"일요일(휴무 아님) 픽업이 거절됨: {sunday['message']}")
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "일요일 예약 후 저장된 예약 · 알림 수(건)가 1건씩이 아님")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # Given: 한도 12개, 12-02 11:00에 10개가 이미 있다
        with frozen_now(NOW):
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            self.assertTrue(first["ok"], f"먼저 둘 10개 예약이 거절됨: {first['message']}")
            # When · Then: 12:00에 3개(10 + 3 > 12) → 남은 수량 2개 안내로 거절, 저장 늘지 않음
            over = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "12:00")
            self.assertEqual(over["message"], MSG_LIMIT_2, "11:00 10개 + 12:00 3개(한도 12개 초과)의 안내가 다름")
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "한도 초과를 거절했는데 저장된 수(건)가 늘었음")
            # When · Then: 12:00에 2개(10 + 2 = 12, 딱 채움) → 예약 완료
            exact = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "12:00")
            self.assertRegex(exact["message"], DONE, f"11:00 10개 + 12:00 2개(한도 딱 채움)가 거절됨: {exact['message']}")
