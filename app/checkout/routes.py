from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.cart.routes import _build_cart_items
from app.checkout.forms import DeliveryAddressForm
from app.checkout.models import Coupon, UserAddress
from app.checkout.services import (
    DEMO_PAYMENT_OPTIONS,
    DEMO_SHIPPING_OPTIONS,
    calculate_coupon_discount as _calculate_coupon_discount,
    coupon_problem as _coupon_problem,
    find_payment_option as _find_payment_option,
    find_shipping_option as _find_shipping_option,
    get_applied_coupon as _get_applied_coupon,
    get_demo_coupons,
)
from app.extensions import db


checkout_bp = Blueprint("checkout", __name__)

# Valores exclusivamente demonstrativos. Não são consultados em transportadoras.
DEMO_ORIGIN_POSTAL_CODE = "00000-000"


def _is_ajax_request():
    """Identify requests sent by the checkout JavaScript."""
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _coupon_return_url():
    if request.form.get("return_to") == "cart":
        return url_for("cart.view_cart")
    return url_for("checkout.address")


def _coupon_ajax_response(message_type, message, subtotal, coupon_code=""):
    """Return only the coupon area and calculated totals for an AJAX update."""
    applied_coupon, coupon_discount = _get_applied_coupon(
        subtotal,
        notify_invalid=False,
    )
    selected_shipping = _find_shipping_option(
        session.get("checkout_shipping_method")
    )
    selected_payment = _find_payment_option(
        session.get("checkout_payment_method")
    )
    estimated_total = subtotal - coupon_discount
    if selected_shipping:
        estimated_total += selected_shipping["price"]

    coupon_feedback = {"type": message_type, "message": message}

    coupon_panel_html = render_template(
        "auth/checkout/partials/coupon_panel_content.html",
        coupon_feedback=coupon_feedback,
        applied_coupon=applied_coupon,
        coupon_discount=coupon_discount,
        demo_coupons=get_demo_coupons(),
        coupon_return_to=request.form.get("return_to", "checkout"),
    )
    coupon_summary_html = render_template(
        "auth/checkout/partials/coupon_summary.html",
        applied_coupon=applied_coupon,
        coupon_discount=coupon_discount,
        selected_shipping=selected_shipping,
        selected_payment=selected_payment,
        estimated_total=estimated_total,
    )

    return jsonify(
        success=message_type == "success",
        coupon_code=coupon_code,
        coupon_panel_html=coupon_panel_html,
        coupon_summary_html=coupon_summary_html,
    )


@checkout_bp.route("/finalizar-compra", methods=["GET", "POST"])
@login_required
def address():
    items, subtotal = _build_cart_items()
    if not items:
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_coupon_feedback", None)
        session.pop("checkout_payment_method", None)
        flash("Adicione pelo menos um produto antes de finalizar a compra.", "warning")
        return redirect(url_for("cart.view_cart"))

    saved_address_id = session.get("checkout_address_id")
    saved_address = UserAddress.query.filter_by(
        id=saved_address_id,
        user_id=current_user.id,
    ).first() if saved_address_id else None

    if saved_address:
        form = DeliveryAddressForm(obj=saved_address)
    else:
        form = DeliveryAddressForm(data={"email": current_user.email})

    if form.validate_on_submit():
        address_values = {
            "recipient": form.recipient.data,
            "email": form.email.data,
            "phone": form.phone.data,
            "postal_code": form.postal_code.data,
            "street": form.street.data,
            "number": form.number.data,
            "complement": form.complement.data or None,
            "neighborhood": form.neighborhood.data,
            "city": form.city.data,
            "state": form.state.data,
        }

        address_changed = saved_address is None or any(
            getattr(saved_address, field) != value
            for field, value in address_values.items()
        )

        if saved_address is None:
            saved_address = UserAddress(user_id=current_user.id)

        for field, value in address_values.items():
            setattr(saved_address, field, value)

        db.session.add(saved_address)
        db.session.commit()
        session["checkout_address_id"] = saved_address.id

        # Uma mudança no endereço invalida apenas a modalidade de entrega.
        if address_changed:
            session.pop("checkout_shipping_method", None)

        flash(
            "Endereço salvo. Agora escolha uma opção de entrega demonstrativa.",
            "success",
        )
        return redirect(url_for("checkout.address"))

    selected_shipping = _find_shipping_option(
        session.get("checkout_shipping_method")
    )
    if session.get("checkout_shipping_method") and not selected_shipping:
        session.pop("checkout_shipping_method", None)

    selected_payment = _find_payment_option(
        session.get("checkout_payment_method")
    )
    if session.get("checkout_payment_method") and not selected_payment:
        session.pop("checkout_payment_method", None)

    applied_coupon, coupon_discount = _get_applied_coupon(subtotal)
    coupon_feedback = session.pop("checkout_coupon_feedback", None)
    estimated_total = subtotal - coupon_discount
    if selected_shipping:
        estimated_total += selected_shipping["price"]

    return render_template(
        "auth/checkout/address.html",
        form=form,
        items=items,
        subtotal=subtotal,
        saved_address=bool(saved_address),
        shipping_options=DEMO_SHIPPING_OPTIONS,
        selected_shipping=selected_shipping,
        payment_options=DEMO_PAYMENT_OPTIONS,
        selected_payment=selected_payment,
        estimated_total=estimated_total,
        demo_origin_postal_code=DEMO_ORIGIN_POSTAL_CODE,
        applied_coupon=applied_coupon,
        coupon_discount=coupon_discount,
        coupon_feedback=coupon_feedback,
        coupon_return_to="checkout",
        demo_coupons=get_demo_coupons(),
    )


@checkout_bp.route("/finalizar-compra/cupom", methods=["POST"])
def apply_coupon():
    items, subtotal = _build_cart_items()
    is_ajax = _is_ajax_request()
    if not items:
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_payment_method", None)
        if is_ajax:
            return jsonify(redirect=url_for("cart.view_cart"))
        flash("Seu carrinho está vazio. Adicione produtos antes de aplicar um cupom.", "warning")
        return redirect(url_for("cart.view_cart"))

    code = (request.form.get("coupon_code") or "").strip().upper()
    if not code:
        message = "Digite o código do cupom."
        if is_ajax:
            return _coupon_ajax_response("error", message, subtotal, coupon_code=code)
        session["checkout_coupon_feedback"] = {
            "type": "error",
            "message": message,
        }
        return redirect(_coupon_return_url() + "#couponPanel")

    coupon = Coupon.query.filter(db.func.upper(Coupon.code) == code).first()
    problem = _coupon_problem(coupon, subtotal)
    if problem:
        if is_ajax:
            return _coupon_ajax_response("error", problem, subtotal, coupon_code=code)
        session["checkout_coupon_feedback"] = {
            "type": "error",
            "message": problem,
        }
        return redirect(_coupon_return_url() + "#couponPanel")

    session["checkout_coupon_id"] = coupon.id
    discount = _calculate_coupon_discount(coupon, subtotal)
    amount = f"R$ {discount:.2f}".replace(".", ",")
    message = f"Cupom {coupon.code} aplicado. Desconto demonstrativo de {amount}."
    if is_ajax:
        return _coupon_ajax_response("success", message, subtotal, coupon_code=code)

    session["checkout_coupon_feedback"] = {
        "type": "success",
        "message": message,
    }
    return redirect(_coupon_return_url() + "#couponPanel")


@checkout_bp.route("/finalizar-compra/cupom/remover", methods=["POST"])
def remove_coupon():
    _items, subtotal = _build_cart_items()
    is_ajax = _is_ajax_request()
    session.pop("checkout_coupon_id", None)
    message = "Cupom removido do checkout."
    if is_ajax:
        return _coupon_ajax_response("success", message, subtotal)

    session["checkout_coupon_feedback"] = {
        "type": "success",
        "message": message,
    }
    return redirect(_coupon_return_url() + "#couponPanel")


@checkout_bp.route("/finalizar-compra/frete", methods=["POST"])
@login_required
def select_shipping():
    items, subtotal = _build_cart_items()
    is_ajax = _is_ajax_request()

    if not items:
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_payment_method", None)
        if is_ajax:
            return jsonify(
                success=False,
                redirect=url_for("cart.view_cart"),
                message="Seu carrinho está vazio. Adicione produtos antes de continuar.",
            ), 400
        flash("Seu carrinho está vazio. Adicione produtos antes de continuar.", "warning")
        return redirect(url_for("cart.view_cart"))

    option = _find_shipping_option(request.form.get("shipping_method", ""))
    if not option:
        message = "Selecione uma opção de entrega válida."
        if is_ajax:
            return jsonify(success=False, message=message), 400
        flash(message, "error")
        return redirect(url_for("checkout.address"))

    if is_ajax:
        # O navegador envia também os campos atuais do formulário de endereço.
        # Assim, alterações ainda não salvas não são descartadas ao escolher o frete.
        address_form = DeliveryAddressForm()
        if not address_form.validate_on_submit():
            errors = {
                field_name: [str(error) for error in field_errors]
                for field_name, field_errors in address_form.errors.items()
            }
            return jsonify(
                success=False,
                message="Confira os dados do endereço antes de atualizar a entrega.",
                errors=errors,
            ), 422

        saved_address_id = session.get("checkout_address_id")
        saved_address = UserAddress.query.filter_by(
            id=saved_address_id,
            user_id=current_user.id,
        ).first() if saved_address_id else None

        address_values = {
            "recipient": address_form.recipient.data,
            "email": address_form.email.data,
            "phone": address_form.phone.data,
            "postal_code": address_form.postal_code.data,
            "street": address_form.street.data,
            "number": address_form.number.data,
            "complement": address_form.complement.data or None,
            "neighborhood": address_form.neighborhood.data,
            "city": address_form.city.data,
            "state": address_form.state.data,
        }

        address_changed = saved_address is None or any(
            getattr(saved_address, field_name) != value
            for field_name, value in address_values.items()
        )

        if saved_address is None:
            saved_address = UserAddress(user_id=current_user.id)

        for field_name, value in address_values.items():
            setattr(saved_address, field_name, value)

        db.session.add(saved_address)
        db.session.commit()
        session["checkout_address_id"] = saved_address.id

        # Se o endereço mudou, descarta a modalidade anterior e aplica a nova
        # escolhida nesta mesma ação.
        if address_changed:
            session.pop("checkout_shipping_method", None)
        session["checkout_shipping_method"] = option["id"]

        applied_coupon, coupon_discount = _get_applied_coupon(
            subtotal,
            notify_invalid=False,
        )
        estimated_total = subtotal - coupon_discount + option["price"]
        selected_payment = _find_payment_option(
            session.get("checkout_payment_method")
        )
        coupon_summary_html = render_template(
            "auth/checkout/partials/coupon_summary.html",
            applied_coupon=applied_coupon,
            coupon_discount=coupon_discount,
            selected_shipping=option,
            selected_payment=selected_payment,
            estimated_total=estimated_total,
        )

        return jsonify(
            success=True,
            message="Endereço atualizado e entrega selecionada com sucesso.",
            selected_shipping_id=option["id"],
            selected_shipping_name=option["name"],
            delivery_estimate=option["delivery_estimate"],
            coupon_summary_html=coupon_summary_html,
        )

    # Fallback sem JavaScript: mantém o comportamento tradicional para
    # quem já salvou o endereço pelo formulário principal.
    saved_address_id = session.get("checkout_address_id")
    saved_address = UserAddress.query.filter_by(
        id=saved_address_id,
        user_id=current_user.id,
    ).first() if saved_address_id else None

    if not saved_address:
        session.pop("checkout_shipping_method", None)
        flash("Salve seu endereço antes de escolher uma opção de entrega.", "warning")
        return redirect(url_for("checkout.address"))

    session["checkout_shipping_method"] = option["id"]
    flash(
        f"{option['name']} selecionada. Preço e prazo são apenas demonstrativos.",
        "success",
    )
    return redirect(url_for("checkout.address"))


@checkout_bp.route("/finalizar-compra/pagamento", methods=["POST"])
@login_required
def select_payment():
    items, subtotal = _build_cart_items()
    is_ajax = _is_ajax_request()

    if not items:
        session.pop("checkout_shipping_method", None)
        session.pop("checkout_coupon_id", None)
        session.pop("checkout_payment_method", None)
        if is_ajax:
            return jsonify(
                success=False,
                redirect=url_for("cart.view_cart"),
                message="Seu carrinho está vazio. Adicione produtos antes de continuar.",
            ), 400
        flash("Seu carrinho está vazio. Adicione produtos antes de continuar.", "warning")
        return redirect(url_for("cart.view_cart"))

    saved_address_id = session.get("checkout_address_id")
    saved_address = UserAddress.query.filter_by(
        id=saved_address_id,
        user_id=current_user.id,
    ).first() if saved_address_id else None
    selected_shipping = _find_shipping_option(
        session.get("checkout_shipping_method")
    )

    if not saved_address or not selected_shipping:
        message = "Salve o endereço e escolha uma entrega antes de selecionar o pagamento."
        if is_ajax:
            return jsonify(success=False, message=message), 409
        flash(message, "warning")
        return redirect(url_for("checkout.address"))

    option = _find_payment_option(request.form.get("payment_method", ""))
    if not option:
        message = "Selecione uma forma de pagamento demonstrativa válida."
        if is_ajax:
            return jsonify(success=False, message=message), 400
        flash(message, "error")
        return redirect(url_for("checkout.address"))

    session["checkout_payment_method"] = option["id"]

    applied_coupon, coupon_discount = _get_applied_coupon(
        subtotal,
        notify_invalid=False,
    )
    estimated_total = subtotal - coupon_discount + selected_shipping["price"]
    coupon_summary_html = render_template(
        "auth/checkout/partials/coupon_summary.html",
        applied_coupon=applied_coupon,
        coupon_discount=coupon_discount,
        selected_shipping=selected_shipping,
        selected_payment=option,
        estimated_total=estimated_total,
    )
    message = (
        f"{option['name']} selecionado para demonstração. "
        "Nenhum pagamento será realizado."
    )

    if is_ajax:
        return jsonify(
            success=True,
            message=message,
            selected_payment_id=option["id"],
            selected_payment_name=option["name"],
            coupon_summary_html=coupon_summary_html,
        )

    flash(message, "success")
    return redirect(url_for("checkout.address"))
