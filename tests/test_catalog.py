import json

from src.catalog import parse_catalog, print_catalog


def test_catalog_print_parse_round_trip_normalizes_types_and_field_order():
    raw = '[{"product_id":"2001","category":"livros","brand":"acme","price":"12.5","title":"Livro"}]'
    expected = [
        {
            "product_id": 2001,
            "category": "livros",
            "brand": "acme",
            "price": 12.5,
            "title": "Livro",
        }
    ]
    parsed = parse_catalog(raw)
    encoded = print_catalog(parsed)
    assert list(json.loads(encoded)[0]) == [
        "product_id", "category", "brand", "price", "title"
    ]
    assert parse_catalog(print_catalog(parse_catalog(raw))) == expected
