import unittest
from datetime import datetime, timedelta, timezone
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
        from app.checkout.models import Coupon, UserAddress
        from app.extensions import bcrypt, db
        from app.orders.models import Order
        from app.products.models import Product

        self.db = db
        self.Order = Order
        self.Coupon = Coupon
        self.Product = Product
        self.UserAddress = UserAddress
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

    def test_coupon_dates_accept_naive_and_aware_utc_values(self):
        from app.checkout.services import coupon_problem

        now = datetime.now(timezone.utc)
        yesterday = now - timedelta(days=1)
        tomorrow = now + timedelta(days=1)
        coupon = self.Coupon(
            code="DATAS-UTC",
            description="Cupom para validar datas UTC.",
            discount_type="fixed",
            discount_value=Decimal("10.00"),
            minimum_subtotal=Decimal("0.00"),
            active=True,
        )

        for valid_from, expires_at in (
            (yesterday, tomorrow),
            (
                yesterday.replace(tzinfo=None),
                tomorrow.replace(tzinfo=None),
            ),
            (yesterday, tomorrow.replace(tzinfo=None)),
            (yesterday.replace(tzinfo=None), tomorrow),
        ):
            coupon.valid_from = valid_from
            coupon.expires_at = expires_at
            self.assertIsNone(coupon_problem(coupon, Decimal("100.00")))

        coupon.valid_from = tomorrow
        self.assertEqual(
            coupon_problem(coupon, Decimal("100.00")),
            "Esse cupom ainda não está válido.",
        )

        coupon.valid_from = yesterday.replace(tzinfo=None)
        coupon.expires_at = yesterday
        self.assertEqual(
            coupon_problem(coupon, Decimal("100.00")),
            "A validade desse cupom terminou.",
        )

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

    def test_phone_ddi_normalization_and_legacy_display(self):
        from app.checkout.services import format_phone, normalize_phone

        self.assertEqual(normalize_phone("11999999999"), "+5511999999999")
        self.assertEqual(
            normalize_phone("912 345 678", "+351"),
            "+351912345678",
        )
        self.assertEqual(
            normalize_phone("+351 912 345 678", "+55"),
            "+351912345678",
        )
        self.assertEqual(format_phone("11999999999"), "+55 (11) 99999-9999")
        self.assertEqual(format_phone("+351912345678"), "+351 912 345 678")
        with self.assertRaises(ValueError):
            normalize_phone("12345", "+55")

    def test_address_can_be_saved_over_json_with_international_phone(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)

        address_data = {
            "recipient": "Pessoa Teste",
            "email": "checkout@example.com",
            "phone_country_code": "+351",
            "phone": "912 345 678",
            "postal_code": "01001000",
            "street": "Rua Teste",
            "number": "10",
            "complement": "",
            "neighborhood": "Centro",
            "city": "São Paulo",
            "state": "SP",
        }
        response = self.client.post(
            "/finalizar-compra",
            data=address_data,
            headers=self.ajax_headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        self.assertIn("+351 912 345 678", response.get_json()["address_summary_html"])
        self.assertEqual(response.get_json()["selected_shipping_id"], "")
        with self.client.session_transaction() as state:
            saved_address_id = state["checkout_address_id"]

        with self.app.app_context():
            saved_address = self.db.session.get(self.UserAddress, saved_address_id)
            self.assertEqual(saved_address.phone, "+351912345678")

        checkout_page = self.client.get("/finalizar-compra")
        self.assertEqual(checkout_page.status_code, 200)
        self.assertIn(b'id="checkoutAddressFeedback" role="status" aria-live="polite" hidden', checkout_page.data)
        self.assertIn(b'id="checkoutShippingFeedback"', checkout_page.data)
        self.assertIn(b'aria-live="polite"', checkout_page.data)
        self.assertIn(
            b'<option selected value="+351">Portugal (+351)</option>',
            checkout_page.data,
        )
        self.assertIn(b'value="912345678"', checkout_page.data)
        self.assertIn(b'id="checkoutDeliveryPayment"', checkout_page.data)

        shipping_data = dict(address_data)
        shipping_data["shipping_method"] = "padrao"
        shipping = self.client.post(
            "/finalizar-compra/frete",
            data=shipping_data,
            headers=self.ajax_headers,
        )
        self.assertEqual(shipping.status_code, 200)
        self.assertTrue(shipping.get_json()["success"])
        self.assertIn("+351 912 345 678", shipping.get_json()["address_summary_html"])

        payment = self.client.post(
            "/finalizar-compra/pagamento",
            data={"payment_method": "pix"},
            headers=self.ajax_headers,
        )
        self.assertTrue(payment.get_json()["success"])
        changed_address = dict(address_data)
        changed_address["street"] = "Rua Nova"
        changed = self.client.post(
            "/finalizar-compra",
            data=changed_address,
            headers=self.ajax_headers,
        )
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.get_json()["selected_shipping_id"], "")
        self.assertFalse(changed.get_json()["payment_enabled"])
        self.assertEqual(changed.get_json()["selected_payment_id"], "pix")
        self.assertIn("Rua Nova", changed.get_json()["address_summary_html"])
        self.assertIn("Rua Nova", changed.get_json()["address_choices_html"])

    def test_invalid_phone_returns_json_errors_without_saving_address(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)

        response = self.client.post(
            "/finalizar-compra",
            data={
                "recipient": "Pessoa Teste",
                "email": "checkout@example.com",
                "phone_country_code": "+55",
                "phone": "12345",
                "postal_code": "01001000",
                "street": "Rua Teste",
                "number": "10",
                "complement": "",
                "neighborhood": "Centro",
                "city": "São Paulo",
                "state": "SP",
            },
            headers=self.ajax_headers,
        )
        self.assertEqual(response.status_code, 422)
        self.assertFalse(response.get_json()["success"])
        self.assertIn("phone", response.get_json()["errors"])
        with self.app.app_context():
            self.assertEqual(self.UserAddress.query.count(), 1)
        with self.client.session_transaction() as state:
            self.assertNotIn("checkout_address_id", state)

    def test_address_traditional_post_preserves_default_brazilian_ddi(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)

        response = self.client.post(
            "/finalizar-compra",
            data={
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
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/finalizar-compra")
        with self.client.session_transaction() as state:
            address_id = state["checkout_address_id"]
        with self.app.app_context():
            saved_address = self.db.session.get(self.UserAddress, address_id)
            self.assertEqual(saved_address.phone, "+5511999999999")

    def test_demo_checkout_creates_order_and_preserves_snapshots(self):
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
        self.assertIn("Cartão de Crédito ou Débito".encode(), checkout_page.data)
        self.assertNotIn("Cartão de débito".encode(), checkout_page.data)
        self.assertNotIn("Cartão de crédito".encode(), checkout_page.data)

        payment = self.client.post(
            "/finalizar-compra/pagamento",
            data={"payment_method": "cartao"},
            headers=self.ajax_headers,
        )
        self.assertEqual(payment.status_code, 200)
        self.assertTrue(payment.get_json()["success"])
        self.assertIn(
            "Cartão de Crédito ou Débito",
            payment.get_json()["coupon_summary_html"],
        )
        with self.client.session_transaction() as state:
            self.assertEqual(state.get("checkout_payment_method"), "cartao")

        legacy_debit_payment = self.client.post(
            "/finalizar-compra/pagamento",
            data={"payment_method": "debito"},
            headers=self.ajax_headers,
        )
        self.assertEqual(legacy_debit_payment.status_code, 200)
        self.assertTrue(legacy_debit_payment.get_json()["success"])
        self.assertIn(
            "Cartão de Crédito ou Débito",
            legacy_debit_payment.get_json()["coupon_summary_html"],
        )
        with self.client.session_transaction() as state:
            self.assertEqual(state.get("checkout_payment_method"), "cartao")

        completed = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(completed.status_code, 302)
        self.assertEqual(completed.headers["Location"], "/conta/compras")

        with self.app.app_context():
            order = self.Order.query.one()
            order_id = order.id
            self.assertEqual(order.user_id, self.user_id)
            self.assertEqual(order.phone, "+5511999999999")
            self.assertEqual(order.status, "demonstrativo")
            self.assertEqual(order.subtotal, Decimal("250.00"))
            self.assertEqual(order.coupon_code, "TESTE10")
            self.assertEqual(order.coupon_discount, Decimal("25.00"))
            self.assertEqual(order.shipping_method, "padrao")
            self.assertEqual(order.shipping_amount, Decimal("19.90"))
            self.assertEqual(order.payment_method, "cartao")
            self.assertEqual(order.total, Decimal("244.90"))
            self.assertEqual(order.city, "São Paulo")
            self.assertEqual(len(order.items), 1)

            order_item = order.items[0]
            self.assertEqual(order_item.product_name, "Produto de teste")
            self.assertEqual(order_item.unit_price, Decimal("250.00"))
            self.assertEqual(order_item.quantity, 1)
            self.assertEqual(order_item.line_subtotal, Decimal("250.00"))
            self.assertEqual(order_item.product_id, self.product_id)

            product = self.db.session.get(self.Product, self.product_id)
            product.name = "Nome atualizado"
            product.price = Decimal("999.00")
            address = self.db.session.get(self.UserAddress, self.address_id)
            address.city = "Rio de Janeiro"
            self.db.session.commit()

            self.db.session.delete(product)
            self.db.session.commit()
            self.db.session.expire_all()

            saved_order = self.db.session.get(self.Order, order_id)
            saved_item = saved_order.items[0]
            self.assertEqual(saved_order.city, "São Paulo")
            self.assertEqual(saved_item.product_name, "Produto de teste")
            self.assertEqual(saved_item.unit_price, Decimal("250.00"))
            self.assertIsNone(saved_item.product_id)

        with self.client.session_transaction() as state:
            self.assertNotIn("cart", state)
            self.assertNotIn("checkout_address_id", state)
            self.assertNotIn("checkout_coupon_id", state)
            self.assertNotIn("checkout_shipping_method", state)
            self.assertNotIn("checkout_payment_method", state)
            self.assertIn("_user_id", state)

        purchases = self.client.get("/conta/compras")
        self.assertEqual(purchases.status_code, 200)
        self.assertIn(f"Pedido #{order_id}".encode(), purchases.data)
        self.assertIn(b"+55 (11) 99999-9999", purchases.data)
        self.assertIn("Nenhuma cobrança ou envio real".encode(), purchases.data)

        receipt = self.client.get(f"/conta/pedidos/{order_id}")
        self.assertEqual(receipt.status_code, 200)
        self.assertIn("Produto de teste".encode(), receipt.data)
        self.assertIn(
            "Página do produto indisponível".encode(),
            receipt.data,
        )
        self.assertNotIn(
            f'href="/produto/{self.product_id}?order_id={order_id}"'.encode(),
            receipt.data,
        )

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
        self.assertIn("Cartão de Crédito ou Débito", result["cart_content_html"])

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

    def test_account_menu_links_feedback_pages_and_logout_preserves_cart(self):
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
        self.assertNotIn("Adicionar conta".encode(), cart_page.data)
        for label in (
            "Compras",
            "Histórico",
            "Perguntas",
            "Opiniões",
            "Trocar conta",
            "Remover conta",
            "Sair",
        ):
            self.assertIn(label.encode(), cart_page.data)
        self.assertNotIn("Em breve".encode(), cart_page.data)
        self.assertIn(b'href="/conta/compras"', cart_page.data)
        self.assertIn(b'href="/conta/historico"', cart_page.data)
        self.assertIn(b'href="/conta/perguntas"', cart_page.data)
        self.assertIn(b'href="/conta/opinioes"', cart_page.data)
        self.assertIn(b'action="/conta/trocar"', cart_page.data)
        self.assertIn(b'href="/conta/remover"', cart_page.data)
        self.assertNotIn(b'account-menu-unavailable" aria-disabled="true"', cart_page.data)

        for path in ("/", f"/produto/{self.product_id}"):
            page = self.client.get(path)
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"account-menu", page.data)

        logout = self.client.post("/logout")
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(logout.headers["Location"], "/")

        with self.client.session_transaction() as state:
            self.assertNotIn("_user_id", state)
            self.assertEqual(state["cart"], {str(self.product_id): 1})

        self.assertEqual(self.client.get("/").status_code, 200)

    def test_account_can_add_a_saved_address(self):
        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)

        add_page = self.client.get("/conta/enderecos/novo")
        self.assertEqual(add_page.status_code, 200)
        response = self.client.post(
            "/conta/enderecos/novo",
            data={
                "recipient": "Novo Destinatário",
                "email": "checkout@example.com",
                "phone_country_code": "+55",
                "phone": "11977776666",
                "postal_code": "20040002",
                "street": "Rua Nova",
                "number": "45",
                "complement": "",
                "neighborhood": "Centro",
                "city": "Rio de Janeiro",
                "state": "RJ",
            },
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            saved_address = self.UserAddress.query.filter_by(
                user_id=self.user_id,
                street="Rua Nova",
            ).one()
            self.assertEqual(saved_address.phone, "+5511977776666")
        self.assertEqual(self.client.get("/conta/enderecos").status_code, 200)

    def test_saved_addresses_are_private_and_can_be_selected_for_checkout(self):
        from app.auth.models import User

        with self.app.app_context():
            other_user = User(
                username="address-owner",
                email="address-owner@example.com",
                password="unused-test-password",
            )
            own_address = self.UserAddress(
                user_id=self.user_id,
                recipient="Outra Pessoa",
                email="checkout@example.com",
                phone="+5511988887777",
                postal_code="20040002",
                street="Rua do Segundo Endereço",
                number="20",
                complement=None,
                neighborhood="Centro",
                city="Rio de Janeiro",
                state="RJ",
            )
            self.db.session.add_all([other_user, own_address])
            self.db.session.flush()
            foreign_address = self.UserAddress(
                user_id=other_user.id,
                recipient="Endereço Privado",
                email=other_user.email,
                phone="+5511977776666",
                postal_code="30130000",
                street="Rua Privada",
                number="30",
                complement=None,
                neighborhood="Centro",
                city="Belo Horizonte",
                state="MG",
            )
            self.db.session.add(foreign_address)
            self.db.session.commit()
            own_address_id = own_address.id
            foreign_address_id = foreign_address.id

        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)

        address_book = self.client.get("/conta/enderecos")
        self.assertEqual(address_book.status_code, 200)
        self.assertIn(b"Rua do Segundo Endere", address_book.data)
        self.assertNotIn(b"Rua Privada", address_book.data)
        self.assertEqual(
            self.client.get(
                f"/conta/enderecos/{own_address_id}/editar"
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                f"/conta/enderecos/{foreign_address_id}/editar"
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/conta/enderecos/{foreign_address_id}/excluir"
            ).status_code,
            404,
        )

        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
        foreign_selection = self.client.post(
            f"/finalizar-compra/endereco/{foreign_address_id}"
        )
        self.assertEqual(foreign_selection.status_code, 404)
        with self.client.session_transaction() as state:
            self.assertEqual(state["checkout_address_id"], self.address_id)
            self.assertEqual(state["checkout_shipping_method"], "padrao")

        selected = self.client.post(f"/finalizar-compra/endereco/{own_address_id}")
        self.assertEqual(selected.status_code, 302)
        with self.client.session_transaction() as state:
            self.assertEqual(state["checkout_address_id"], own_address_id)
            self.assertNotIn("checkout_shipping_method", state)

        checkout_page = self.client.get("/finalizar-compra")
        self.assertEqual(checkout_page.status_code, 200)
        self.assertIn(b"Rua do Segundo Endere", checkout_page.data)
        self.assertIn(b"Usar um endere", checkout_page.data)

        with self.client.session_transaction() as state:
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "pix"
        deleted = self.client.post(
            f"/conta/enderecos/{own_address_id}/excluir"
        )
        self.assertEqual(deleted.status_code, 302)
        with self.client.session_transaction() as state:
            self.assertNotIn("checkout_address_id", state)
            self.assertNotIn("checkout_shipping_method", state)
            self.assertNotIn("checkout_payment_method", state)

    def test_editing_and_deleting_address_preserves_order_address_snapshot(self):
        from app.orders.services import create_demo_order

        with self.app.app_context():
            order = create_demo_order(
                user_id=self.user_id,
                raw_cart={str(self.product_id): 1},
                address_id=self.address_id,
                shipping_method_id="padrao",
                payment_method_id="pix",
                coupon_id=None,
            )
            order_id = order.id

        login = self.client.post(
            "/login",
            data={"email": "checkout@example.com", "password": "Passw0rd!"},
        )
        self.assertEqual(login.status_code, 302)
        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"

        edited = self.client.post(
            f"/conta/enderecos/{self.address_id}/editar",
            data={
                "recipient": "Nome Atualizado",
                "email": "checkout@example.com",
                "phone_country_code": "+55",
                "phone": "11888887777",
                "postal_code": "20040002",
                "street": "Rua Atualizada",
                "number": "99",
                "complement": "Casa 2",
                "neighborhood": "Bairro Novo",
                "city": "Rio de Janeiro",
                "state": "RJ",
            },
        )
        self.assertEqual(edited.status_code, 302)
        with self.app.app_context():
            address = self.db.session.get(self.UserAddress, self.address_id)
            order = self.db.session.get(self.Order, order_id)
            self.assertEqual(address.city, "Rio de Janeiro")
            self.assertEqual(order.recipient, "Pessoa Teste")
            self.assertEqual(order.street, "Rua Teste")
            self.assertEqual(order.city, "São Paulo")
            self.assertEqual(order.state, "SP")
            self.assertEqual(order.postal_code, "01001000")

        with self.client.session_transaction() as state:
            self.assertNotIn("checkout_shipping_method", state)
        deleted = self.client.post(
            f"/conta/enderecos/{self.address_id}/excluir"
        )
        self.assertEqual(deleted.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(self.db.session.get(self.UserAddress, self.address_id))
            order = self.db.session.get(self.Order, order_id)
            self.assertEqual(order.street, "Rua Teste")
            self.assertEqual(order.city, "São Paulo")
            self.assertEqual(len(order.items), 1)

    def test_order_pages_require_login(self):
        for path in (
            "/finalizar-compra",
            "/conta/compras",
            "/conta/historico",
            "/conta/pedidos/1",
            "/conta/enderecos",
            "/conta/enderecos/novo",
        ):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login?next=", response.headers["Location"])

    def test_order_queries_only_return_the_authenticated_users_orders(self):
        from app.auth.models import User
        from app.checkout.models import UserAddress
        from app.orders.services import create_demo_order

        with self.app.app_context():
            other_user = User(
                username="other-account",
                email="other@example.com",
                password="unused-test-password",
            )
            self.db.session.add(other_user)
            self.db.session.flush()
            other_address = UserAddress(
                user_id=other_user.id,
                recipient="Outra Pessoa",
                email=other_user.email,
                phone="11988887777",
                postal_code="20040002",
                street="Rua de Outro",
                number="20",
                complement=None,
                neighborhood="Centro",
                city="Rio de Janeiro",
                state="RJ",
            )
            self.db.session.add(other_address)
            self.db.session.commit()

            own_order = create_demo_order(
                user_id=self.user_id,
                raw_cart={str(self.product_id): 1},
                address_id=self.address_id,
                shipping_method_id="padrao",
                payment_method_id="pix",
                coupon_id=None,
            )
            other_order = create_demo_order(
                user_id=other_user.id,
                raw_cart={str(self.product_id): 1},
                address_id=other_address.id,
                shipping_method_id="padrao",
                payment_method_id="pix",
                coupon_id=None,
            )
            own_order_id = own_order.id
            other_order_id = other_order.id

        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        for path in ("/conta/compras", "/conta/historico"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn(f"Pedido #{own_order_id}".encode(), response.data)
            self.assertNotIn(f"Pedido #{other_order_id}".encode(), response.data)

    def test_purchases_shows_five_latest_and_history_shows_all_orders(self):
        from app.orders.services import create_demo_order

        order_ids = []
        with self.app.app_context():
            for _ in range(6):
                order = create_demo_order(
                    user_id=self.user_id,
                    raw_cart={str(self.product_id): 1},
                    address_id=self.address_id,
                    shipping_method_id="padrao",
                    payment_method_id="pix",
                    coupon_id=None,
                )
                order_ids.append(order.id)

        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        purchases = self.client.get("/conta/compras")
        self.assertEqual(purchases.status_code, 200)
        self.assertEqual(purchases.data.count(b'class="order-card"'), 5)
        self.assertNotIn(f"Pedido #{order_ids[0]}".encode(), purchases.data)
        self.assertIn(f"Pedido #{order_ids[-1]}".encode(), purchases.data)

        history = self.client.get("/conta/historico")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data.count(b'class="order-card"'), 6)
        for order_id in order_ids:
            self.assertIn(f"Pedido #{order_id}".encode(), history.data)

    def test_order_receipt_shows_snapshots_and_rejects_another_users_order(self):
        from app.auth.models import User
        from app.checkout.models import Coupon, UserAddress
        from app.orders.services import create_demo_order
        from app.extensions import bcrypt

        with self.app.app_context():
            coupon = Coupon(
                code="RECIBO10",
                description="Desconto demonstrativo para este comprovante.",
                discount_type="fixed",
                discount_value=Decimal("10.00"),
                minimum_subtotal=Decimal("0.00"),
                active=True,
            )
            other_user = User(
                username="receipt-other",
                email="receipt-other@example.com",
                password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
            )
            self.db.session.add_all([coupon, other_user])
            self.db.session.flush()
            other_address = UserAddress(
                user_id=other_user.id,
                recipient="Outra Pessoa",
                email=other_user.email,
                phone="11988887777",
                postal_code="20040002",
                street="Rua de Outro",
                number="20",
                complement=None,
                neighborhood="Centro",
                city="Rio de Janeiro",
                state="RJ",
            )
            self.db.session.add(other_address)
            self.db.session.commit()

            own_order = create_demo_order(
                user_id=self.user_id,
                raw_cart={str(self.product_id): 2},
                address_id=self.address_id,
                shipping_method_id="padrao",
                payment_method_id="pix",
                coupon_id=coupon.id,
            )
            other_order = create_demo_order(
                user_id=other_user.id,
                raw_cart={str(self.product_id): 1},
                address_id=other_address.id,
                shipping_method_id="padrao",
                payment_method_id="pix",
                coupon_id=None,
            )
            own_order_id = own_order.id
            other_order_id = other_order.id
            shipping_label = own_order.shipping_label
            shipping_estimate = own_order.shipping_estimate
            payment_label = own_order.payment_method_label

            product = self.db.session.get(self.Product, self.product_id)
            product.name = "Produto com nome alterado"
            product.price = Decimal("999.00")
            address = self.db.session.get(self.UserAddress, self.address_id)
            address.street = "Rua atualizada"
            address.city = "Campinas"
            self.db.session.commit()

        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        for path in ("/conta/compras", "/conta/historico"):
            listing = self.client.get(path)
            self.assertEqual(listing.status_code, 200)
            self.assertIn(
                f'href="/conta/pedidos/{own_order_id}"'.encode(),
                listing.data,
            )

        receipt = self.client.get(f"/conta/pedidos/{own_order_id}")
        self.assertEqual(receipt.status_code, 200)
        for expected in (
            f"Pedido #{own_order_id}",
            "Produto de teste",
            "2 × R$ 250,00",
            "R$ 500,00",
            "RECIBO10",
            "Desconto demonstrativo para este comprovante.",
            "R$ 10,00",
            "R$ 19,90",
            "R$ 509,90",
            shipping_label,
            shipping_estimate,
            payment_label,
            "Pessoa Teste",
            "Rua Teste",
            "São Paulo",
            "Status: Demonstrativo",
            "Não houve cobrança",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected.encode(), receipt.data)
        for account_path in (
            "/conta/compras",
            "/conta/historico",
            "/conta/enderecos",
            "/conta/perguntas",
            "/conta/opinioes",
        ):
            with self.subTest(account_path=account_path):
                self.assertIn(f'href="{account_path}"'.encode(), receipt.data)
        self.assertIn(
            f'href="/produto/{self.product_id}?order_id={own_order_id}"'.encode(),
            receipt.data,
        )
        self.assertNotIn(b"Produto com nome alterado", receipt.data)
        self.assertNotIn(b"Rua atualizada", receipt.data)
        self.assertNotIn(b"Campinas", receipt.data)
        self.assertEqual(
            self.client.get(f"/conta/pedidos/{other_order_id}").status_code,
            404,
        )

        product_page = self.client.get(
            f"/produto/{self.product_id}?order_id={own_order_id}"
        )
        self.assertEqual(product_page.status_code, 200)
        self.assertIn(
            f'href="/conta/pedidos/{own_order_id}"'.encode(),
            product_page.data,
        )

        another_users_context = self.client.get(
            f"/produto/{self.product_id}?order_id={other_order_id}"
        )
        self.assertEqual(another_users_context.status_code, 200)
        self.assertNotIn(
            f'href="/conta/pedidos/{other_order_id}"'.encode(),
            another_users_context.data,
        )

        with self.app.app_context():
            product = self.db.session.get(self.Product, self.product_id)
            product.active = False
            self.db.session.commit()

        inactive_product_receipt = self.client.get(
            f"/conta/pedidos/{own_order_id}"
        )
        self.assertIn(
            "Página do produto indisponível".encode(),
            inactive_product_receipt.data,
        )
        self.assertNotIn(
            f'href="/produto/{self.product_id}?order_id={own_order_id}"'.encode(),
            inactive_product_receipt.data,
        )

    def test_invalid_stock_or_payment_does_not_create_order_or_clear_cart(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        with self.app.app_context():
            product = self.db.session.get(self.Product, self.product_id)
            product.stock = 0
            self.db.session.commit()

        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "cartao"

        response = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertEqual(self.Order.query.count(), 0)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertEqual(state["checkout_address_id"], self.address_id)
            self.assertEqual(state["checkout_shipping_method"], "padrao")
            self.assertEqual(state["checkout_payment_method"], "cartao")

        with self.app.app_context():
            product = self.db.session.get(
                __import__("app.products.models", fromlist=["Product"]).Product,
                self.product_id,
            )
            product.stock = 5
            self.db.session.commit()

        with self.client.session_transaction() as state:
            state["checkout_payment_method"] = None

        response = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertEqual(self.Order.query.count(), 0)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertEqual(state["checkout_shipping_method"], "padrao")

    def test_invalid_coupon_is_rejected_when_order_is_finalized(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)
        with self.app.app_context():
            coupon_id = self.Coupon.query.filter_by(code="TESTE10").first().id
        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "pix"
            state["checkout_coupon_id"] = coupon_id

        with self.app.app_context():
            coupon = self.db.session.get(self.Coupon, coupon_id)
            coupon.active = False
            self.db.session.commit()

        response = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertEqual(self.Order.query.count(), 0)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertEqual(state["checkout_coupon_id"], coupon_id)

    def test_product_color_swatch_valid_and_invalid_values(self):
        detail = self.client.get(f"/produto/{self.product_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b'name="color"', detail.data)
        self.assertIn(b"Preto Grafite", detail.data)

        # Cor válida é salva em cart_colors sem alterar o formato de session["cart"].
        valid_add = self.client.post(
            f"/carrinho/adicionar/{self.product_id}",
            data={"quantity": "1", "color": "azul-marinho"},
            headers=self.ajax_headers,
        )
        self.assertEqual(valid_add.status_code, 200)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertEqual(
                state["cart_colors"],
                {str(self.product_id): "azul-marinho"},
            )

        cart_page = self.client.get("/carrinho")
        self.assertEqual(cart_page.status_code, 200)
        self.assertIn("Azul-Marinho".encode(), cart_page.data)

        # Cor fora da lista branca não sobrescreve a seleção válida.
        invalid_add = self.client.post(
            f"/carrinho/adicionar/{self.product_id}",
            data={"quantity": "1", "color": "neon-invalido"},
            headers=self.ajax_headers,
        )
        self.assertEqual(invalid_add.status_code, 200)
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 2})
            self.assertEqual(
                state["cart_colors"],
                {str(self.product_id): "azul-marinho"},
            )

        # Remover item limpa também a cor associada.
        self.client.post(f"/carrinho/remover/{self.product_id}")
        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {})
            self.assertNotIn("cart_colors", state)

    def test_cart_colors_are_preserved_through_login_and_cleared_on_order_completion(self):
        self.client.post(
            f"/carrinho/adicionar/{self.product_id}",
            data={"quantity": "1", "color": "branco-gelo"},
            headers=self.ajax_headers,
        )

        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)

        with self.client.session_transaction() as state:
            self.assertEqual(state["cart"], {str(self.product_id): 1})
            self.assertEqual(
                state["cart_colors"],
                {str(self.product_id): "branco-gelo"},
            )
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "pix"

        complete = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(complete.status_code, 302)
        with self.app.app_context():
            self.assertEqual(self.Order.query.count(), 1)
        with self.client.session_transaction() as state:
            self.assertNotIn("cart", state)
            self.assertNotIn("cart_colors", state)

    def test_order_receipt_displays_simulated_delivery_timeline(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)
        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "pix"

        complete = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(complete.status_code, 302)
        with self.app.app_context():
            order_id = self.Order.query.order_by(self.Order.id.desc()).first().id

        receipt = self.client.get(f"/conta/pedidos/{order_id}")
        self.assertEqual(receipt.status_code, 200)
        body = receipt.data.decode("utf-8")
        self.assertIn("Status: Demonstrativo", body)
        self.assertIn("Simulação demonstrativa", body)
        self.assertIn("não há código de rastreio, transportadora, envio ou entrega real", body)
        self.assertIn('aria-current="step"', body)
        for label in (
            "Pedido confirmado",
            "Separado / enviado",
            "Em trânsito",
            "Saiu para entrega",
            "Entregue",
        ):
            self.assertIn(label, body)

    def test_order_receipt_renders_confirmation_banner_and_finish_action(self):
        self.set_cart(self.product_id)
        login = self.client.post(
            "/login",
            data={
                "email": "checkout@example.com",
                "password": "Passw0rd!",
            },
        )
        self.assertEqual(login.status_code, 302)
        with self.client.session_transaction() as state:
            state["checkout_address_id"] = self.address_id
            state["checkout_shipping_method"] = "padrao"
            state["checkout_payment_method"] = "pix"

        complete = self.client.post("/finalizar-compra/concluir")
        self.assertEqual(complete.status_code, 302)
        self.assertEqual(complete.headers["Location"], "/conta/compras")

        with self.app.app_context():
            order_id = self.Order.query.order_by(self.Order.id.desc()).first().id

        receipt = self.client.get(f"/conta/pedidos/{order_id}")
        self.assertEqual(receipt.status_code, 200)
        body = receipt.data.decode("utf-8")
        self.assertIn('class="order-confirmation-banner"', body)
        self.assertIn("Pedido demonstrativo registrado", body)
        self.assertIn("Nenhuma cobrança, envio ou entrega real foi realizada.", body)
        self.assertIn('class="order-receipt-slot"', body)
        self.assertIn('class="order-finish-button" href="/"', body)
        self.assertIn(">Concluir</a>", body)


if __name__ == "__main__":
    unittest.main()
