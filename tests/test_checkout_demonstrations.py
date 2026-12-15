import unittest
from decimal import Decimal
from unittest.mock import patch

from config import Config


class CheckoutDemonstrationTests(unittest.TestCase):
    def setUp(self):
        self.config_patches = [
            patch.object(Config, "SQLALCHEMY_DATABASE_URI", "sqlite://"),
            patch.object(Config, "SECRET_KEY", "checkout-test-secret"),
            patch.object(Config, "WTF_CSRF_ENABLED", False, create=True),
        ]
        for config_patch in self.config_patches:
            config_patch.start()

        from app import create_app
        from app.auth.models import User
        from app.checkout.models import UserAddress
        from app.extensions import bcrypt, db
        from app.products.models import Product

        self.db = db
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

        with self.app.app_context():
            product = Product(
                name="Produto de teste",
                description="Produto usado nos testes de checkout.",
                price=Decimal("250.00"),
                stock=5,
                category="Hardware",
                image="test.png",
                active=True,
            )
            lower_price_product = Product(
                name="Produto abaixo do mínimo",
                description="Produto para validar o valor mínimo do cupom.",
                price=Decimal("100.00"),
                stock=5,
                category="Hardware",
                image="test.png",
                active=True,
            )
            user = User(
                username="checkout-test",
                email="checkout@example.com",
                password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
            )
            self.db.session.add_all([product, lower_price_product, user])
            self.db.session.flush()

            address = UserAddress(
                user_id=user.id,
                recipient="Pessoa Teste",
                email=user.email,
                phone="11999999999",
                postal_code="01001000",
                street="Rua Teste",
                number="10",
                complement=None,
                neighborhood="Centro",
                city="São Paulo",
                state="SP",
            )
            self.db.session.add(address)
            self.db.session.commit()

            self.product_id = product.id
            self.lower_price_product_id = lower_price_product.id
            self.user_id = user.id
            self.address_id = address.id

        self.ajax_headers = {
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "application/json",
        }

    def tearDown(self):
        with self.app.app_context():
            self.db.session.remove()
            self.db.drop_all()
            self.db.engine.dispose()
        for config_patch in reversed(self.config_patches):
            config_patch.stop()

    def set_cart(self, product_id):
        with self.client.session_transaction() as state:
            state["cart"] = {str(product_id): 1}

    def test_guest_can_apply_coupon_and_see_updated_cart_total(self):
        self.set_cart(self.product_id)

        cart_page = self.client.get("/carrinho")
        self.assertEqual(cart_page.status_code, 200)
        self.assertIn(b'id="couponPanel"', cart_page.data)

        response = self.client.post(
            "/finalizar-compra/cupom",
            data={"coupon_code": "TESTE10", "return_to": "cart"},
            headers=self.ajax_headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertIn("R$ 25,00", response.get_json()["coupon_summary_html"])
        self.assertIn(
            "R$ 225,00",
            response.get_json()["coupon_summary_html"],
        )

        cart_page = self.client.get("/carrinho")
        self.assertIn(b"TESTE10 aplicado", cart_page.data)
        self.assertIn(b"R$ 225,00", cart_page.data)

    def test_test20_minimum_and_guest_coupon_removal(self):
        self.set_cart(self.lower_price_product_id)

        response = self.client.post(
            "/finalizar-compra/cupom",
            data={"coupon_code": "TESTE20", "return_to": "cart"},
            headers=self.ajax_headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["success"])
        self.assertIn("mínimo", response.get_json()["coupon_panel_html"].lower())
        with self.client.session_transaction() as state:
            self.assertNotIn("checkout_coupon_id", state)

        self.set_cart(self.product_id)
        response = self.client.post(
            "/finalizar-compra/cupom",
            data={"coupon_code": "TESTE20", "return_to": "cart"},
            headers=self.ajax_headers,
        )
        self.assertTrue(response.get_json()["success"])
        self.assertIn("R$ 230,00", response.get_json()["coupon_summary_html"])

        response = self.client.post(
            "/finalizar-compra/cupom/remover",
            data={"return_to": "cart"},
            headers=self.ajax_headers,
        )
        self.assertTrue(response.get_json()["success"])
        with self.client.session_transaction() as state:
            self.assertNotIn("checkout_coupon_id", state)

    def test_demo_payment_is_saved_after_shipping_without_creating_order(self):
        self.set_cart(self.product_id)
        self.client.post(
            "/finalizar-compra/cupom",
            data={"coupon_code": "TESTE10", "return_to": "cart"},
            headers=self.ajax_headers,
        )

        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
                "next": "/finalizar-compra",
            },
        )
        self.assertEqual(login.status_code, 302)
        with self.client.session_transaction() as state:
            self.assertIn("checkout_coupon_id", state)
            state["checkout_address_id"] = self.address_id

        address_data = {
            "recipient": "Pessoa Teste",
            "email": "checkout@example.com",
            "phone": "11999999999",
            "postal_code": "01001000",
            "street": "Rua Teste",
            "number": "10",
            "complement": "",
            "neighborhood": "Centro",
            "city": "São Paulo",
            "state": "SP",
            "shipping_method": "padrao",
        }
        shipping = self.client.post(
            "/finalizar-compra/frete",
            data=address_data,
            headers=self.ajax_headers,
        )
        self.assertEqual(shipping.status_code, 200)
        self.assertTrue(shipping.get_json()["success"])
        self.assertIn("R$ 244,90", shipping.get_json()["coupon_summary_html"])

        checkout_page = self.client.get("/finalizar-compra")
        self.assertEqual(checkout_page.status_code, 200)
        self.assertIn(b'id="checkoutPaymentForm"', checkout_page.data)
        self.assertIn(b"account-menu", checkout_page.data)

        payment = self.client.post(
            "/finalizar-compra/pagamento",
            data={"payment_method": "cartao"},
            headers=self.ajax_headers,
        )
        self.assertEqual(payment.status_code, 200)
        self.assertTrue(payment.get_json()["success"])
        self.assertIn(
            "Cartão de crédito",
            payment.get_json()["coupon_summary_html"],
        )
        with self.client.session_transaction() as state:
            self.assertEqual(state.get("checkout_payment_method"), "cartao")

    def test_ajax_quantity_update_clamps_stock_and_recalculates_coupon_shipping(self):
        self.set_cart(self.product_id)
        coupon = self.client.post(
            "/finalizar-compra/cupom",
            data={"coupon_code": "TESTE20", "return_to": "cart"},
            headers=self.ajax_headers,
        )
        self.assertTrue(coupon.get_json()["success"])

        with self.client.session_transaction() as state:
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "cartao"

        response = self.client.post(
            f"/carrinho/atualizar/{self.product_id}",
            data={"quantity": "99"},
            headers=self.ajax_headers,
        )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result["success"])
        self.assertEqual(result["cart_count"], 5)
        self.assertIn('value="5"', result["cart_content_html"])
        self.assertIn("R$ 1250,00", result["cart_content_html"])
        self.assertIn("R$ 20,00", result["cart_content_html"])
        self.assertIn("R$ 19,90", result["cart_content_html"])
        self.assertIn("R$ 1249,90", result["cart_content_html"])
        self.assertIn("Cartão de crédito", result["cart_content_html"])

        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 5})
            self.assertEqual(state["checkout_shipping_method"], "padrao")
            self.assertEqual(state["checkout_payment_method"], "cartao")

        invalid_quantity = self.client.post(
            f"/carrinho/atualizar/{self.product_id}",
            data={"quantity": "0"},
            headers=self.ajax_headers,
        )
        self.assertEqual(invalid_quantity.status_code, 422)
        self.assertFalse(invalid_quantity.get_json()["success"])

    def test_account_menu_can_switch_to_existing_login_flow_and_preserve_cart(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        cart_page = self.client.get("/carrinho")
        self.assertIn(b"checkout-test", cart_page.data)
        self.assertIn(b"checkout@example.com", cart_page.data)
        self.assertIn("Adicionar conta".encode(), cart_page.data)

        for path in ("/", f"/produto/{self.product_id}"):
            page = self.client.get(path)
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"account-menu", page.data)

        switch_account = self.client.post(
            "/logout",
            data={"next": "/login"},
        )
        self.assertEqual(switch_account.status_code, 302)
        self.assertEqual(switch_account.headers["Location"], "/login")

        with self.client.session_transaction() as state:
            self.assertNotIn("_user_id", state)
            self.assertEqual(state["cart"], {str(self.product_id): 1})

        self.assertEqual(self.client.get("/login").status_code, 200)


if __name__ == "__main__":
    unittest.main()
