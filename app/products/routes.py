from flask import Blueprint, render_template, abort

from app.products.models import Product


products_bp = Blueprint("products", __name__)


@products_bp.route("/produto/<int:product_id>")
def detail(product_id):
    product = Product.query.filter_by(
        id=product_id,
        active=True
    ).first()

    if product is None:
        abort(404)

    categories = [
        row[0]
        for row in Product.query.with_entities(Product.category)
        .filter_by(active=True)
        .distinct()
        .order_by(Product.category)
        .all()
    ]

    return render_template(
        "auth/products/detail.html",
        product=product,
        categories=categories,
    )
