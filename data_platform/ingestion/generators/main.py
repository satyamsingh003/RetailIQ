
from .stores import generate_stores, load_stores
from .suppliers import generate_suppliers, load_suppliers
from .products import generate_products, load_products
from .promotions import generate_promotions, load_promotions


def main():
    print("=" * 50)
    print("Starting RetailIQ master data generation")
    print("=" * 50)

    stores = generate_stores()
    load_stores(stores)

    suppliers = generate_suppliers()
    load_suppliers(suppliers)

    products = generate_products()
    load_products(products)

    promotions = generate_promotions()
    load_promotions(promotions)

    print("=" * 50)
    print("RetailIQ master data generation completed")
    print("=" * 50)


if __name__ == "__main__":
    main()
