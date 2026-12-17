import re
from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError

from app.auth.models import User
from app.checkout.models import Coupon, UserAddress
from app.checkout.services import (
    calculate_coupon_discount,
    coupon_problem,
    find_payment_option,
    find_shipping_option,
    normalize_phone,
)
from app.extensions import db
from app.orders.models import Order, OrderItem
from app.products.models import Product


CENT = Decimal("0.01")
ADDRESS_FIELDS = (
    "recipient",
    "email",
    "phone",
    "postal_code",
    "street",
    "number",
    "complement",
    "neighborhood",
    "city",
    "state",
)


class DemoOrderValidationError(ValueError):
    """Raised when the session checkout state is no longer valid."""


def _normalize_cart(raw_cart):
    if not isinstance(raw_cart, dict) or not raw_cart:
        raise DemoOrderValidationError("Seu carrinho está vazio.")

    cart = {}
    for raw_product_id, raw_quantity in raw_cart.items():
        try:
            product_id = int(raw_product_id)
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            raise DemoOrderValidationError(
                "O carrinho contém um produto ou uma quantidade inválida."
            )

        if (
            product_id <= 0
            or quantity <= 0
            or str(product_id) != str(raw_product_id)
            or str(quantity) != str(raw_quantity)
        ):
            raise DemoOrderValidationError(
                "O carrinho contém um produto ou uma quantidade inválida."
            )
        cart[product_id] = quantity

    return cart


def create_demo_order(
    *,
    user_id,
    raw_cart,
    address_id,
    shipping_method_id,
    payment_method_id,
    coupon_id,
):
    cart = _normalize_cart(raw_cart)

    user = db.session.get(User, user_id)
    if user is None:
        raise DemoOrderValidationError("Entre na sua conta para concluir o pedido.")

    address = UserAddress.query.filter_by(
        id=address_id,
        user_id=user_id,
    ).first() if address_id else None
    if address is None or any(
        not getattr(address, field_name)
        for field_name in ADDRESS_FIELDS
        if field_name != "complement"
    ):
        raise DemoOrderValidationError(
            "Salve um endereço válido antes de concluir o pedido."
        )
    try:
        normalized_phone = normalize_phone(address.phone, None)
    except ValueError:
        normalized_phone = None
    if (
        not re.fullmatch(r"\d{8}", address.postal_code)
        or not normalized_phone
        or not re.fullmatch(r"[A-Z]{2}", address.state)
    ):
        raise DemoOrderValidationError(
            "Confira o CEP, telefone e estado do endereço antes de concluir."
        )

    shipping = find_shipping_option(shipping_method_id)
    if shipping is None:
        raise DemoOrderValidationError(
            "Selecione uma opção de entrega demonstrativa válida."
        )

    payment = find_payment_option(payment_method_id)
    if payment is None:
        raise DemoOrderValidationError(
            "Selecione uma forma de pagamento demonstrativa válida."
        )

    products = Product.query.filter(Product.id.in_(cart)).all()
    products_by_id = {product.id: product for product in products}
    if len(products_by_id) != len(cart):
        raise DemoOrderValidationError(
            "Um ou mais produtos não estão mais disponíveis. Revise seu carrinho."
        )

    subtotal = Decimal("0.00")
    for product_id, quantity in cart.items():
        product = products_by_id[product_id]
        if (
            not product.active
            or product.stock <= 0
            or quantity > product.stock
            or product.price < 0
        ):
            raise DemoOrderValidationError(
                f"Os dados de {product.name} mudaram. "
                "Revise o carrinho antes de concluir."
            )
        subtotal += product.price * quantity
    subtotal = subtotal.quantize(CENT)

    coupon = None
    coupon_discount = Decimal("0.00")
    if coupon_id:
        coupon = db.session.get(Coupon, coupon_id)
        problem = coupon_problem(coupon, subtotal)
        if problem:
            raise DemoOrderValidationError(
                f"O cupom aplicado não pode ser usado: {problem}"
            )
        coupon_discount = calculate_coupon_discount(coupon, subtotal)

    shipping_amount = shipping["price"].quantize(CENT)
    total = (subtotal - coupon_discount + shipping_amount).quantize(CENT)

    order = Order(
        user_id=user_id,
        status="demonstrativo",
        subtotal=subtotal,
        coupon_code=coupon.code if coupon else None,
        coupon_description=coupon.description if coupon else None,
        coupon_discount=coupon_discount,
        shipping_method=shipping["id"],
        shipping_label=shipping["name"],
        shipping_estimate=shipping["delivery_estimate"],
        shipping_amount=shipping_amount,
        payment_method=payment["id"],
        payment_method_label=payment["name"],
        total=total,
        **{
            field_name: getattr(address, field_name)
            for field_name in ADDRESS_FIELDS
            if field_name != "phone"
        },
        phone=normalized_phone,
    )
    order.items = []
    for product_id, quantity in cart.items():
        product = products_by_id[product_id]
        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                product_image=product.image,
                unit_price=product.price,
                quantity=quantity,
                line_subtotal=(product.price * quantity).quantize(CENT),
            )
        )

    try:
        db.session.add(order)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return order
