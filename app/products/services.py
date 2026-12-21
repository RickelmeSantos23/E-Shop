from decimal import Decimal, InvalidOperation
import unicodedata


CATALOG_SORT_OPTIONS = {"recommended", "price_asc", "price_desc", "name_asc"}


def _normalize_text(value):
    normalized = unicodedata.normalize("NFD", str(value or "").casefold())
    return "".join(character for character in normalized if unicodedata.category(character) != "Mn")


def _parse_price(value, field_name):
    if value is None or str(value).strip() == "":
        return None

    try:
        price = Decimal(str(value).strip())
    except InvalidOperation as error:
        raise ValueError(f"O preço {field_name} precisa ser um número válido.") from error

    if not price.is_finite() or price < 0:
        raise ValueError(f"O preço {field_name} precisa ser um número não negativo.")
    return price


def filter_catalog_products(
    products,
    *,
    search="",
    category="",
    offers_only=False,
    featured_only=False,
    in_stock=False,
    min_price=None,
    max_price=None,
    sort="recommended",
):
    minimum = _parse_price(min_price, "mínimo")
    maximum = _parse_price(max_price, "máximo")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ValueError("O preço mínimo não pode ser maior que o preço máximo.")
    if sort not in CATALOG_SORT_OPTIONS:
        raise ValueError("A ordenação selecionada não é válida.")

    search_text = _normalize_text(search)
    category_text = _normalize_text(category)
    filtered = []

    for product in products:
        product_category = _normalize_text(product.category)
        searchable_text = _normalize_text(
            "{} {} {}".format(product.name, product.description, product.category)
        )

        if search_text and search_text not in searchable_text:
            continue
        if category_text and product_category != category_text:
            continue
        if offers_only and product.badge != "offer":
            continue
        if featured_only and product.badge != "featured":
            continue
        if in_stock and product.stock <= 0:
            continue
        if minimum is not None and product.price < minimum:
            continue
        if maximum is not None and product.price > maximum:
            continue
        filtered.append(product)

    if sort == "price_asc":
        filtered.sort(key=lambda product: (product.price, product.id))
    elif sort == "price_desc":
        filtered.sort(key=lambda product: (-product.price, product.id))
    elif sort == "name_asc":
        filtered.sort(key=lambda product: (_normalize_text(product.name), product.id))
    else:
        filtered.sort(key=lambda product: product.id)

    return filtered
