"""Cadastro inicial dos produtos demonstrativos da loja.

Execute uma vez, a partir da raiz do projeto, com: python -m app.products.seed
"""


from app.extensions import db
from app.products.models import Product


products = [
    {
        "name": "Controle Gamer",
        "description": "Precisão e controle nos jogos",
        "price": 149.90,
        "stock": 10,
        "category": "Periféricos",
        "image": "images/produtos/controle_xbox.png",
        "badge": "featured"
    },
    {
        "name": "Headset Gamer",
        "description": "Conforto e qualidade sonora",
        "price": 179.90,
        "stock": 10,
        "category": "Periféricos",
        "image": "images/produtos/headset_gamer.png",
        "badge": "offer"
    },
    {
        "name": "Teclado Mecânico",
        "description": "Desempenho e precisão na digitação",
        "price": 189.90,
        "stock": 10,
        "category": "Hardware",
        "image": "images/produtos/teclado_mecanico.png",
        "badge": "featured"
    },
    {
        "name": "Mouse Gamer",
        "description": "Agilidade e precisão nos movimentos",
        "price": 119.90,
        "stock": 10,
        "category": "Periféricos",
        "image": "images/produtos/mouse_gamer.png",
        "badge": "offer"
    }
]


def seed_products():
    for data in products:
        existing_product = Product.query.filter_by(
            name=data["name"]
        ).first()

        if not existing_product:
            product = Product(**data)
            db.session.add(product)

    db.session.commit()

if __name__ == "__main__":
    from app import create_app

    app = create_app()

    with app.app_context():
        seed_products()
        print("Produtos cadastrados com sucesso!")
