import os

from flask import Flask, render_template

from app.extensions import bcrypt, csrf, db, login_manager
from config import Config


def create_app():
    """Create the Flask application and connect its main components."""
    app = Flask(__name__)

    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # As extensões são ligadas à aplicação antes do registro das rotas.
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"

    # Imports locais evitam dependências circulares durante a criação do app.
    from app.auth.models import User
    from app.auth.commands import register_auth_commands
    from app.auth.routes import auth
    from app.cart.routes import cart_bp, get_cart_count
    from app.checkout.routes import checkout_bp
    from app.checkout.services import format_phone
    from app.checkout.seed import seed_demo_coupons
    from app.orders.models import Order, OrderItem
    from app.orders.routes import orders_bp
    from app.products.models import (
        Product,
        ProductAnswer,
        ProductOpinion,
        ProductQuestion,
    )
    from app.products.routes import products_bp

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    app.register_blueprint(auth)
    app.register_blueprint(products_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(orders_bp)
    register_auth_commands(app)
    app.add_template_filter(format_phone, "format_phone")

    @app.context_processor
    def inject_cart_count():
        return {"cart_count": get_cart_count()}

    # Cria as tabelas locais e garante a existência dos cupons demonstrativos.
    with app.app_context():
        db.create_all()
        seed_demo_coupons()

    @app.route("/")
    def home():
        products = Product.query.filter_by(active=True).order_by(Product.id.asc()).all()

        first_product = products[0] if products else None

        banner_products = {
            "controle": next(
                (p for p in products if p.name == "Controle Gamer"), first_product
            ),
            "headset": next(
                (p for p in products if p.name == "Headset Gamer"), first_product
            ),
            "teclado": next(
                (p for p in products if p.name == "Teclado Mecânico"), first_product
            ),
        }

        category_details = {
            "Informática": {
                "description": "Notebooks, monitores e estações de trabalho",
                "icon": "monitor",
            },
            "Periféricos": {
                "description": "Teclados, mouses, webcams e acessórios",
                "icon": "keyboard",
            },
            "Hardware": {
                "description": "SSDs, memórias, fontes e placas",
                "icon": "cpu",
            },
            "Gamer": {
                "description": "Headsets, cadeiras e acessórios RGB",
                "icon": "gamepad",
            },
            "Áudio": {
                "description": "Fones, caixas de som e microfones",
                "icon": "headphones",
            },
            "Acessórios": {
                "description": "Cabos, carregadores e organizadores",
                "icon": "plug",
            },
        }

        category_counts = {}
        for product in products:
            category_counts[product.category] = category_counts.get(product.category, 0) + 1

        categories = []
        category_order = list(category_details)

        for category_name in category_order:
            if category_name in category_counts:
                details = category_details[category_name]
                categories.append({
                    "name": category_name,
                    "description": details["description"],
                    "count": category_counts[category_name],
                    "icon": details["icon"],
                })

        for category_name in sorted(category_counts):
            if category_name not in category_details:
                categories.append({
                    "name": category_name,
                    "description": "Confira os produtos desta categoria",
                    "count": category_counts[category_name],
                    "icon": "gamepad",
                })

        return render_template(
            "auth/home.html",
            products=products,
            banner_products=banner_products,
            categories=categories,
        )

    return app
