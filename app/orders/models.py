from datetime import datetime, timezone

from app.extensions import db


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
        index=True,
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    status = db.Column(db.String(24), nullable=False, default="demonstrativo")

    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    coupon_code = db.Column(db.String(32), nullable=True)
    coupon_description = db.Column(db.String(180), nullable=True)
    coupon_discount = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    shipping_method = db.Column(db.String(32), nullable=False)
    shipping_label = db.Column(db.String(80), nullable=False)
    shipping_estimate = db.Column(db.String(40), nullable=False)
    shipping_amount = db.Column(db.Numeric(10, 2), nullable=False)

    payment_method = db.Column(db.String(32), nullable=False)
    payment_method_label = db.Column(db.String(80), nullable=False)
    total = db.Column(db.Numeric(10, 2), nullable=False)

    recipient = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    postal_code = db.Column(db.String(8), nullable=False)
    street = db.Column(db.String(160), nullable=False)
    number = db.Column(db.String(20), nullable=False)
    complement = db.Column(db.String(120), nullable=True)
    neighborhood = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(2), nullable=False)

    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderItem.id",
    )

    __table_args__ = (
        db.CheckConstraint(
            "subtotal >= 0 AND coupon_discount >= 0 "
            "AND shipping_amount >= 0 AND total >= 0",
            name="ck_orders_nonnegative_amounts",
        ),
    )

    def __repr__(self):
        return f"<Order {self.id} user={self.user_id}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    product_name = db.Column(db.String(120), nullable=False)
    product_image = db.Column(db.String(255), nullable=True)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    line_subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_order_items_positive_quantity"),
        db.CheckConstraint(
            "unit_price >= 0 AND line_subtotal >= 0",
            name="ck_order_items_nonnegative_amounts",
        ),
    )

    def __repr__(self):
        return f"<OrderItem {self.id} order={self.order_id}>"
