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
                    category="Hardware",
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
                    badge="featured",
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
                    badge="featured",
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

    def test_category_featured_offer_and_all_filters_match_their_counts(self):
        expected = [
            ({}, [
                self.product_ids["Notebook Ágil"],
                self.product_ids["Mouse Gamer"],
                self.product_ids["Headset Gamer"],
                self.product_ids["Teclado Mecânico"],
            ]),
            ({"category": "perifericos"}, [
                self.product_ids["Mouse Gamer"],
                self.product_ids["Headset Gamer"],
                self.product_ids["Teclado Mecânico"],
            ]),
            ({"category": "hardware"}, [
                self.product_ids["Notebook Ágil"],
            ]),
            ({"featured": "1"}, [
                self.product_ids["Mouse Gamer"],
                self.product_ids["Teclado Mecânico"],
            ]),
            ({"offers": "1"}, [
                self.product_ids["Notebook Ágil"],
                self.product_ids["Headset Gamer"],
            ]),
        ]

        for query, product_ids in expected:
            with self.subTest(query=query):
                response = self.client.get("/catalogo/filtros", query_string=query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json()["product_ids"], product_ids)
                self.assertEqual(response.get_json()["count"], len(product_ids))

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
        self.assertIn('data-footer-home', html)
        self.assertIn('data-home-top', html)
        self.assertIn('id="mobileFilterOpen"', html)
        self.assertIn('aria-controls="catalogFilterSidebar"', html)
        self.assertIn('data-category-name="Periféricos"', html)
        self.assertIn('<span class="catalog-filter-count">(3)</span>', html)
        self.assertIn('<span class="catalog-filter-count">(2)</span>', html)
        self.assertIn('data-featured-filter', html)
        self.assertIn('data-offer-filter', html)
        self.assertIn("Oferta", html)
        self.assertIn("Destaque", html)
        self.assertIn("-15% demonstrativo", html)
        self.assertIn('Disponível em estoque <small>(3)</small>', html)
        self.assertIn('id="catalogMinPrice"', html)
        self.assertIn('id="catalogInStock"', html)
        self.assertIn('id="monte-seu-setup"', html)
        self.assertIn("Loja demonstrativa: sem pagamentos ou entregas reais", html)
        self.assertNotIn("Frete grátis", html)
        self.assertNotIn("sem juros", html)
        self.assertEqual(detail.status_code, 200)
        detail_html = detail.get_data(as_text=True)
        self.assertIn("Preço demonstrativo", detail_html)
        self.assertIn('class="detail-price financial-value"', detail_html)
        self.assertIn('href="#opinioes"', detail_html)
        self.assertIn('href="#perguntas"', detail_html)

    def test_home_shows_real_rating_summaries_and_accessible_price_ranges(self):
        from app.auth.models import User
        from app.extensions import bcrypt
        from app.products.models import ProductOpinion

        with self.app.app_context():
            users = [
                User(
                    username="rating-user-{}".format(index),
                    email="rating-{}@example.com".format(index),
                    password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
                )
                for index in (1, 2)
            ]
            self.db.session.add_all(users)
            self.db.session.flush()
            headset_id = self.product_ids["Headset Gamer"]
            self.db.session.add_all(
                [
                    ProductOpinion(
                        product_id=headset_id,
                        user_id=users[0].id,
                        rating=4,
                        opinion="Boa qualidade.",
                    ),
                    ProductOpinion(
                        product_id=headset_id,
                        user_id=users[1].id,
                        rating=5,
                        opinion="Atendeu às expectativas.",
                    ),
                ]
            )
            self.db.session.commit()

        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-price-max="1000"', html)
        self.assertIn('id="catalogMinPriceRange"', html)
        self.assertIn('id="catalogMaxPriceRange"', html)
        self.assertIn('aria-label="Preço mínimo"', html)
        self.assertIn('aria-label="Preço máximo"', html)
        self.assertIn("Média 4,5 de 5, baseada em 2 opiniões", html)
        self.assertIn('<span class="product-rating-average">4,5</span>', html)
        self.assertIn("Sem avaliações", html)

    def test_featured_products_use_their_own_local_images(self):
        products = [
            self.Product(
                name="Controle Gamer",
                description="Controle para jogos.",
                price=Decimal("149.90"),
                stock=4,
                category="Periféricos",
                image="images/produtos/controle_xbox.png",
                active=True,
            ),
            self.Product(
                name="Headset Gamer",
                description="Headset para jogos.",
                price=Decimal("179.90"),
                stock=3,
                category="Periféricos",
                image="images/produtos/headset_gamer.png",
                active=True,
            ),
            self.Product(
                name="Teclado Mecânico",
                description="Teclado para digitação.",
                price=Decimal("189.90"),
                stock=2,
                category="Hardware",
                image="images/produtos/teclado_mecanico.png",
                active=True,
            ),
        ]
        with self.app.app_context():
            self.db.session.add_all(products)
            self.db.session.commit()

        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('alt="Controle Gamer" fetchpriority="high"', html)
        self.assertIn('src="/static/images/produtos/controle_xbox.png"', html)
        self.assertIn("Para jogar", html)
        self.assertIn("Para ouvir", html)
        self.assertIn("Para digitar", html)
        self.assertNotIn("files.cdn-files-a.com", html)
        setup_html = html.split(
            '<section class="section-pad setup-section" id="monte-seu-setup"', 1
        )[1].split('<section class="section-pad categories-section"', 1)[0]
        for product_name in ("Controle Gamer", "Headset Gamer", "Teclado Mecânico"):
            self.assertIn('data-setup-product="{}"'.format(product_name), setup_html)
        self.assertEqual(
            setup_html.count('class="product-add-form setup-add-form"'),
            3,
        )
        self.assertEqual(
            setup_html.count('class="setup-card-price financial-value"'),
            3,
        )
        self.assertEqual(setup_html.count("R$ "), 3)

    def test_control_hero_remains_when_other_featured_products_are_missing(self):
        with self.app.app_context():
            self.Product.query.filter(
                self.Product.name.in_(["Headset Gamer", "Teclado Mecânico"])
            ).delete(synchronize_session=False)
            self.db.session.add(
                self.Product(
                    name="Controle Gamer",
                    description="Controle para jogos.",
                    price=Decimal("149.90"),
                    stock=4,
                    category="Periféricos",
                    image="images/produtos/controle_xbox.png",
                    active=True,
                )
            )
            self.db.session.commit()

        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="heroShell"', html)
        self.assertEqual(html.count('data-hero-dot="'), 1)
        self.assertIn("01</strong> / 1", html)
        self.assertIn('src="/static/images/produtos/controle_xbox.png"', html)

    def test_home_renders_collapsible_filter_controls(self):
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="desktopFilterToggle"', html)
        self.assertIn('aria-controls="catalogFilterSidebar"', html)
        self.assertIn('aria-controls="catalogCategoryPanel"', html)
        self.assertIn('aria-controls="catalogFilterControls"', html)

    def test_home_renders_catalog_skeleton_container(self):
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            '<div class="catalog-skeleton-grid" id="catalogSkeletonGrid" aria-hidden="true" hidden></div>',
            html,
        )
        self.assertIn('id="productGrid"', html)

    def test_home_renders_demo_promo_strip_when_offers_exist(self):
        response = self.client.get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn('class="promo-strip"', html)
        self.assertIn('class="promo-strip-cta" href="#produtos" data-offer-filter', html)
        self.assertIn("Sem contagem regressiva artificial, cobrança ou envio real.", html)

    def test_cart_demo_notice_and_home_feedback_links(self):
        home_response = self.client.get("/")
        home_html = home_response.get_data(as_text=True)
        self.assertEqual(home_response.status_code, 200)
        self.assertIn("#opinioes", home_html)
        self.assertIn("#perguntas", home_html)
        self.assertIn('class="product-feedback-links"', home_html)

        cart_response = self.client.get("/carrinho")
        cart_html = cart_response.get_data(as_text=True)
        self.assertEqual(cart_response.status_code, 200)
        self.assertNotIn("sem juros", cart_html)
        self.assertIn("Loja demonstrativa: sem pagamentos ou entregas reais", cart_html)
        self.assertIn("Carrinho demonstrativo, sem cobrança ou envio real", cart_html)
