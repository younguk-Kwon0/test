"""문제 1 재현 테스트 — 상품 목록이 상품 수에 따라 느려지는 문제(harness/CONTRACT-1.md 「재현 테스트」).

고치기 전에는 실패하는 것이 정상이고, 고친 뒤에는 통과해야 한다.
확인하는 것은 화면을 한 번 여는 데 DB로 나간 쿼리의 수뿐이다(어떻게 줄였는지는 보지 않는다).
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products
from catalog.tests.pages import read_rows

MAX_QUERIES = 8


class ProductListQueryCount(TestCase):
    def open_list(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        return len(captured.captured_queries), len(read_rows(response.content))

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_product_count(self):
        self.client.get("/products/")  # 처음 한 번은 세지 않는다
        make_products(5)
        small_queries, small_rows = self.open_list()
        make_products(20)
        large_queries, large_rows = self.open_list()
        self.assertEqual((small_rows, large_rows), (5, 25), f"화면에 보인 상품 {small_rows}개 · {large_rows}개(5개 · 25개여야 함)")
        growth = large_queries - small_queries
        self.assertEqual(
            growth, 0,
            f"상품 5개 → 쿼리 {small_queries}개, 상품 25개 → 쿼리 {large_queries}개({growth}개 증가)",
        )
        self.assertLessEqual(
            large_queries, MAX_QUERIES,
            f"상품 25개를 여는 쿼리 {large_queries}개(최대 {MAX_QUERIES}개)",
        )
