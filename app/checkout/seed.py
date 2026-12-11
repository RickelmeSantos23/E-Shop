from datetime import datetime
from decimal import Decimal

from app.checkout.models import Coupon
from app.extensions import db


# Códigos explícitos de teste. Não representam promoções comerciais.
DEMO_COUPONS = (
    {
        "code": "TESTE10",
        "description": "Cupom de teste: 10% de desconto (máximo de R$ 50,00).",
        "discount_type": "percentage",
        "discount_value": Decimal("10.00"),
        "minimum_subtotal": Decimal("0.00"),
        "maximum_discount": Decimal("50.00"),
    },
    {
        "code": "TESTE20",
        "description": "Cupom de teste: R$ 20,00 de desconto em compras a partir de R$ 200,00.",
        "discount_type": "fixed",
        "discount_value": Decimal("20.00"),
        "minimum_subtotal": Decimal("200.00"),
        "maximum_discount": None,
    },
)


def seed_demo_coupons():
    """Create the demonstration coupons once, without overwriting existing rules."""
    valid_from = datetime(2026, 1, 1, 0, 0, 0)
    expires_at = datetime(2030, 12, 31, 23, 59, 59)

    changed = False
    for coupon_data in DEMO_COUPONS:
        existing = Coupon.query.filter_by(code=coupon_data["code"]).first()
        if existing:
            # Mantém as regras dos cupons demonstrativos alinhadas ao seed.
            # Isso também atualiza TESTE10 para não exigir valor mínimo.
            if existing.minimum_subtotal != coupon_data["minimum_subtotal"]:
                existing.minimum_subtotal = coupon_data["minimum_subtotal"]
                changed = True
            continue

        coupon = Coupon(
            **coupon_data,
            active=True,
            valid_from=valid_from,
            expires_at=expires_at,
        )
        db.session.add(coupon)
        changed = True

    if changed:
        db.session.commit()
