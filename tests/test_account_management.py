import unittest
from decimal import Decimal
from unittest.mock import patch

from config import Config


class AccountManagementTests(unittest.TestCase):
    def setUp(self):
        self.config_patches = [
            patch.object(Config, "SQLALCHEMY_DATABASE_URI", "sqlite://"),
            patch.object(Config, "SECRET_KEY", "account-test-secret"),
            patch.object(Config, "WTF_CSRF_ENABLED", False, create=True),
        ]
        for config_patch in self.config_patches:
            config_patch.start()

        from app import create_app
        from app.auth.models import User
        from app.checkout.models import UserAddress
        from app.extensions import bcrypt, db
        from app.orders.models import Order, OrderItem
        from app.products.models import Product, ProductAnswer, ProductOpinion, ProductQuestion

        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.db = db
        self.bcrypt = bcrypt
        self.User = User
        self.UserAddress = UserAddress
        self.Order = Order
        self.OrderItem = OrderItem
        self.Product = Product
        self.ProductAnswer = ProductAnswer
        self.ProductOpinion = ProductOpinion
        self.ProductQuestion = ProductQuestion
        self.client = self.app.test_client()

        with self.app.app_context():
            product = Product(
                name="Produto de conta",
                description="Produto usado nos testes de conta.",
                price=Decimal("125.00"),
                stock=4,
                category="Hardware",
                image="test.png",
                active=True,
            )
            account = User(
                username="account-owner",
                email="owner@example.com",
                password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
            )
            other_account = User(
                username="account-other",
                email="other@example.com",
                password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
            )
            self.db.session.add_all([product, account, other_account])
            self.db.session.flush()

            address = UserAddress(
                user_id=account.id,
                recipient="Pessoa Proprietária",
                email=account.email,
                phone="+55 (11) 99999-9999",
                postal_code="01001000",
                street="Rua do Snapshot",
                number="123",
                complement="Apto 4",
                neighborhood="Centro",
                city="São Paulo",
                state="SP",
            )
            question = ProductQuestion(
                product_id=product.id,
                user_id=account.id,
                question="O produto é compatível?",
            )
            opinion = ProductOpinion(
                product_id=product.id,
                user_id=account.id,
                rating=5,
                opinion="Boa experiência.",
            )
            order = Order(
                user_id=account.id,
                subtotal=Decimal("125.00"),
                coupon_code="TESTE10",
                coupon_description="Cupom demonstrativo",
                coupon_discount=Decimal("12.50"),
                shipping_method="padrao",
                shipping_label="Padrão",
                shipping_estimate="4–6 dias",
                shipping_amount=Decimal("19.90"),
                payment_method="cartao",
                payment_method_label="Cartão de Crédito ou Débito",
                total=Decimal("132.40"),
                recipient="Pessoa do Snapshot",
                email="snapshot@example.com",
                phone="+55 (11) 98888-7777",
                postal_code="20040002",
                street="Avenida do Pedido",
                number="45",
                complement="Fundos",
                neighborhood="Centro",
                city="Rio de Janeiro",
                state="RJ",
            )
            order_item = OrderItem(
                product_id=product.id,
                product_name="Produto Snapshot",
                product_image="snapshot.png",
                unit_price=Decimal("125.00"),
                quantity=1,
                line_subtotal=Decimal("125.00"),
            )
            order.items.append(order_item)
            self.db.session.add_all([address, question, opinion, order])
            self.db.session.commit()

            self.account_id = account.id
            self.other_account_id = other_account.id
            self.product_id = product.id
            self.order_id = order.id
            self.order_item_id = order_item.id

    def tearDown(self):
        with self.app.app_context():
            self.db.session.remove()
            self.db.drop_all()
            self.db.engine.dispose()
        for config_patch in reversed(self.config_patches):
            config_patch.stop()

    def login(self, email="owner@example.com"):
        return self.client.post(
            "/login",
            data={"email": email, "password": "Passw0rd!"},
        )

    def test_account_menu_exposes_switch_remove_and_logout_actions(self):
        self.assertEqual(self.login().status_code, 302)

        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Trocar conta".encode(), response.data)
        self.assertIn("Remover conta".encode(), response.data)
        self.assertIn("Sair".encode(), response.data)
        self.assertIn(b'action="/conta/trocar"', response.data)
        self.assertIn(b'href="/conta/remover"', response.data)
        self.assertIn(b'action="/logout"', response.data)

    def test_switch_account_requires_login_and_preserves_cart_for_reauthentication(self):
        with self.client.session_transaction() as state:
            state["cart"] = {str(self.product_id): 2}
            state["checkout_address_id"] = 17
            state["checkout_shipping_method"] = "expressa"
        self.assertEqual(self.login().status_code, 302)

        switched = self.client.post("/conta/trocar")
        self.assertEqual(switched.status_code, 302)
        self.assertTrue(switched.headers["Location"].endswith("/login"))
        with self.client.session_transaction() as state:
            self.assertNotIn("_user_id", state)
            self.assertEqual(state["cart"], {str(self.product_id): 2})
            self.assertNotIn("checkout_address_id", state)
            self.assertNotIn("checkout_shipping_method", state)

        relogin = self.client.post(
            "/login",
            data={"email": "other@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(relogin.status_code, 302)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 2})
            self.assertEqual(state["_user_id"], str(self.other_account_id))

    def test_removal_requires_confirmation_and_password_and_preserves_order_snapshots(self):
        with self.client.session_transaction() as state:
            state["cart"] = {str(self.product_id): 1}
            state["checkout_coupon_id"] = 4
        self.assertEqual(self.login().status_code, 302)

        confirmation_page = self.client.get("/conta/remover")
        self.assertEqual(confirmation_page.status_code, 200)
        self.assertIn("snapshots de entrega e contato".encode(), confirmation_page.data)
        self.assertIn(b'name="csrf_token"', confirmation_page.data)

        invalid_phrase = self.client.post(
            "/conta/remover",
            data={"password": "Passw0rd!", "confirmation": "remover"},
        )
        self.assertEqual(invalid_phrase.status_code, 400)
        invalid_password = self.client.post(
            "/conta/remover",
            data={"password": "wrong-password", "confirmation": "REMOVER"},
        )
        self.assertEqual(invalid_password.status_code, 400)
        with self.app.app_context():
            self.assertEqual(
                self.db.session.get(self.User, self.account_id).email,
                "owner@example.com",
            )

        removed = self.client.post(
            "/conta/remover",
            data={"password": "Passw0rd!", "confirmation": "REMOVER"},
        )
        self.assertEqual(removed.status_code, 302)
        self.assertTrue(removed.headers["Location"].endswith("/login"))
        with self.client.session_transaction() as state:
            self.assertNotIn("_user_id", state)
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertNotIn("checkout_coupon_id", state)

        with self.app.app_context():
            account = self.db.session.get(self.User, self.account_id)
            self.assertTrue(account.username.startswith("removed-account-"))
            self.assertTrue(account.email.endswith("@example.invalid"))
            self.assertFalse(self.bcrypt.check_password_hash(account.password, "Passw0rd!"))
            self.assertEqual(account.role, "customer")
            self.assertEqual(self.UserAddress.query.filter_by(user_id=self.account_id).count(), 0)
            self.assertEqual(self.ProductQuestion.query.filter_by(user_id=self.account_id).count(), 0)
            self.assertEqual(self.ProductOpinion.query.filter_by(user_id=self.account_id).count(), 0)

            order = self.db.session.get(self.Order, self.order_id)
            self.assertEqual(order.user_id, self.account_id)
            self.assertEqual(order.recipient, "Pessoa do Snapshot")
            self.assertEqual(order.email, "snapshot@example.com")
            self.assertEqual(order.phone, "+55 (11) 98888-7777")
            self.assertEqual(order.street, "Avenida do Pedido")
            self.assertEqual(order.total, Decimal("132.40"))
            item = self.db.session.get(self.OrderItem, self.order_item_id)
            self.assertEqual(item.product_name, "Produto Snapshot")
            self.assertEqual(item.quantity, 1)
            self.assertEqual(item.unit_price, Decimal("125.00"))

    def test_account_management_routes_require_authentication(self):
        switch = self.client.post("/conta/trocar")
        remove = self.client.get("/conta/remover")
        self.assertEqual(switch.status_code, 302)
        self.assertEqual(remove.status_code, 302)
        self.assertIn("/login?next=", switch.headers["Location"])
        self.assertIn("/login?next=", remove.headers["Location"])


if __name__ == "__main__":
    unittest.main()
