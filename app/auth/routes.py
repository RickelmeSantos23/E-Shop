import secrets
from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import LoginForm, RegistrationForm
from app.auth.models import User
from app.extensions import bcrypt, db


auth = Blueprint("auth", __name__)


def _end_account_session():
    saved_cart = session.get("cart")
    logout_user()
    session.pop("checkout_address_id", None)
    session.pop("checkout_coupon_id", None)
    session.pop("checkout_coupon_feedback", None)
    session.pop("checkout_shipping_method", None)
    session.pop("checkout_payment_method", None)
    if saved_cart is not None:
        session["cart"] = saved_cart


def _removed_account_identity(user_id):
    while True:
        token = secrets.token_hex(6)
        username = f"removed-account-{user_id}-{token}"
        email = f"removed-account-{user_id}-{token}@example.invalid"
        existing_user = User.query.filter(
            db.or_(User.username == username, User.email == email)
        ).first()
        if existing_user is None:
            return username, email


def _safe_next_url(target):
    """Accept only local paths as post-login destinations."""
    if (
        not target
        or not target.startswith("/")
        or target.startswith("//")
        or "\\" in target
        or any(ord(character) < 32 for character in target)
    ):
        return None

    destination = urlsplit(target)
    if destination.scheme or destination.netloc:
        return None

    return target


@auth.route("/login", methods=["GET", "POST"])
def login():
    requested_next = request.form.get("next") or request.args.get("next")
    next_url = _safe_next_url(requested_next)

    if current_user.is_authenticated:
        return redirect(next_url or url_for("home"))

    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter(db.func.lower(User.email) == email).first()

        if user and bcrypt.check_password_hash(user.password, form.password.data):
            # O carrinho fica na sessão anônima e deve sobreviver à autenticação.
            saved_cart = session.get("cart")
            login_user(user)
            if saved_cart is not None:
                session["cart"] = saved_cart

            flash("Login realizado com sucesso!", "success")
            return redirect(next_url or url_for("home"))

        flash("E-mail ou senha incorretos.", "error")

    return render_template(
        "auth/login.html",
        form=form,
        next_url=next_url or "",
    )


@auth.route("/register", methods=["GET", "POST"])
def register():
    requested_next = request.form.get("next") or request.args.get("next")
    next_url = _safe_next_url(requested_next)

    if current_user.is_authenticated:
        return redirect(next_url or url_for("home"))

    form = RegistrationForm()

    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()

        existing_user = User.query.filter(db.func.lower(User.username) == username.lower()).first()
        existing_email = User.query.filter(db.func.lower(User.email) == email).first()

        if existing_user:
            flash("Esse nome de usuário já está cadastrado.", "error")
        elif existing_email:
            flash("Esse e-mail já está cadastrado.", "error")
        else:
            hashed_password = bcrypt.generate_password_hash(
                form.password.data
            ).decode("utf-8")

            user = User(
                username=username,
                email=email,
                password=hashed_password,
            )

            db.session.add(user)
            db.session.commit()

            flash("Cadastro realizado com sucesso! Faça login para continuar.", "success")
            if next_url:
                return redirect(url_for("auth.login", next=next_url))
            return redirect(url_for("auth.login"))

    return render_template(
        "auth/register.html",
        form=form,
        next_url=next_url or "",
    )


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    _end_account_session()

    flash("Você saiu da sua conta.", "success")
    # A loja é pública; após sair, o cliente volta para a página inicial.
    return redirect(url_for("home"))


@auth.route("/conta/trocar", methods=["POST"])
@login_required
def switch_account():
    _end_account_session()
    flash("Sessão encerrada. Entre com outra conta para continuar.", "success")
    return redirect(url_for("auth.login"))


@auth.route("/conta/remover", methods=["GET", "POST"])
@login_required
def remove_account():
    from app.checkout.models import UserAddress
    from app.products.models import ProductAnswer, ProductOpinion, ProductQuestion

    if request.method == "GET":
        return render_template("auth/account_delete.html")

    confirmation = request.form.get("confirmation", "").strip()
    password = request.form.get("password", "")
    if confirmation != "REMOVER":
        flash("Digite REMOVER para confirmar a exclusão da conta.", "error")
        return render_template("auth/account_delete.html"), 400
    if not bcrypt.check_password_hash(current_user.password, password):
        flash("A senha atual está incorreta.", "error")
        return render_template("auth/account_delete.html"), 400

    user_id = current_user.id
    account = db.session.get(User, user_id)
    UserAddress.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    for question in ProductQuestion.query.filter_by(user_id=user_id).all():
        db.session.delete(question)
    ProductOpinion.query.filter_by(user_id=user_id).delete(synchronize_session=False)
    ProductAnswer.query.filter_by(admin_user_id=user_id).update(
        {
            ProductAnswer.admin_user_id: None,
            ProductAnswer.admin_username: "Equipe E-Shop",
        },
        synchronize_session=False,
    )

    account.username, account.email = _removed_account_identity(user_id)
    account.password = bcrypt.generate_password_hash(
        secrets.token_urlsafe(48)
    ).decode("utf-8")
    account.role = "customer"

    db.session.commit()
    _end_account_session()
    flash(
        "A conta foi removida e anonimizada. Seus pedidos demonstrativos e snapshots foram mantidos.",
        "success",
    )
    return redirect(url_for("auth.login"))
