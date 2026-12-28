from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from .config import get_db_connection


def generate_products():
    categories=[
        "Electronics",
        "Groceries",
        "Clothing",
        "Home",
        "Personal Care",
    ]

    brands=[
        "Nova",
        "Urban",
        "FreshCo",
        "Prime",
        "DailyPlus",
    ]


    products=[]

    for i in range(1,51):
        external_id=f"PROD-{i:30d}"
        category=categories[(i-1)%len(categories)]
        brand=brands[(i-1)%len(brands)]

        unit_cost=Decimal(100+(i*37)%1900)
        list_price=(unit_cost * Decimal("1.30")).quantize(
            Decimal("0.01")
        )

        products.append({
             "product_id": uuid5(
                NAMESPACE_URL,
                f"retailiq:product:{external_id}",
            ),
            "external_product_id": external_id,
            "sku": f"SKU-{i:04d}",
            "product_name": f"{brand} {category} Product {i:03d}",
            "category": category,
            "brand": brand,
            "unit_cost": unit_cost,
            "list_price": list_price,
            "currency_code": "INR",
            "status": "ACTIVE",
        })

    return products

def load_products(products):
    query = """
        INSERT INTO retail.products (
            product_id,
            external_product_id,
            sku,
            product_name,
            category,
            brand,
            unit_cost,
            list_price,
            currency_code,
            status
        )
        VALUES (
            %(product_id)s,
            %(external_product_id)s,
            %(sku)s,
            %(product_name)s,
            %(category)s,
            %(brand)s,
            %(unit_cost)s,
            %(list_price)s,
            %(currency_code)s,
            %(status)s
        )
        ON CONFLICT DO NOTHING;
    """

    inserted = 0

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            for product in products:
                cursor.execute(query, product)
                inserted += cursor.rowcount

    print(f"Products generated: {len(products)}")
    print(f"Products inserted: {inserted}")
    print(f"Products already present: {len(products) - inserted}")
