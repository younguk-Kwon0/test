"""회원 할인율과 회원가 계산. 할인율은 이 파일에서만 설정에서 읽는다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}

뷰(상세 · 장바구니 · 주문)와 컨텍스트 프로세서(헤더 배너)도 같은 함수를 불러 쓴다.
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%). 운영 설정 MEMBER_DISCOUNT_RATES에서만 읽는다(없는 등급은 할인 없음)."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 회원가(원)를 계산한다."""
    rate = discount_rate(tier)
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
