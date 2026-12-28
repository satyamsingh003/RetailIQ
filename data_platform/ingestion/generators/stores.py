from uuid import NAMESPACE_URL, uuid5

from .config import get_db_connection

def generate_stores():
    store_definitions=[
        {
            "external_store_id" : "STORE-001",
            "store_name": "RetailIQ Mumbai Central",
            "country_code": "IN",
            "currency_code": "INR",
            "timezone": "Asia/Kolkata",
        },
        {
            "external_store_id": "STORE-002",
            "store_name": "RetailIQ Pune Central",
            "country_code": "IN",
            "currency_code": "INR",
            "timezone": "Asia/Kolkata"
        },
        {
            "external_store_id": "STORE-003",
            "store_name": "RetailIQ Bangalore Central",
            "country_code": "IN",
            "currency_code": "INR",
            "timezone": "Asia/Kolkata",
        },
        {
            "external_store_id": "STORE-004",
            "store_name": "RetailIQ Delhi Central",
            "country_code": "IN",
            "currency_code": "INR",
            "timezone": "Asia/Kolkata",
        },
        {
            "external_store_id": "STORE-005",
            "store_name": "RetailIQ Hyderabad Central",
            "country_code": "IN",
            "currency_code": "INR",
            "timezone": "Asia/Kolkata",
        },
    ]

    stores=[]

    for definition in store_definitions:
        store_id=uuid5(
            NAMESPACE_URL,
            f"retailiq:store:{definition['external_store_id']}",
        )

        stores.append({
            "store_id": store_id,
            **definition,
            "status":"ACTIVE",
        })

    return stores


def load_stores(stores):
    insert_query="""
    INSERT INTO retail.stores(
        store_id,
        external_store_id,
        store_name,
        country_code,
        currency_code,
        timezone,
        status
    )
    VALUES(
        %(store_id)s,
        %(external_store_id)s,
        %(store_name)s,
        %(country_code)s,
        %(currency_code)s,
        %(timezone)s,
        %(status)s
    )
    ON CONFLICT (store_id) DO NOTHING;
    """

    inserted=0

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            for store in stores:
                cursor.execute(insert_query,store)
                inserted+=cursor.rowcount


    print(f"Stores generated: {len(stores)}")
    print(f"Stores inserted: {inserted}")
    print(f"Stores already present: {len(stores) - inserted}")

if __name__=="__main__":
    generated_stores=generate_stores()
    load_stores(generated_stores)

