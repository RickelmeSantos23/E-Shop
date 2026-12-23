"""Configuração em código de variações de cor (swatches sólidos) por produto.

Mantida fora do SQLite para preservar o esquema atual e snapshots antigos.
"""

DEFAULT_COLOR_SWATCHES = (
    {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
    {"slug": "branco-gelo", "label": "Branco Gelo", "hex": "#F3F4F6"},
    {"slug": "azul-marinho", "label": "Azul-Marinho", "hex": "#142440"},
)

PRODUCT_COLOR_SWATCHES = {
    "controle gamer": (
        {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
        {"slug": "branco-gelo", "label": "Branco Gelo", "hex": "#F3F4F6"},
        {"slug": "roxo-eshop", "label": "Roxo E-Shop", "hex": "#6A2BD9"},
        {"slug": "azul-marinho", "label": "Azul-Marinho", "hex": "#142440"},
    ),
    "headset gamer": (
        {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
        {"slug": "roxo-eshop", "label": "Roxo E-Shop", "hex": "#6A2BD9"},
        {"slug": "cinza-titanio", "label": "Cinza Titânio", "hex": "#6B7280"},
    ),
    "teclado mecanico": (
        {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
        {"slug": "branco-gelo", "label": "Branco Gelo", "hex": "#F3F4F6"},
        {"slug": "azul-marinho", "label": "Azul-Marinho", "hex": "#142440"},
    ),
    "teclado mecânico": (
        {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
        {"slug": "branco-gelo", "label": "Branco Gelo", "hex": "#F3F4F6"},
        {"slug": "azul-marinho", "label": "Azul-Marinho", "hex": "#142440"},
    ),
    "mouse gamer": (
        {"slug": "preto-grafite", "label": "Preto Grafite", "hex": "#1F2937"},
        {"slug": "branco-gelo", "label": "Branco Gelo", "hex": "#F3F4F6"},
        {"slug": "roxo-eshop", "label": "Roxo E-Shop", "hex": "#6A2BD9"},
    ),
}


def get_product_colors(product):
    """Return the allowed solid-color swatches for a product."""
    if product is None or not getattr(product, "name", None):
        return DEFAULT_COLOR_SWATCHES
    key = product.name.strip().lower()
    return PRODUCT_COLOR_SWATCHES.get(key, DEFAULT_COLOR_SWATCHES)


def get_default_product_color(product):
    """Return the default color swatch dictionary for a product."""
    return get_product_colors(product)[0]


def resolve_product_color(product, color_slug):
    """Validate a submitted color slug against the product's whitelist."""
    if not isinstance(color_slug, str):
        return None
    normalized = color_slug.strip().lower()
    if not normalized:
        return None
    for option in get_product_colors(product):
        if option["slug"] == normalized:
            return option
    return None
