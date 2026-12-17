"""문제 1 회귀 테스트 — 상품 목록이 지켜야 할 기능(harness/CONTRACT-1.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)과 notes/keep-1.md의 정답 데이터셋으로 계산했다.
화면에 보이는 글자와 저장된 데이터만 확인한다. 고치기 전 · 후 모두 통과해야 한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST = "/products/"
ROW_COUNT = re.compile(r'id="row-count"[^>]*>\s*([^<]*?)\s*<')
FILTER_LINK = re.compile(r'<a href="[^"]*\?category=([^"]+)"[^>]*>\s*([^<]*?)\s*</a>')
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url=LIST):
    return read_rows(client.get(url).content)


def row_count_text(client, url=LIST):
    return ROW_COUNT.search(client.get(url).content.decode("utf-8")).group(1)


def filter_texts(client, url=LIST):
    """종류 필터 링크 {종류 slug: 화면 글자}."""
    return dict(FILTER_LINK.findall(client.get(url).content.decode("utf-8")))


def detail_rating(client, product):
    html = client.get(f"/products/{product.slug}/").content.decode("utf-8")
    return " ".join(DETAIL_RATING.search(html).group(1).split())


class ProductListFeatures(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for name in ["가 케이크", "나 케이크", "다 케이크"]:
            make_product(name, cake)
        make_product("라 케이크(판매 중지)", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 3, f"판매 중 3개 + 판매 중지 1개 → 화면 {len(rows)}줄(3줄이어야 함): {names(rows)}")
        self.assertNotIn("라 케이크(판매 중지)", names(rows), "판매 중지 상품이 목록에 보인다")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_empty_list_message_when_no_active_product(self):
        make_product("중지 상품", make_category("케이크", "cake", 1), is_active=False)
        response = self.client.get(LIST)
        self.assertEqual(len(read_rows(response.content)), 0, "판매 중 0개인데 줄이 보인다")
        self.assertContains(response, "판매 중인 상품이 없습니다.")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_ordered_by_category_then_name(self):
        bread = make_category("식빵", "bread", 2)  # 순서가 뒤인 종류를 먼저 만든다
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        got = names(list_rows(self.client))
        self.assertEqual(got, ["녹차 롤", "호두 롤", "우유 식빵"], f"나열 순서 {got}")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_filter_shows_only_that_category_in_name_order(self):
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        got = names(list_rows(self.client, f"{LIST}?category=cake"))
        self.assertEqual(got, ["녹차 롤", "호두 롤"], f"케이크만 고른 화면 {got}")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_and_limited_to_three(self):
        cake = make_category("케이크", "cake", 1)
        # 넣는 순서를 가나다순이 아니게 한다(재료 이름은 같은 순서로 처음 만들어진다)
        make_product("재료 0개", cake, ingredients=[])
        make_product("재료 3개", cake, ingredients=["호두", "버터", "밀가루"])
        make_product("재료 4개", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 5개", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(list_rows(self.client))
        expected = {
            "재료 0개": "",
            "재료 3개": "밀가루, 버터, 호두",
            "재료 4개": "밀가루, 버터, 설탕 외 1개",
            "재료 5개": "달걀, 밀가루, 버터 외 2개",
        }
        for name, want in expected.items():
            with self.subTest(product=name):
                self.assertEqual(rows[name]["ingredients"], want, f"{name}의 재료 칸: 「{rows[name]['ingredients']}」(정답 「{want}」)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_counts_only_open_stores_and_zero_is_soldout(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        cake = make_category("케이크", "cake", 1)
        # 리뷰를 여럿 둔다: 재고와 리뷰를 함께 읽다가 재고 합이 리뷰 수만큼 부풀려지는 실수를 잡는다
        make_product("재고 혼합", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[5, 4, 3])
        make_product("영업 0 휴업 5", cake, stocks=[(main, 0), (suwon, 5)], reviews=[5, 4])
        make_product("영업 1", cake, stocks=[(main, 1)], reviews=[5, 4, 3])
        make_product("재고 기록 없음", cake)
        rows = by_name(list_rows(self.client))
        expected = {"재고 혼합": "7개", "영업 0 휴업 5": "품절", "영업 1": "1개", "재고 기록 없음": "품절"}
        for name, want in expected.items():
            with self.subTest(product=name):
                self.assertEqual(rows[name]["stock"], want, f"{name}의 재고 칸: 「{rows[name]['stock']}」(정답 「{want}」)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("평균 4.25", cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("평균 4.0", cake, reviews=[4, 4, 4, 4])
        make_product("평균 4.33", cake, reviews=[4, 4, 5])
        make_product("숨김만", cake, reviews=[(5, True), (5, True)])
        make_product("리뷰 없음", cake)
        rows = by_name(list_rows(self.client))
        expected = {"평균 4.25": "4.3 (4)", "평균 4.0": "4.0 (4)", "평균 4.33": "4.3 (3)", "숨김만": "리뷰 없음", "리뷰 없음": "리뷰 없음"}
        for name, want in expected.items():
            with self.subTest(product=name):
                self.assertEqual(rows[name]["rating"], want, f"{name}의 별점 칸: 「{rows[name]['rating']}」(정답 「{want}」)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail_page(self):
        make_product("링크 상품", make_category("케이크", "cake", 1), slug="cake-001")
        row = list_rows(self.client)[0]
        self.assertEqual(row["href"], "/products/cake-001/", f"상품명 링크 {row['href']}")
        self.assertEqual(self.client.get(row["href"]).status_code, 200, "링크로 간 상세 화면이 열리지 않는다")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_changes_show_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("변경 상품", make_category("케이크", "cake", 1), stocks=[(main, 3), (gangnam, 4)])
        before = list_rows(self.client)[0]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "리뷰 없음"), f"바꾸기 전 화면 {before['stock']} · {before['rating']}")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = list_rows(self.client)[0]
        self.assertEqual(after["stock"], "12개", f"재고를 8로 바꾼 뒤 재고 칸: 「{after['stock']}」(정답 「12개」)")
        self.assertEqual(after["rating"], "5.0 (1)", f"리뷰를 더한 뒤 별점 칸: 「{after['rating']}」(정답 「5.0 (1)」)")

    # 각 상품 줄의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_r8_category_column_shows_category_name(self):
        make_product("녹차 롤", make_category("케이크", "cake", 1))
        make_product("우유 식빵", make_category("식빵", "bread", 2))
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["녹차 롤"]["category"], "케이크", f"녹차 롤의 종류 칸 「{rows['녹차 롤']['category']}」")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵", f"우유 식빵의 종류 칸 「{rows['우유 식빵']['category']}」")

    # 목록 제목 옆 개수는 지금 보이는 상품 줄 수와 같다
    def test_r9_row_count_matches_visible_rows(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        self.assertEqual(row_count_text(self.client), "0개", "상품이 없을 때 제목 옆 개수")
        for name in ["가", "나"]:
            make_product(name, cake)
        make_product("다", bread)
        make_product("중지", cake, is_active=False)
        self.assertEqual(row_count_text(self.client), "3개", "판매 중 3 + 중지 1일 때 제목 옆 개수")
        self.assertEqual(row_count_text(self.client, f"{LIST}?category=cake"), "2개", "케이크만 고른 화면의 제목 옆 개수")

    # 종류 필터 옆 숫자는 그 종류의 판매 중인 상품 수다
    def test_r10_filter_count_is_active_products_of_category(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_category("빵", "plain", 3)  # 판매 중인 상품이 없는 종류
        make_product("가", cake)
        make_product("나", cake)
        make_product("중지", cake, is_active=False)
        make_product("다", bread)
        got = filter_texts(self.client)
        self.assertEqual(got.get("cake"), "케이크 (2)", f"케이크 필터 글자 {got.get('cake')}")
        self.assertEqual(got.get("bread"), "식빵 (1)", f"식빵 필터 글자 {got.get('bread')}")
        self.assertEqual(got.get("plain"), "빵 (0)", f"상품 없는 종류의 필터 글자 {got.get('plain')}")

    # 상품 상세에서 리뷰 제목 옆에 별점이 보인다 (목록과 같은 값)
    def test_r11_detail_page_shows_same_rating_as_list(self):
        cake = make_category("케이크", "cake", 1)
        rated = make_product("평점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])
        plain = make_product("리뷰 없는 상품", cake)
        self.assertEqual(detail_rating(self.client, rated), "4.3 (4)", "상세의 별점(보이는 4 4 5 4 + 숨김 1)")
        self.assertEqual(detail_rating(self.client, plain), "리뷰 없음", "상세의 별점(리뷰 없음)")
        self.assertEqual(by_name(list_rows(self.client))["평점 상품"]["rating"], "4.3 (4)", "목록과 상세의 별점이 다르다")
