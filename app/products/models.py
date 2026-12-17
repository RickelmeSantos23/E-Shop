
from datetime import datetime, timezone

from app.extensions import db


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(120),
        nullable=False
    )

    description = db.Column(
        db.String(255),
        nullable=False
    )

    price = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    stock = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    category = db.Column(
        db.String(80),
        nullable=False
    )

    image = db.Column(
        db.String(255),
        nullable=False
    )

    badge = db.Column(
        db.String(50),
        nullable=True
    )

    active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )

    def __repr__(self):
        return f"<Product {self.name}>"


class ProductQuestion(db.Model):
    __tablename__ = "product_questions"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User")
    product = db.relationship("Product")
    answer = db.relationship(
        "ProductAnswer",
        back_populates="question",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self):
        return f"<ProductQuestion {self.id} product={self.product_id}>"


class ProductOpinion(db.Model):
    __tablename__ = "product_opinions"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rating = db.Column(db.Integer, nullable=False)
    opinion = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User")
    product = db.relationship("Product")

    __table_args__ = (
        db.UniqueConstraint(
            "product_id",
            "user_id",
            name="uq_product_opinions_product_user",
        ),
        db.CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_product_opinions_rating_range",
        ),
    )

    def __repr__(self):
        return f"<ProductOpinion {self.id} product={self.product_id}>"


class ProductAnswer(db.Model):
    __tablename__ = "product_answers"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(
        db.Integer,
        db.ForeignKey("product_questions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    admin_user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="SET NULL"),
        nullable=True,
    )
    admin_username = db.Column(db.String(80), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    question = db.relationship("ProductQuestion", back_populates="answer")
    admin_user = db.relationship("User")

    def __repr__(self):
        return f"<ProductAnswer {self.id} question={self.question_id}>"
