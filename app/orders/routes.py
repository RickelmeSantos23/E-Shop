from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from app.orders.models import Order


orders_bp = Blueprint("orders", __name__)
RECENT_ORDERS_LIMIT = 5


@orders_bp.route("/conta/compras")
@login_required
def purchases():
    orders = (
        Order.query.options(selectinload(Order.items))
        .filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(RECENT_ORDERS_LIMIT)
        .all()
    )
    return render_template(
        "auth/orders/list.html",
        orders=orders,
        page="purchases",
        recent_orders_limit=RECENT_ORDERS_LIMIT,
    )


@orders_bp.route("/conta/historico")
@login_required
def history():
    orders = (
        Order.query.options(selectinload(Order.items))
        .filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
    )
    return render_template(
        "auth/orders/list.html",
        orders=orders,
        page="history",
        recent_orders_limit=RECENT_ORDERS_LIMIT,
    )


@orders_bp.route("/conta/pedidos/<int:order_id>")
@login_required
def detail(order_id):
    order = (
        Order.query.options(selectinload(Order.items))
        .filter_by(id=order_id, user_id=current_user.id)
        .first_or_404()
    )
    return render_template("auth/orders/detail.html", order=order)
