from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import LoginForm, RegistrationForm
from app.auth.models import User
from app.extensions import bcrypt, db


auth = Blueprint("auth", __name__)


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
    # O carrinho é independente da conta e deve continuar disponível após sair.
    saved_cart = session.get("cart")
    logout_user()
    session.pop("checkout_address_id", None)
    session.pop("checkout_coupon_id", None)
    session.pop("checkout_coupon_feedback", None)
    session.pop("checkout_shipping_method", None)
    session.pop("checkout_payment_method", None)
    if saved_cart is not None:
        session["cart"] = saved_cart

    flash("Você saiu da sua conta.", "success")
    next_url = _safe_next_url(request.form.get("next"))
    if next_url:
        return redirect(next_url)
    # A loja é pública; após sair, o cliente volta para a página inicial.
    return redirect(url_for("home"))
