from uuid import NAMESPACE_URL, uuid5

from .config import get_db_connection


def generate_suppliers():
    definitions=[
        ("SUP-001", "Global Customer Supplies", "IN", 7),
        ("SUP-002", "Asia Pacific Distributors", "IN", 12),
        ("SUP-003", "Fresh Goods Wholesale", "IN", 3),
        ("SUP-004", "Premium Electronics Supply", "IN", 15),
        ("SUP-005", "Everyday Essentials Ltd", "IN", 5),
    ]

    suppliers=[]

    for external_id, name , country , lead_time in definitions:
        suppliers.append({
            "supplier_id": uuid5(
                NAMESPACE_URL,
                f"retail:supplier:{external_id}",
            ),
            'external_supplier_id':external_id,
            'supplier_name': name,
            'country_code':country,
            'lead_time_days':lead_time,
            'status':'ACTIVE',

        })

    return suppliers

def load_suppliers(suppliers):
    query="""
    INSERT INTO retail.suppliers(
        supplier_id,
        external_supplier_id,
        supplier_name,
        country_code,
        lead_time_days,
        status
    )
    VALUES(
        %(supplier_id)s,
        %(external_supplier_id)s,
        %(supplier_name)s,
        %(country_code)s,
        %(lead_time_days)s,
        %(status)s
    )
    ON CONFLICT DO NOTHING
    """
    inserted=0

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            for supplier in suppliers:
                cursor.execute(query,supplier)
                inserted+=cursor.rowcount

    print(f"Suppliers generated: {len(suppliers)}")
    print(f"Supplier inserted: {inserted}")
    print(f"Supplier already present: {len(suppliers)- inserted}")

