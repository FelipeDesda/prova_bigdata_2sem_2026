import json


FIELDS = ("product_id", "category", "brand", "price", "title")


def parse_catalog(value):
    rows = json.loads(value) if isinstance(value, str) else value
    return [
        {
            "product_id": int(row["product_id"]),
            "category": str(row["category"]),
            "brand": str(row["brand"]),
            "price": float(row["price"]),
            "title": str(row["title"]),
        }
        for row in rows
    ]


def print_catalog(rows):
    normalized = [{field: row[field] for field in FIELDS} for row in rows]
    return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
