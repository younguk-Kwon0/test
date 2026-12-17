# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않고 읽기만 했다. 요청 주소에서 뷰 → 템플릿 → 모델 순서로 따라갔다. 근거는 `notes/problems.md` · `harness/CONTRACT-1.md` 「재현」(내가 잰 숫자)과 아래 파일:줄이다.

## 1. 왜 느린가

### 1-1. 코드를 따라간 길

| 순서 | 어디 | 무슨 일 |
|---|---|---|
| 요청 주소 | `/products/` · `/products/?category=<slug>` | `bakery/urls.py:4` → `catalog/urls.py:9` → `catalog.views.product_list` |
| 뷰 | `catalog/views.py:29-34` | 판매 중 상품을 `order_by`로 가져온다. 미리 가져오기(`select_related` · `prefetch_related`)가 없다. 종류를 고르면 종류 조회가 1번 더 나간다(`views.py:33`) |
| 템플릿 | `templates/catalog/product_list.html:17-28` | 상품 한 줄마다 아래 속성을 읽는다 |
| 모델 | `catalog/models.py:51-72` | 속성마다 새 쿼리를 만든다 |

세션은 `signed_cookies`라(`bakery/settings.py:31`) 세션 쿼리가 없고, 컨텍스트 프로세서(`catalog/context_processors.py`)와 회원가 필터(`catalog/templatetags/member.py`)는 DB를 부르지 않는다.

### 1-2. 쿼리를 읽은 대로 계산하기

| 줄마다 나가는 쿼리 | 어디서 | 왜 새 쿼리인가 |
|---|---|---|
| 종류 이름 1번 | `product_list.html:20` `product.category.name` | 뷰에 `select_related("category")`가 없어 줄마다 종류를 조회한다 |
| 재료 1번 | `models.py:54` `ingredients.order_by("name")` ← `product_list.html:23` | `order_by`는 새 쿼리를 만든다 |
| 재고 1번 | `models.py:62` `stocks.filter(...).aggregate(...)` ← `product_list.html:24` | `filter` · `aggregate`는 새 쿼리를 만든다 |
| 별점 2번 | `models.py:68` `reviews.filter(...).aggregate(...)` ← `product_list.html:27` | 같은 줄에서 `rating_summary`를 비교(`==`)와 출력으로 두 번 읽고, 읽을 때마다 새 쿼리다 |

줄마다 1 + 1 + 1 + 2 = **5개**. 화면 전체에서 줄과 무관하게 나가는 것은 상품 조회 1번(`product_list.html:5`의 `products|length`가 여기서 한 번에 읽고, 아래 줄 반복은 그 결과를 쓴다)과 종류 필터 목록 `category_nav()` 1번(`views.py:9-13`)이다.

| 화면 | 상품 수 | 계산 | 읽은 대로의 쿼리 수 | 내가 잰 쿼리 수 |
|---|---|---|---|---|
| 케이크 | 20 | 1 + 1 + 1(종류 조회) + 20×5 | 103 | 103 |
| 식빵·하드빵 | 120 | 1 + 1 + 1 + 120×5 | 603 | 603 |
| 전체 | 600 | 1 + 1 + 600×5 | 3,002 | 3,002 |

세 화면 모두 읽은 대로 계산한 값이 잰 값과 같다. 그래서 위 네 곳이 원인이다. 쿼리 하나가 약 0.3ms라, 쿼리가 상품 수에 비례해 늘면 시간도 같이 는다(31.2 → 170.0 → 847.5ms).

## 2. 어떻게 고치나 — 두 방법

둘 다 제약 1(한 화면에 모두 보인다)과 제약 2(결과를 저장해 두었다가 다시 보여 주지 않는다)를 지킨다. 요청마다 새로 가져오므로 R7(바로 보인다)도 지킨다. 캐시와 페이지 나누기는 이 둘을 어기므로 처음부터 뺐다.

| | 방법 A — 한 번에 가져와 파이썬으로 계산 | 방법 B — DB에서 합계를 계산해 붙이기 |
|---|---|---|
| 하는 일 | 뷰에서 `select_related("category")` + `prefetch_related`(재료, 재고+매장, 리뷰)로 한 번에 읽고, 모델 속성 세 개는 `.all()`을 돌려 파이썬으로 같은 값을 계산한다 | 뷰에서 `annotate` + 서브쿼리로 재고 합 · 리뷰 합 · 리뷰 수를 상품마다 붙이고, 재료는 `prefetch_related` |
| 바꾸는 파일 | **2개**: `catalog/views.py` · `catalog/models.py` | 3개 이상: `catalog/views.py` · `templates/catalog/product_list.html`(붙인 값의 새 이름을 읽음) · 「리뷰 없음」 · 반올림 모양을 새로 만들 `catalog/models.py` 또는 템플릿 필터 파일 |
| 쿼리 수(읽은 대로 계산) | 상품 1 + 미리 가져오기 3 + 종류 목록 1 = 5개(종류를 고르면 6개) | 상품 1 + 재료 1 + 종류 목록 1 = 3개(종류를 고르면 4개) |
| 상세 화면 | 속성이 `.all()`을 쓰므로 미리 가져오지 않아도 그대로 동작한다(별점 쿼리 1개, 지금과 같다) | 상세는 기존 속성을 그대로 써서, 별점 계산이 목록(새 코드)과 상세(기존 코드) 두 군데가 된다 → 값이 어긋날 위험 |
| 깨지기 쉬운 곳 | 휴업 매장 제외(R4) · 숨김 리뷰 제외(R5)를 파이썬 조건으로 옮기다 빠뜨림 | 재고와 리뷰를 한 쿼리에 JOIN하면 재고 합이 리뷰 수만큼 부풀려진다(R4). 서브쿼리를 써야 한다 |
| 화면 값 | 그대로 | 그대로(새 코드가 맞다면) |

**추천: 방법 A.** 바꾸는 파일이 2개로 적고, 별점 · 재고 계산이 한 곳(`models.py`)에만 남아 목록과 상세가 같은 코드를 쓴다. 쿼리 5~6개는 G1의 기준(8개 이하, 상품 수와 무관)을 만족한다(읽은 대로 계산한 값이고 아직 돌려 보지 않았다 — 추측).

방법 A에서 템플릿은 바꾸지 않는다. `product_list.html:27`이 별점을 두 번 읽지만, 미리 가져온 값으로 계산하면 두 번 읽어도 쿼리가 나가지 않는다.

방법 A에서 정할 것(고칠 때 지킨다):
- 재료는 가져온 뒤 파이썬에서 이름순으로 정렬한다(`order_by`를 쓰면 미리 가져온 것을 버리고 새 쿼리가 난다).
- 재고는 `store.is_open`이 참인 것만, 리뷰는 `is_hidden`이 거짓인 것만 더한다. 이 조건을 빠뜨리면 R4 · R5가 깨진다.
- 별점 반올림은 `ROUND_HALF_UP` 그대로 둔다(4.25 → 4.3).

## 3. 영향 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/context_processors.py` · `catalog/templatetags/` · `reservations/` · `templates/reservations/` · `catalog/seeding.py` · `bakery/diagnostics.py` · `harness/` · `docs/` · 제공 테스트 도구
- 함께 영향받는 화면: 상품 상세(`/products/<slug>/`)의 리뷰 옆 별점 — `product_detail.html:21`이 같은 `Product.rating_summary`를 쓴다. 이 세 속성을 쓰는 곳을 검색한 결과: `ingredient_names` · `stock_total`은 `product_list.html`에서만, `rating_summary`는 목록과 상세에서만 쓴다. 홈 화면은 `category_nav()`만 쓰고 이번에 바꾸지 않는다.
- 영향 요약: 파일 2개를 바꾸면 상품 목록의 재료 · 재고 · 별점 · 종류 칸 · 정렬과 상품 상세의 별점이 영향을 받는다.

## 4. 테스트로 지킬 기능

체크리스트 `notes/keep-1.md`와 검증 기준 「영향 범위」 표에 이미 있다(R1~R5 · R7 · R8 · R11 이 ★).
- ★ 판매 중인 상품만, 종류 순 → 가나다순(R1 · R2): 뷰의 조회를 고친다.
- ★ 주요 재료 가나다순 3개 + 「외 N개」(R3), ★ 재고(영업 매장만 · 품절)(R4), ★ 별점(숨김 제외 · 반올림 · 리뷰 없음)(R5): 속성의 계산을 고친다.
- ★ 종류 칸(R8): `select_related`로 바뀐다.
- ★ 재고 · 리뷰를 바꾸면 다음 요청에 바로 보임(R7): 미리 가져온 값이 요청 안에서만 쓰이므로 지켜진다.
- ★ 상품 상세의 별점(R11): 같은 속성을 쓴다.
- 체크리스트에 없는 영향받는 기능: 없다.
