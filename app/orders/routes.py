from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from app.orders.models import Order
from app.products.models import Product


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
    item_product_ids = {
        item.product_id for item in order.items if item.product_id is not None
    }
    active_product_ids = set()
    if item_product_ids:
        active_product_ids = {
            product_id
            for (product_id,) in Product.query.with_entities(Product.id)
            .filter(
                Product.id.in_(item_product_ids),
                Product.active.is_(True),
            )
            .all()
        }
    return render_template(
        "auth/orders/detail.html",
        order=order,
        active_product_ids=active_product_ids,
    )
