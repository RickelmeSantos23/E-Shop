from decimal import Decimal
from urllib.parse import urlsplit

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from app.checkout.services import (
    find_payment_option,
    find_shipping_option,
    get_applied_coupon,
    get_demo_coupons,
)
from app.products.models import Product
from app.products.variants import resolve_product_color


cart_bp = Blueprint("cart", __name__)


def _read_cart():
    """Return a clean cart dictionary with product IDs and positive quantities."""
    stored_cart = session.get("cart", {})
    if not isinstance(stored_cart, dict):
        return {}

    cart = {}
    for product_id, quantity in stored_cart.items():
        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            continue

        if product_id > 0 and quantity > 0:
            cart[str(product_id)] = quantity

    return cart


def _read_cart_colors():
    """Return a clean dictionary mapping product IDs to submitted color slugs."""
    stored_colors = session.get("cart_colors", {})
    if not isinstance(stored_colors, dict):
        return {}

    colors = {}
    for product_id, color_slug in stored_colors.items():
        if not isinstance(color_slug, str):
            continue
        try:
            parsed_id = int(product_id)
        except (TypeError, ValueError):
            continue
        normalized_slug = color_slug.strip().lower()
        if parsed_id > 0 and normalized_slug:
            colors[str(parsed_id)] = normalized_slug

    return colors


def get_cart_count():
    """Count all units currently stored in the visitor's cart."""
    return sum(_read_cart().values())


def _safe_next_path():
    """Only redirect to a local path supplied by one of our own forms."""
    target = request.form.get("next", "")

    if (
        not target
        or not target.startswith("/")
        or target.startswith("//")
        or "\\" in target
        or any(ord(character) < 32 for character in target)
    ):
        return None

    parsed_target = urlsplit(target)
    if parsed_target.scheme or parsed_target.netloc:
        return None

    return target


def _redirect_after_action():
    return redirect(_safe_next_path() or url_for("cart.view_cart"))


def _add_to_cart_response(message, category):
    """Return JSON for catalog AJAX requests, or keep the normal form redirect."""
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({
            "message": message,
            "category": category,
            "cart_count": get_cart_count(),
        })

    flash(message, category)
    return _redirect_after_action()


def _build_cart_items():
    cart = _read_cart()
    cart_colors = _read_cart_colors()
    product_ids = [int(product_id) for product_id in cart]

    products = Product.query.filter(
        Product.id.in_(product_ids),
        Product.active.is_(True),
    ).all() if product_ids else []
    products_by_id = {product.id: product for product in products}

    items = []
    clean_cart = {}
    clean_colors = {}
    removed_item = False
    subtotal = Decimal("0.00")

    for product_id, quantity in cart.items():
        product = products_by_id.get(int(product_id))
        if product is None or product.stock <= 0:
            removed_item = True
            continue

        available_quantity = min(quantity, product.stock)
        if available_quantity != quantity:
            removed_item = True

        clean_cart[product_id] = available_quantity
        color_option = resolve_product_color(product, cart_colors.get(product_id))
        if color_option:
            clean_colors[product_id] = color_option["slug"]
        item_subtotal = product.price * available_quantity
        subtotal += item_subtotal

        items.append({
            "product": product,
            "quantity": available_quantity,
            "subtotal": item_subtotal,
            "color": color_option,
        })

    if clean_cart != cart:
        session["cart"] = clean_cart
    if clean_colors != cart_colors:
        if clean_colors:
            session["cart_colors"] = clean_colors
        else:
            session.pop("cart_colors", None)

    if removed_item:
        flash("O carrinho foi atualizado porque um produto ficou indisponível ou teve o estoque alterado.", "warning")

    return items, subtotal


def _build_quantity_update_context(items, subtotal, previous_coupon_id):
    if items:
        applied_coupon, coupon_discount = get_applied_coupon(
            subtotal,
            notify_invalid=False,
        )
        selected_shipping = find_shipping_option(
            session.get("checkout_shipping_method")
        )
        selected_payment = find_payment_option(
            session.get("checkout_payment_method")
        )
        if session.get("checkout_shipping_method") and not selected_shipping:
            session.pop("checkout_shipping_method", None)
        if session.get("checkout_payment_method") and not selected_payment:
            session.pop("checkout_payment_method", None)
    else:
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_coupon_feedback", None)
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_payment_method", None)
        applied_coupon = None
        coupon_discount = Decimal("0.00")
        selected_shipping = None
        selected_payment = None

    estimated_total = subtotal - coupon_discount
    if selected_shipping:
        estimated_total += selected_shipping["price"]

    coupon_feedback = None
    if previous_coupon_id and not applied_coupon and items:
        coupon_feedback = {
            "type": "warning",
            "message": "O cupom foi removido porque não é mais válido para o carrinho atualizado.",
        }

    return {
        "applied_coupon": applied_coupon,
        "coupon_discount": coupon_discount,
        "selected_shipping": selected_shipping,
        "selected_payment": selected_payment,
        "estimated_total": estimated_total,
        "coupon_feedback": coupon_feedback,
        "coupon_return_to": "cart",
        "demo_coupons": get_demo_coupons(),
    }


@cart_bp.route("/carrinho")
def view_cart():
    items, subtotal = _build_cart_items()
    if items:
        applied_coupon, coupon_discount = get_applied_coupon(subtotal)
        selected_shipping = find_shipping_option(
            session.get("checkout_shipping_method")
        )
        selected_payment = find_payment_option(
            session.get("checkout_payment_method")
        )
        if session.get("checkout_shipping_method") and not selected_shipping:
            session.pop("checkout_shipping_method", None)
        if session.get("checkout_payment_method") and not selected_payment:
            session.pop("checkout_payment_method", None)
    else:
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_coupon_feedback", None)
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_payment_method", None)
        applied_coupon = None
        coupon_discount = Decimal("0.00")
        selected_shipping = None
        selected_payment = None

    estimated_total = subtotal - coupon_discount
    if selected_shipping:
        estimated_total += selected_shipping["price"]

    return render_template(
        "auth/cart.html",
        items=items,
        subtotal=subtotal,
        applied_coupon=applied_coupon,
        coupon_discount=coupon_discount,
        selected_shipping=selected_shipping,
        selected_payment=selected_payment,
        estimated_total=estimated_total,
        coupon_feedback=session.pop("checkout_coupon_feedback", None),
        coupon_return_to="cart",
        demo_coupons=get_demo_coupons(),
    )


@cart_bp.route("/carrinho/adicionar/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = Product.query.filter_by(id=product_id, active=True).first_or_404()
    cart = _read_cart()
    product_key = str(product.id)
    current_quantity = cart.get(product_key, 0)

    if product.stock <= 0:
        return _add_to_cart_response("Este produto está indisponível no momento.", "error")

    try:
        requested_quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        requested_quantity = 1

    requested_quantity = max(1, requested_quantity)
    remaining_stock = product.stock - current_quantity

    if remaining_stock <= 0:
        return _add_to_cart_response(
            "Você já adicionou ao carrinho todo o estoque disponível deste produto.",
            "warning",
        )

    quantity_to_add = min(requested_quantity, remaining_stock)
    cart[product_key] = current_quantity + quantity_to_add
    session["cart"] = cart

    raw_color = request.form.get("color")
    if raw_color is not None and raw_color.strip():
        resolved_color = resolve_product_color(product, raw_color)
        if resolved_color:
            cart_colors = _read_cart_colors()
            cart_colors[product_key] = resolved_color["slug"]
            session["cart_colors"] = cart_colors

    if quantity_to_add < requested_quantity:
        message = f"Adicionamos {quantity_to_add} unidade(s) de {product.name}, conforme o estoque disponível."
        category = "warning"
    else:
        message = f"{product.name} foi adicionado ao carrinho."
        category = "success"

    return _add_to_cart_response(message, category)


@cart_bp.route("/carrinho/atualizar/<int:product_id>", methods=["POST"])
def update_quantity(product_id):
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    product = Product.query.filter_by(id=product_id, active=True).first_or_404()
    cart = _read_cart()
    product_key = str(product.id)

    if product_key not in cart:
        if is_ajax:
            return jsonify(
                success=False,
                message="Este produto não está no carrinho.",
            ), 404
        flash("Este produto não está no carrinho.", "warning")
        return redirect(url_for("cart.view_cart"))

    try:
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 0

    if quantity < 1:
        if is_ajax:
            return jsonify(
                success=False,
                message="Informe uma quantidade válida.",
            ), 422
        flash("Informe uma quantidade válida.", "error")
        message = "Informe uma quantidade válida."
        category = "error"
    elif product.stock <= 0:
        cart.pop(product_key, None)
        message = "Este produto ficou indisponível e foi removido do carrinho."
        category = "warning"
    else:
        cart[product_key] = min(quantity, product.stock)
        if quantity > product.stock:
            message = f"A quantidade foi ajustada ao estoque disponível: {product.stock} unidade(s)."
            category = "warning"
        else:
            message = "Quantidade atualizada."
            category = "success"

    session["cart"] = cart
    if is_ajax:
        previous_coupon_id = session.get("checkout_coupon_id")
        items, subtotal = _build_cart_items()
        context = _build_quantity_update_context(
            items,
            subtotal,
            previous_coupon_id,
        )
        return jsonify(
            success=True,
            message=message,
            category=category,
            cart_count=get_cart_count(),
            cart_content_html=render_template(
                "auth/partials/cart_contents.html",
                items=items,
                subtotal=subtotal,
                **context,
            ),
        )

    flash(message, category)
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/carrinho/remover/<int:product_id>", methods=["POST"])
def remove_item(product_id):
    product_key = str(product_id)
    cart = _read_cart()
    cart.pop(product_key, None)
    session["cart"] = cart
    cart_colors = _read_cart_colors()
    if product_key in cart_colors:
        cart_colors.pop(product_key, None)
        if cart_colors:
            session["cart_colors"] = cart_colors
        else:
            session.pop("cart_colors", None)
    flash("Produto removido do carrinho.", "success")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/carrinho/limpar", methods=["POST"])
def clear_cart():
    session["cart"] = {}
    session.pop("cart_colors", None)
    session.pop("checkout_coupon_id", None)
    session.pop("checkout_coupon_feedback", None)
    session.pop("checkout_shipping_method", None)
    session.pop("checkout_payment_method", None)
    flash("Seu carrinho foi limpo.", "success")
    return redirect(url_for("cart.view_cart"))
