from datetime import datetime, timezone
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from .config import get_db_connection


def generate_promotions():
    definitions = [
        ("PROMO-001", "Summer Sale", "PERCENTAGE", Decimal("10")),
        ("PROMO-002", "Festival Discount", "PERCENTAGE", Decimal("15")),
        ("PROMO-003", "Flat Discount", "FIXED", Decimal("100")),
    ]

    start_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end_at = datetime(2027, 12, 31, tzinfo=timezone.utc)

    promotions = []

    for external_id, name, discount_type, discount_value in definitions:
        promotions.append({
            "promotion_id": uuid5(
                NAMESPACE_URL,
                f"retailiq:promotion:{external_id}",
            ),
            "external_promotion_id": external_id,
            "promotion_name": name,
            "discount_type": discount_type,
            "discount_value": discount_value,
            "start_at": start_at,
            "end_at": end_at,
            "status": "ACTIVE",
        })

    return promotions


def load_promotions(promotions):
    query = """
        INSERT INTO retail.promotions (
            promotion_id,
            external_promotion_id,
            promotion_name,
            discount_type,
            discount_value,
            start_at,
            end_at,
            status
        )
        VALUES (
            %(promotion_id)s,
            %(external_promotion_id)s,
            %(promotion_name)s,
            %(discount_type)s,
            %(discount_value)s,
            %(start_at)s,
            %(end_at)s,
            %(status)s
        )
        ON CONFLICT DO NOTHING;
    """

    inserted = 0

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            for promotion in promotions:
                cursor.execute(query, promotion)
                inserted += cursor.rowcount

    print(f"Promotions generated: {len(promotions)}")
    print(f"Promotions inserted: {inserted}")
    print(f"Promotions already present: {len(promotions) - inserted}")