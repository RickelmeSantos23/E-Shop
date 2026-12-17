from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import re

from flask import flash, session

from app.checkout.models import Coupon
from app.extensions import db


CENT = Decimal("0.01")

PHONE_COUNTRY_CODES = (
    ("+55", "Brasil (+55)"),
    ("+1", "Estados Unidos / Canadá (+1)"),
    ("+351", "Portugal (+351)"),
    ("+54", "Argentina (+54)"),
    ("+34", "Espanha (+34)"),
    ("+44", "Reino Unido (+44)"),
    ("+33", "França (+33)"),
    ("+49", "Alemanha (+49)"),
    ("+39", "Itália (+39)"),
    ("+52", "México (+52)"),
    ("+61", "Austrália (+61)"),
    ("+81", "Japão (+81)"),
    ("+86", "China (+86)"),
)
_PHONE_LENGTHS = {
    "+55": (10, 11),
    "+1": (10, 10),
    "+351": (9, 9),
    "+54": (10, 11),
    "+34": (9, 9),
    "+44": (9, 10),
    "+33": (9, 9),
    "+49": (7, 12),
    "+39": (6, 11),
    "+52": (10, 10),
    "+61": (9, 9),
    "+81": (9, 10),
    "+86": (11, 11),
}
_PHONE_CODES_LONGEST_FIRST = tuple(
    sorted((code for code, _label in PHONE_COUNTRY_CODES), key=len, reverse=True)
)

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
        "name": "Cartão de Crédito ou Débito",
        "description": "Demonstração sem solicitar ou armazenar dados do cartão.",
    },
    {
        "id": "boleto",
        "name": "Boleto bancário",
        "description": "Opção ilustrativa, sem gerar boleto ou cobrança.",
    },
)


def split_phone(phone):
    """Return a known DDI and national number; legacy numbers are assumed Brazilian."""
    raw_phone = str(phone or "").strip()
    if raw_phone.startswith("00"):
        raw_phone = "+" + raw_phone[2:]

    digits = re.sub(r"\D", "", raw_phone)
    if raw_phone.startswith("+"):
        for country_code in _PHONE_CODES_LONGEST_FIRST:
            code_digits = country_code[1:]
            if digits.startswith(code_digits):
                return country_code, digits[len(code_digits):]
        return None, digits

    return "+55", digits


def normalize_phone(phone, country_code="+55"):
    """Normalize supported international numbers to an E.164-style value."""
    raw_phone = str(phone or "").strip()
    if raw_phone.startswith("+") or raw_phone.startswith("00"):
        parsed_code, national_number = split_phone(raw_phone)
        if parsed_code is None:
            raise ValueError("Selecione um DDI suportado e informe o telefone.")
        country_code = parsed_code
    else:
        national_number = re.sub(r"\D", "", raw_phone)
        country_code = country_code or "+55"
        if country_code not in _PHONE_LENGTHS:
            raise ValueError("Selecione um DDI válido.")

        code_digits = country_code[1:]
        minimum, maximum = _PHONE_LENGTHS[country_code]
        if (
            national_number.startswith(code_digits)
            and len(national_number) > maximum
        ):
            national_number = national_number[len(code_digits):]

    if country_code not in _PHONE_LENGTHS:
        raise ValueError("Selecione um DDI válido.")

    minimum, maximum = _PHONE_LENGTHS[country_code]
    if not minimum <= len(national_number) <= maximum:
        raise ValueError("Confira o DDI, DDD e a quantidade de dígitos do telefone.")

    return country_code + national_number


def format_phone(phone):
    """Format current E.164 values and legacy Brazilian numbers for display."""
    original = str(phone or "").strip()
    if not original:
        return ""

    country_code, national_number = split_phone(original)
    if country_code is None:
        return original

    if country_code == "+55" and len(national_number) in (10, 11):
        area_code = national_number[:2]
        subscriber = national_number[2:]
        if len(subscriber) == 9:
            subscriber = f"{subscriber[:5]}-{subscriber[5:]}"
        else:
            subscriber = f"{subscriber[:4]}-{subscriber[4:]}"
        return f"+55 ({area_code}) {subscriber}"

    if country_code == "+1" and len(national_number) == 10:
        return (
            f"+1 ({national_number[:3]}) "
            f"{national_number[3:6]}-{national_number[6:]}"
        )

    if country_code in {"+351", "+34"} and len(national_number) == 9:
        return (
            f"{country_code} {national_number[:3]} "
            f"{national_number[3:6]} {national_number[6:]}"
        )

    if country_code == "+54" and len(national_number) in (10, 11):
        return (
            f"+54 {national_number[:2]} "
            f"{national_number[2:-4]}-{national_number[-4:]}"
        )

    return f"{country_code} {' '.join(national_number[i:i + 3] for i in range(0, len(national_number), 3))}"


def find_shipping_option(option_id):
    return next(
        (option for option in DEMO_SHIPPING_OPTIONS if option["id"] == option_id),
        None,
    )


def find_payment_option(option_id):
    if option_id == "debito":
        option_id = "cartao"

    return next(
        (option for option in DEMO_PAYMENT_OPTIONS if option["id"] == option_id),
        None,
    )


def _as_utc_aware(value):
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def coupon_problem(coupon, subtotal):
    """Return a validation message, or None when the coupon can be applied."""
    if not coupon or not coupon.active:
        return "Esse cupom não existe ou está indisponível."

    now = datetime.now(timezone.utc)
    if coupon.valid_from and now < _as_utc_aware(coupon.valid_from):
        return "Esse cupom ainda não está válido."
    if coupon.expires_at and now > _as_utc_aware(coupon.expires_at):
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
