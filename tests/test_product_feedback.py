import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from config import Config


class ProductFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.config_patches = [
            patch.object(Config, "SQLALCHEMY_DATABASE_URI", "sqlite://"),
            patch.object(Config, "SECRET_KEY", "feedback-test-secret"),
            patch.object(Config, "WTF_CSRF_ENABLED", False, create=True),
        ]
        for config_patch in self.config_patches:
            config_patch.start()

        from app import create_app
        from app.auth.models import User
        from app.extensions import bcrypt, db
        from app.products.models import Product, ProductAnswer, ProductOpinion, ProductQuestion

        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.db = db
        self.User = User
        self.Product = Product
        self.ProductAnswer = ProductAnswer
        self.ProductOpinion = ProductOpinion
        self.ProductQuestion = ProductQuestion
        self.client = self.app.test_client()

        with self.app.app_context():
            product = Product(
                name="Produto de feedback",
                description="Produto usado nos testes de perguntas e opiniões.",
                price=Decimal("125.00"),
                stock=4,
                category="Hardware",
                image="test.png",
                active=True,
            )
            users = [
                User(
                    username="feedback-owner",
                    email="owner@example.com",
                    password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
                ),
                User(
                    username="feedback-other",
                    email="other@example.com",
                    password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
                ),
                User(
                    username="feedback-admin",
                    email="admin@example.com",
                    password=bcrypt.generate_password_hash("Passw0rd!").decode("utf-8"),
                    role="admin",
                ),
            ]
            self.db.session.add_all([product, *users])
            self.db.session.commit()
            self.product_id = product.id
            self.owner_id = users[0].id
            self.other_id = users[1].id
            self.admin_id = users[2].id

        self.owner_client = self.app.test_client()
        self.other_client = self.app.test_client()
        self.admin_client = self.app.test_client()
        self.login(self.owner_client, "owner@example.com")
        self.login(self.other_client, "other@example.com")
        self.login(self.admin_client, "admin@example.com")

    def tearDown(self):
        with self.app.app_context():
            self.db.session.remove()
            self.db.drop_all()
            self.db.engine.dispose()
        for config_patch in reversed(self.config_patches):
            config_patch.stop()

    def login(self, client, email):
        response = client.post(
            "/login",
            data={"email": email, "password": "Passw0rd!"},
        )
        self.assertEqual(response.status_code, 302)

    def create_question(self, client, text):
        return client.post(
            f"/produto/{self.product_id}/perguntas",
            data={"question": text},
            follow_redirects=True,
        )

    def create_opinion(self, client, text="Produto atende ao que eu precisava."):
        return client.post(
            f"/produto/{self.product_id}/opinioes",
            data={"rating": "5", "opinion": text},
            follow_redirects=True,
        )

    def test_public_detail_and_feedback_submission_require_login(self):
        detail = self.client.get(f"/produto/{self.product_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn("Perguntas".encode(), detail.data)
        self.assertIn("Opiniões".encode(), detail.data)
        self.assertIn("Ainda não há opiniões para resumir.".encode(), detail.data)
        self.assertIn(b"Ver opini", detail.data)
        self.assertIn(b"Sem avalia", detail.data)

        empty_questions = self.owner_client.get("/conta/perguntas")
        self.assertIn("Você ainda não fez perguntas".encode(), empty_questions.data)
        self.assertIn("As respostas da loja aparecerão aqui.".encode(), empty_questions.data)
        empty_opinions = self.owner_client.get("/conta/opinioes")
        self.assertIn("Você ainda não publicou opiniões".encode(), empty_opinions.data)
        self.assertIn("Compartilhe sua experiência".encode(), empty_opinions.data)

        for path, data in (
            (f"/produto/{self.product_id}/perguntas", {"question": "Qual o prazo de garantia?"}),
            (
                f"/produto/{self.product_id}/opinioes",
                {"rating": "5", "opinion": "Produto muito bom para o uso diário."},
            ),
        ):
            response = self.client.post(path, data=data)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login?next=", response.headers["Location"])
        for path in ("/conta/perguntas", "/conta/opinioes"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login?next=", response.headers["Location"])

    def test_questions_and_opinions_are_public_unique_and_editable_by_author(self):
        question_text = "Qual o prazo de garantia?"
        self.create_question(self.owner_client, question_text)
        self.create_question(self.owner_client, "  QUAL O PRAZO DE GARANTIA?  ")
        self.create_opinion(self.owner_client)
        self.create_opinion(self.owner_client, "Outra opinião que não pode duplicar.")
        self.create_question(self.other_client, "O produto é compatível com Linux?")
        self.create_opinion(self.other_client, "Minha experiência pessoal foi diferente.")

        with self.app.app_context():
            self.assertEqual(self.ProductQuestion.query.count(), 2)
            self.assertEqual(self.ProductOpinion.query.count(), 2)
            question = self.ProductQuestion.query.filter_by(user_id=self.owner_id).one()
            opinion = self.ProductOpinion.query.filter_by(user_id=self.owner_id).one()
            question_id = question.id
            opinion_id = opinion.id

        detail = self.client.get(f"/produto/{self.product_id}")
        self.assertIn(question_text.encode(), detail.data)
        self.assertIn(b"Produto atende ao que eu precisava.", detail.data)

        owner_page = self.owner_client.get("/conta/perguntas")
        other_page = self.other_client.get("/conta/perguntas")
        self.assertIn(question_text.encode(), owner_page.data)
        self.assertNotIn(b"O produto \xc3\xa9 compat\xc3\xadvel com Linux?", owner_page.data)
        self.assertIn(b"O produto \xc3\xa9 compat\xc3\xadvel com Linux?", other_page.data)
        self.assertNotIn(question_text.encode(), other_page.data)
        owner_opinions = self.owner_client.get("/conta/opinioes")
        other_opinions = self.other_client.get("/conta/opinioes")
        self.assertIn(b"Produto atende ao que eu precisava.", owner_opinions.data)
        self.assertNotIn(b"Minha experi\xc3\xaancia pessoal", owner_opinions.data)
        self.assertIn(b"Minha experi\xc3\xaancia pessoal", other_opinions.data)

        forbidden_edit = self.other_client.post(
            f"/conta/perguntas/{question_id}/editar",
            data={"question": "Conteúdo de outro usuário."},
        )
        forbidden_delete = self.other_client.post(
            f"/conta/opinioes/{opinion_id}/excluir",
        )
        self.assertEqual(forbidden_edit.status_code, 404)
        self.assertEqual(forbidden_delete.status_code, 404)
        self.assertEqual(
            self.owner_client.get(f"/conta/perguntas/{question_id}/editar").status_code,
            200,
        )
        self.assertEqual(
            self.owner_client.get(f"/conta/opinioes/{opinion_id}/editar").status_code,
            200,
        )

        edit_response = self.owner_client.post(
            f"/conta/perguntas/{question_id}/editar",
            data={"question": "A garantia é de quantos meses?"},
        )
        self.assertEqual(edit_response.status_code, 302)
        with self.app.app_context():
            self.assertEqual(
                self.db.session.get(self.ProductQuestion, question_id).question,
                "A garantia é de quantos meses?",
            )
        delete_question_response = self.owner_client.post(
            f"/conta/perguntas/{question_id}/excluir",
        )
        self.assertEqual(delete_question_response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(self.db.session.get(self.ProductQuestion, question_id))

        edit_opinion_response = self.owner_client.post(
            f"/conta/opinioes/{opinion_id}/editar",
            data={
                "rating": "4",
                "opinion": "Atualizei a minha opinião sobre este produto.",
            },
        )
        self.assertEqual(edit_opinion_response.status_code, 302)
        with self.app.app_context():
            edited_opinion = self.db.session.get(self.ProductOpinion, opinion_id)
            self.assertEqual(edited_opinion.rating, 4)
            self.assertEqual(
                edited_opinion.opinion,
                "Atualizei a minha opinião sobre este produto.",
            )

        delete_response = self.owner_client.post(
            f"/conta/opinioes/{opinion_id}/excluir",
        )
        self.assertEqual(delete_response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(self.db.session.get(self.ProductOpinion, opinion_id))

    def test_questions_can_be_filtered_by_answer_status_on_product_and_account(self):
        self.create_question(self.owner_client, "Qual o prazo da garantia?")
        self.create_question(self.owner_client, "Quando o produto será enviado?")
        self.create_question(self.other_client, "A pergunta privada de outra conta?")

        with self.app.app_context():
            owner_questions = (
                self.ProductQuestion.query.filter_by(user_id=self.owner_id)
                .order_by(self.ProductQuestion.id.asc())
                .all()
            )
            answered_question_id = owner_questions[0].id

        answer = self.admin_client.post(
            f"/admin/perguntas/{answered_question_id}/responder",
            data={"answer": "A garantia é de doze meses."},
        )
        self.assertEqual(answer.status_code, 302)

        product_answered = self.client.get(
            f"/produto/{self.product_id}?question_status=answered#perguntas"
        )
        self.assertEqual(product_answered.status_code, 200)
        self.assertIn("Qual o prazo da garantia?".encode(), product_answered.data)
        self.assertNotIn("Quando o produto será enviado?".encode(), product_answered.data)
        self.assertIn("Respondida pela loja".encode(), product_answered.data)
        product_answered_html = product_answered.data.decode()
        self.assertRegex(product_answered_html, r"Todas\s*<span>3</span>")
        self.assertRegex(product_answered_html, r"Respondidas\s*<span>1</span>")
        self.assertRegex(product_answered_html, r"Aguardando resposta\s*<span>2</span>")

        product_waiting = self.client.get(
            f"/produto/{self.product_id}?question_status=waiting#perguntas"
        )
        self.assertIn("Quando o produto será enviado?".encode(), product_waiting.data)
        self.assertNotIn("Qual o prazo da garantia?".encode(), product_waiting.data)
        self.assertIn("Aguardando resposta".encode(), product_waiting.data)

        owner_answered = self.owner_client.get(
            "/conta/perguntas?question_status=answered"
        )
        self.assertIn("Qual o prazo da garantia?".encode(), owner_answered.data)
        self.assertNotIn("Quando o produto será enviado?".encode(), owner_answered.data)
        self.assertNotIn("A pergunta privada de outra conta?".encode(), owner_answered.data)

        owner_waiting = self.owner_client.get(
            "/conta/perguntas?question_status=waiting"
        )
        self.assertIn("Quando o produto será enviado?".encode(), owner_waiting.data)
        self.assertNotIn("Qual o prazo da garantia?".encode(), owner_waiting.data)
        self.assertNotIn("A pergunta privada de outra conta?".encode(), owner_waiting.data)
        self.assertRegex(
            owner_waiting.data.decode(),
            r"Aguardando resposta\s*<span>1</span>",
        )

        self.assertEqual(
            self.client.get(
                f"/produto/{self.product_id}?question_status=unknown"
            ).status_code,
            400,
        )
        self.assertEqual(
            self.owner_client.get(
                "/conta/perguntas?question_status=unknown"
            ).status_code,
            400,
        )

    def test_product_opinions_can_be_sorted_and_have_an_unverified_summary(self):
        fixed_now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
        records = (
            (self.owner_id, 4, "Opinião mais antiga.", fixed_now - timedelta(days=2)),
            (self.other_id, 5, "Opinião de nota alta.", fixed_now),
            (self.admin_id, 1, "Opinião de nota baixa.", fixed_now - timedelta(days=1)),
        )
        with self.app.app_context():
            self.db.session.add_all(
                self.ProductOpinion(
                    product_id=self.product_id,
                    user_id=user_id,
                    rating=rating,
                    opinion=text,
                    created_at=created_at,
                    updated_at=created_at,
                )
                for user_id, rating, text, created_at in records
            )
            self.db.session.commit()

        recent = self.client.get(f"/produto/{self.product_id}?opinion_sort=recent#opinioes")
        self.assertEqual(recent.status_code, 200)
        self.assertLess(
            recent.data.index("Opinião de nota alta.".encode()),
            recent.data.index("Opinião de nota baixa.".encode()),
        )
        self.assertIn(b"3,3 / 5", recent.data)
        self.assertIn("Média de 3 opiniões".encode(), recent.data)
        self.assertIn(b"compra verificada", recent.data)
        self.assertIn(b'class="product-rating-stars" aria-hidden="true"', recent.data)
        self.assertIn(b'class="detail-rating-average">3,3 / 5</span>', recent.data)
        self.assertIn("3,3 de 5 em 3 opiniões".encode(), recent.data)

        highest = self.client.get(
            f"/produto/{self.product_id}?opinion_sort=rating_high#opinioes"
        )
        self.assertLess(
            highest.data.index("Opinião de nota alta.".encode()),
            highest.data.index("Opinião mais antiga.".encode()),
        )
        self.assertIn(b'<option value="rating_high" selected>', highest.data)

        lowest = self.client.get(
            f"/produto/{self.product_id}?opinion_sort=rating_low#opinioes"
        )
        self.assertLess(
            lowest.data.index("Opinião de nota baixa.".encode()),
            lowest.data.index("Opinião de nota alta.".encode()),
        )

        invalid = self.client.get(
            f"/produto/{self.product_id}?opinion_sort=unknown"
        )
        self.assertEqual(invalid.status_code, 400)

    def test_only_admin_can_create_or_edit_single_official_answer(self):
        self.create_question(self.owner_client, "O produto acompanha carregador?")
        with self.app.app_context():
            question = self.ProductQuestion.query.one()
            question_id = question.id

        denied = self.owner_client.get(f"/admin/perguntas/{question_id}/responder")
        self.assertEqual(denied.status_code, 403)

        answer_url = f"/admin/perguntas/{question_id}/responder"
        new_answer_form = self.admin_client.get(answer_url)
        self.assertIn("Publicar resposta oficial".encode(), new_answer_form.data)
        self.assertIn(
            "não representa atendimento em tempo real".encode(),
            new_answer_form.data,
        )
        saved = self.admin_client.post(
            answer_url,
            data={"answer": "Sim, o carregador está incluso."},
            follow_redirects=True,
        )
        self.assertEqual(saved.status_code, 200)
        self.assertIn("Resposta oficial publicada.".encode(), saved.data)
        edit_answer_form = self.admin_client.get(answer_url)
        self.assertIn("Atualizar resposta oficial".encode(), edit_answer_form.data)
        updated = self.admin_client.post(
            answer_url,
            data={"answer": "Sim, o carregador acompanha o produto."},
            follow_redirects=True,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertIn("Resposta oficial atualizada.".encode(), updated.data)

        with self.app.app_context():
            self.assertEqual(self.ProductAnswer.query.count(), 1)
            answer = self.ProductAnswer.query.one()
            self.assertEqual(answer.admin_user_id, self.admin_id)
            self.assertEqual(answer.answer, "Sim, o carregador acompanha o produto.")

        detail = self.client.get(f"/produto/{self.product_id}")
        self.assertIn(b"Resposta da E-Shop", detail.data)
        self.assertIn(b"o carregador acompanha o produto", detail.data)

    def test_local_cli_promotes_existing_account_to_admin(self):
        result = self.app.test_cli_runner().invoke(
            args=["promote-admin", "owner@example.com"],
        )
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            user = self.db.session.get(self.User, self.owner_id)
            self.assertTrue(user.is_admin)


class UserRoleMigrationTests(unittest.TestCase):
    def test_add_user_role_is_additive_and_idempotent(self):
        from app.migrations.add_user_role import add_user_role

        with tempfile.TemporaryDirectory() as directory:
            database_path = os.path.join(directory, "test.sqlite")
            connection = sqlite3.connect(database_path)
            connection.execute(
                "CREATE TABLE user (id INTEGER PRIMARY KEY, username TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO user (id, username) VALUES (1, 'existing')"
            )
            connection.commit()
            connection.close()

            self.assertTrue(add_user_role(database_path))
            self.assertFalse(add_user_role(database_path))

            connection = sqlite3.connect(database_path)
            try:
                columns = {
                    row[1]
                    for row in connection.execute('PRAGMA table_info("user")')
                }
                user = connection.execute(
                    "SELECT username, role FROM user WHERE id = 1"
                ).fetchone()
            finally:
                connection.close()

            self.assertIn("role", columns)
            self.assertEqual(user, ("existing", "customer"))
