from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from flask import flash, session

from app.checkout.models import Coupon
from app.extensions import db


CENT = Decimal("0.01")

DEMO_SHIPPING_OPTIONS = (
    {
        "id": "economica",
        "name": "Entrega econômica",
        "description": "Para quem pode esperar um pouco mais",
        "delivery_estimate": "7 a 10 dias úteis",
        "price": Decimal("14.90"),
    },
    {
        "id": "padrao",
        "name": "Entrega padrão",
        "description": "Equilíbrio entre prazo e preço",
        "delivery_estimate": "4 a 6 dias úteis",
        "price": Decimal("19.90"),
    },
    {
        "id": "expressa",
        "name": "Entrega expressa",
        "description": "Opção demonstrativa mais rápida",
        "delivery_estimate": "2 a 3 dias úteis",
        "price": Decimal("29.90"),
    },
)

DEMO_PAYMENT_OPTIONS = (
    {
        "id": "pix",
        "name": "PIX",
        "description": "Opção ilustrativa, sem gerar QR Code ou cobrança.",
    },
    {
        "id": "cartao",
        "name": "Cartão de crédito",
        "description": "Demonstração sem solicitar ou armazenar dados do cartão.",
    },
    {
        "id": "boleto",
        "name": "Boleto bancário",
        "description": "Opção ilustrativa, sem gerar boleto ou cobrança.",
    },
)


def find_shipping_option(option_id):
    return next(
        (option for option in DEMO_SHIPPING_OPTIONS if option["id"] == option_id),
        None,
    )


def find_payment_option(option_id):
    return next(
        (option for option in DEMO_PAYMENT_OPTIONS if option["id"] == option_id),
        None,
    )


def coupon_problem(coupon, subtotal):
    """Return a validation message, or None when the coupon can be applied."""
    if not coupon or not coupon.active:
        return "Esse cupom não existe ou está indisponível."

    now = datetime.utcnow()
    if coupon.valid_from and now < coupon.valid_from:
        return "Esse cupom ainda não está válido."
    if coupon.expires_at and now > coupon.expires_at:
        return "A validade desse cupom terminou."
    if coupon.discount_type not in {"percentage", "fixed"}:
        return "A regra desse cupom está inválida."
    if coupon.discount_value <= 0:
        return "A regra desse cupom está inválida."
    minimum_subtotal = coupon.minimum_subtotal or Decimal("0.00")
    if minimum_subtotal > 0 and subtotal < minimum_subtotal:
        minimum = f"R$ {minimum_subtotal:.2f}".replace(".", ",")
        return (
            "Você não atingiu o valor mínimo para utilizar o cupom. "
            f"O subtotal mínimo é {minimum}."
        )

    return None


def calculate_coupon_discount(coupon, subtotal):
    if coupon.discount_type == "percentage":
        discount = subtotal * coupon.discount_value / Decimal("100")
    else:
        discount = coupon.discount_value

    if coupon.maximum_discount is not None:
        discount = min(discount, coupon.maximum_discount)

    return min(discount, subtotal).quantize(CENT, rounding=ROUND_HALF_UP)


def get_applied_coupon(subtotal, notify_invalid=True):
    coupon_id = session.get("checkout_coupon_id")
    if not coupon_id:
        return None, Decimal("0.00")

    coupon = db.session.get(Coupon, coupon_id)
    problem = coupon_problem(coupon, subtotal)
    if problem:
        session.pop("checkout_coupon_id", None)
        if notify_invalid:
            flash(f"O cupom aplicado foi removido: {problem}", "warning")
        return None, Decimal("0.00")

    return coupon, calculate_coupon_discount(coupon, subtotal)


def get_demo_coupons():
    return Coupon.query.filter(
        Coupon.code.in_(["TESTE10", "TESTE20"]),
        Coupon.active.is_(True),
    ).order_by(Coupon.code.asc()).all()
