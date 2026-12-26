
-- ============================================================
-- RetailIQ: Operational Retail Source Database
-- Database: PostgreSQL 16
-- Purpose: Source of truth for CDC and analytics
-- Schema: retail
-- ============================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS retail;


-- ============================================================
-- 1. STORES
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.stores (
    store_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_store_id VARCHAR(100) NOT NULL UNIQUE,
    store_name VARCHAR(255) NOT NULL,
    country_code CHAR(2) NOT NULL,
    currency_code CHAR(3) NOT NULL,
    timezone VARCHAR(100) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 2. PRODUCTS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.products (
    product_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_product_id VARCHAR(100) UNIQUE,
    sku VARCHAR(100) NOT NULL UNIQUE,
    product_name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    brand VARCHAR(100),
    unit_cost NUMERIC(12,2) NOT NULL CHECK (unit_cost >= 0),
    list_price NUMERIC(12,2) NOT NULL CHECK (list_price >= 0),
    currency_code CHAR(3) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 3. SUPPLIERS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.suppliers (
    supplier_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_supplier_id VARCHAR(100) UNIQUE,
    supplier_name VARCHAR(255) NOT NULL,
    country_code CHAR(2),
    lead_time_days INTEGER NOT NULL DEFAULT 7
        CHECK (lead_time_days >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 4. PROMOTIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.promotions (
    promotion_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_promotion_id VARCHAR(100) UNIQUE,
    promotion_name VARCHAR(255) NOT NULL,
    discount_type VARCHAR(20) NOT NULL
        CHECK (discount_type IN ('PERCENTAGE', 'FIXED')),
    discount_value NUMERIC(12,2) NOT NULL
        CHECK (discount_value > 0),
    start_at TIMESTAMPTZ NOT NULL,
    end_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_promotion_dates
        CHECK (end_at > start_at)
);


-- ============================================================
-- 5. SALES ORDERS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.sales_orders (
    order_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_order_id VARCHAR(100) NOT NULL UNIQUE,
    store_id UUID NOT NULL REFERENCES retail.stores(store_id),
    order_timestamp TIMESTAMPTZ NOT NULL,
    order_status VARCHAR(20) NOT NULL DEFAULT 'COMPLETED'
        CHECK (
            order_status IN (
                'CREATED',
                'CONFIRMED',
                'COMPLETED',
                'CANCELLED',
                'REFUNDED'
            )
        ),
    currency_code CHAR(3) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 6. SALES ORDER ITEMS
-- One row represents one product line in an order.
-- Promotion is optional.
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.sales_order_items (
    order_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL
        REFERENCES retail.sales_orders(order_id),
    product_id UUID NOT NULL
        REFERENCES retail.products(product_id),
    promotion_id UUID
        REFERENCES retail.promotions(promotion_id),

    line_number INTEGER NOT NULL CHECK (line_number > 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),

    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    discount_amount NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (discount_amount >= 0),
    line_total NUMERIC(14,2) NOT NULL CHECK (line_total >= 0),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT unique_order_line
        UNIQUE (order_id, line_number)
);


-- ============================================================
-- 7. INVENTORY
-- Current stock state per store and product.
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.inventory (
    inventory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES retail.stores(store_id),
    product_id UUID NOT NULL REFERENCES retail.products(product_id),

    on_hand_qty INTEGER NOT NULL DEFAULT 0
        CHECK (on_hand_qty >= 0),
    reserved_qty INTEGER NOT NULL DEFAULT 0
        CHECK (reserved_qty >= 0),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT unique_store_product
        UNIQUE (store_id, product_id),

    CONSTRAINT valid_reserved_stock
        CHECK (reserved_qty <= on_hand_qty)
);


-- ============================================================
-- 8. INVENTORY MOVEMENTS
-- Positive quantity_delta = stock added.
-- Negative quantity_delta = stock removed.
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.inventory_movements (
    movement_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES retail.stores(store_id),
    product_id UUID NOT NULL REFERENCES retail.products(product_id),

    movement_type VARCHAR(30) NOT NULL
        CHECK (
            movement_type IN (
                'PURCHASE_RECEIPT',
                'SALE',
                'RETURN',
                'ADJUSTMENT',
                'DAMAGE',
                'TRANSFER'
            )
        ),

    quantity_delta INTEGER NOT NULL
        CHECK (quantity_delta <> 0),

    reference_type VARCHAR(50),
    reference_id UUID,

    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 9. PURCHASE ORDERS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.purchase_orders (
    purchase_order_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_purchase_order_id VARCHAR(100) NOT NULL UNIQUE,

    supplier_id UUID NOT NULL REFERENCES retail.suppliers(supplier_id),
    store_id UUID NOT NULL REFERENCES retail.stores(store_id),

    purchase_order_status VARCHAR(20) NOT NULL DEFAULT 'CREATED'
        CHECK (
            purchase_order_status IN (
                'CREATED',
                'APPROVED',
                'SHIPPED',
                'PARTIALLY_RECEIVED',
                'RECEIVED',
                'CANCELLED'
            )
        ),

    ordered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expected_delivery_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- 10. PURCHASE ORDER ITEMS
-- ============================================================

CREATE TABLE IF NOT EXISTS retail.purchase_order_items (
    purchase_order_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    purchase_order_id UUID NOT NULL
        REFERENCES retail.purchase_orders(purchase_order_id),

    product_id UUID NOT NULL REFERENCES retail.products(product_id),

    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
    received_qty INTEGER NOT NULL DEFAULT 0
        CHECK (received_qty >= 0),

    unit_cost NUMERIC(12,2) NOT NULL CHECK (unit_cost >= 0),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_received_quantity
        CHECK (received_qty <= ordered_qty),

    CONSTRAINT unique_po_product
        UNIQUE (purchase_order_id, product_id)
);


-- ============================================================
-- 11. UPDATED_AT FUNCTION
-- ============================================================

CREATE OR REPLACE FUNCTION retail.update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- ============================================================
-- 12. UPDATED_AT TRIGGERS
-- Drop and recreate to make this bootstrap script repeatable.
-- ============================================================

DROP TRIGGER IF EXISTS trg_stores_updated_at
    ON retail.stores;

CREATE TRIGGER trg_stores_updated_at
BEFORE UPDATE ON retail.stores
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_products_updated_at
    ON retail.products;

CREATE TRIGGER trg_products_updated_at
BEFORE UPDATE ON retail.products
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_suppliers_updated_at
    ON retail.suppliers;

CREATE TRIGGER trg_suppliers_updated_at
BEFORE UPDATE ON retail.suppliers
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_promotions_updated_at
    ON retail.promotions;

CREATE TRIGGER trg_promotions_updated_at
BEFORE UPDATE ON retail.promotions
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_sales_orders_updated_at
    ON retail.sales_orders;

CREATE TRIGGER trg_sales_orders_updated_at
BEFORE UPDATE ON retail.sales_orders
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_inventory_updated_at
    ON retail.inventory;

CREATE TRIGGER trg_inventory_updated_at
BEFORE UPDATE ON retail.inventory
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


DROP TRIGGER IF EXISTS trg_purchase_orders_updated_at
    ON retail.purchase_orders;

CREATE TRIGGER trg_purchase_orders_updated_at
BEFORE UPDATE ON retail.purchase_orders
FOR EACH ROW
EXECUTE FUNCTION retail.update_updated_at();


-- ============================================================
-- 13. INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_sales_orders_store_timestamp
    ON retail.sales_orders(store_id, order_timestamp);

CREATE INDEX IF NOT EXISTS idx_sales_orders_status
    ON retail.sales_orders(order_status);

CREATE INDEX IF NOT EXISTS idx_sales_items_product
    ON retail.sales_order_items(product_id);

CREATE INDEX IF NOT EXISTS idx_inventory_product
    ON retail.inventory(product_id);

CREATE INDEX IF NOT EXISTS idx_inventory_movements_store_product_time
    ON retail.inventory_movements(store_id, product_id, occurred_at);

CREATE INDEX IF NOT EXISTS idx_purchase_orders_supplier
    ON retail.purchase_orders(supplier_id);

CREATE INDEX IF NOT EXISTS idx_purchase_orders_status
    ON retail.purchase_orders(purchase_order_status);

CREATE INDEX IF NOT EXISTS idx_purchase_order_items_product
    ON retail.purchase_order_items(product_id);


-- ============================================================
-- 14. CDC PUBLICATION
-- ============================================================

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_publication
        WHERE pubname = 'retailiq_publication'
    ) THEN
        CREATE PUBLICATION retailiq_publication
        FOR TABLE
            retail.stores,
            retail.products,
            retail.suppliers,
            retail.promotions,
            retail.sales_orders,
            retail.sales_order_items,
            retail.inventory,
            retail.inventory_movements,
            retail.purchase_orders,
            retail.purchase_order_items;
    END IF;
END;
$$;
