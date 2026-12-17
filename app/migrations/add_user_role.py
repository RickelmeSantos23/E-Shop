import sqlite3
import sys
from pathlib import Path

from config import BASE_DIR


DEFAULT_DATABASE = BASE_DIR / "instance" / "ecommerce.db"


def add_user_role(database_path=DEFAULT_DATABASE):
    database_path = Path(database_path)
    if not database_path.is_file():
        raise FileNotFoundError(f"Banco SQLite não encontrado: {database_path}")

    connection = sqlite3.connect(str(database_path))
    try:
        with connection:
            table_exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'user'"
            ).fetchone()
            if not table_exists:
                raise RuntimeError("A tabela 'user' não existe neste banco.")

            columns = {
                row[1]
                for row in connection.execute('PRAGMA table_info("user")').fetchall()
            }
            if "role" in columns:
                return False

            connection.execute(
                "ALTER TABLE user "
                "ADD COLUMN role VARCHAR(16) NOT NULL DEFAULT 'customer'"
            )
            return True
    finally:
        connection.close()


if __name__ == "__main__":
    changed = add_user_role()
    if changed:
        print("Migração aplicada: role='customer' para as contas existentes.")
    else:
        print("A coluna role já existe; nenhuma alteração foi necessária.")
