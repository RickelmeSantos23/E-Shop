import click

from app.auth.models import User
from app.extensions import db


def register_auth_commands(app):
    @app.cli.command("promote-admin")
    @click.argument("email")
    def promote_admin(email):
        """Promote an existing account to administrator by email."""
        normalized_email = email.strip().lower()
        user = User.query.filter(
            db.func.lower(User.email) == normalized_email
        ).first()
        if user is None:
            raise click.ClickException("Nenhuma conta foi encontrada com esse e-mail.")
        if user.is_admin:
            click.echo(f"{user.email} já possui o papel admin.")
            return

        user.role = "admin"
        db.session.commit()
        click.echo(f"Conta promovida a admin: {user.email}")
