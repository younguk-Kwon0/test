"""ID 검사(문제 2 쪽) — 상품 목록 · 회원가 · 공통 영역의 기능 ID와 테스트 ID가 매핑(notes/FEATURE_MAP.md)과 맞는지 본다.

기능을 지키는 회귀 테스트가 아니라 ID 표기를 지키는 검사다. 공통 로직은 catalog/tests/ids.py에 있다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = {"CATALOG", "PRICING", "COMMON"}


def rows():
    return [row for row in ids.read_map() if ids.in_scope(row["id"], DOMAINS)]


class IdsOfCatalogAndPricing(SimpleTestCase):
    def test_ids_format_and_unique(self):
        problems = ids.format_problems(rows()) + ids.duplicate_problems(rows())
        self.assertEqual(problems, [], f"ID 형식 · 중복 어긋남 {len(problems)}건: {problems}")

    def test_mapping_references_resolve(self):
        problems = ids.reference_problems(rows(), ids.read_test_comments())
        self.assertEqual(problems, [], f"매핑 참조 어긋남 {len(problems)}건: {problems}")

    def test_test_comments_match_mapping(self):
        all_rows = ids.read_map()
        problems = ids.comment_problems(rows(), ids.read_test_comments(), all_rows, DOMAINS)
        self.assertEqual(problems, [], f"테스트 주석과 매핑의 어긋남 {len(problems)}건: {problems}")
