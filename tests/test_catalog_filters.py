import unittest
from decimal import Decimal
from unittest.mock import patch

from config import Config


class CatalogFilterTests(unittest.TestCase):
    def setUp(self):
        self.config_patches = [
            patch.object(Config, "SQLALCHEMY_DATABASE_URI", "sqlite://"),
            patch.object(Config, "SECRET_KEY", "catalog-test-secret"),
            patch.object(Config, "WTF_CSRF_ENABLED", False, create=True),
        ]
        for config_patch in self.config_patches:
            config_patch.start()

        from app import create_app
        from app.extensions import db
        from app.products.models import Product

        self.db = db
        self.Product = Product
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

        with self.app.app_context():
            products = [
                Product(
                    name="Notebook Ágil",
                    description="Computador portátil para trabalho.",
                    price=Decimal("1000.00"),
                    stock=3,
                    category="Informática",
                    image="test.png",
                    badge="offer",
                    active=True,
                ),
                Product(
                    name="Mouse Gamer",
                    description="Mouse para jogos.",
                    price=Decimal("150.00"),
                    stock=0,
                    category="Periféricos",
                    image="test.png",
                    active=True,
                ),
                Product(
                    name="Headset Gamer",
                    description="Áudio para jogos.",
                    price=Decimal("300.00"),
                    stock=5,
                    category="Periféricos",
                    image="test.png",
                    badge="offer",
                    active=True,
                ),
                Product(
                    name="Teclado Mecânico",
                    description="Teclado para jogos e trabalho.",
                    price=Decimal("220.00"),
                    stock=2,
                    category="Periféricos",
                    image="test.png",
                    active=True,
                ),
                Product(
                    name="Monitor inativo",
                    description="Produto inativo não deve aparecer.",
                    price=Decimal("50.00"),
                    stock=10,
                    category="Informática",
                    image="test.png",
                    active=False,
                ),
            ]
            self.db.session.add_all(products)
            self.db.session.commit()
            self.product_ids = {
                product.name: product.id
                for product in products
            }

    def tearDown(self):
        with self.app.app_context():
            self.db.session.remove()
            self.db.drop_all()
            self.db.engine.dispose()
        for config_patch in reversed(self.config_patches):
            config_patch.stop()

    def test_filters_can_be_combined_and_match_accented_category(self):
        response = self.client.get(
            "/catalogo/filtros",
            query_string={
                "search": "gamer",
                "category": "perifericos",
                "offers": "1",
                "in_stock": "1",
                "min_price": "200",
                "max_price": "350",
                "sort": "price_asc",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["product_ids"],
            [self.product_ids["Headset Gamer"]],
        )

    def test_price_range_stock_and_sort_order(self):
        response = self.client.get(
            "/catalogo/filtros",
            query_string={
                "min_price": "150",
                "max_price": "350",
                "in_stock": "1",
                "sort": "price_desc",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["product_ids"],
            [
                self.product_ids["Headset Gamer"],
                self.product_ids["Teclado Mecânico"],
            ],
        )

        response = self.client.get(
            "/catalogo/filtros",
            query_string={
                "min_price": "150",
                "max_price": "350",
                "in_stock": "1",
                "sort": "price_asc",
            },
        )
        self.assertEqual(
            response.get_json()["product_ids"],
            [
                self.product_ids["Teclado Mecânico"],
                self.product_ids["Headset Gamer"],
            ],
        )

    def test_invalid_price_range_returns_validation_error(self):
        response = self.client.get(
            "/catalogo/filtros",
            query_string={"min_price": "300", "max_price": "200"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("mínimo", response.get_json()["error"])

    def test_home_and_product_detail_routes_remain_available(self):
        home = self.client.get("/")
        detail = self.client.get(
            "/produto/{}".format(self.product_ids["Notebook Ágil"])
        )
        html = home.get_data(as_text=True)

        self.assertEqual(home.status_code, 200)
        self.assertIn('id="catalogFilterSidebar"', html)
        self.assertIn('id="mobileFilterOpen"', html)
        self.assertIn('aria-controls="catalogFilterSidebar"', html)
        self.assertIn('data-category-name="Periféricos"', html)
        self.assertIn('<span class="catalog-filter-count">(3)</span>', html)
        self.assertIn('<span class="catalog-filter-count">(2)</span>', html)
        self.assertIn('Disponível em estoque <small>(3)</small>', html)
        self.assertIn('id="catalogMinPrice"', html)
        self.assertIn('id="catalogInStock"', html)
        self.assertEqual(detail.status_code, 200)
