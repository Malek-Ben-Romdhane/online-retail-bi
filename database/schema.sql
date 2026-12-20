-- ============================================================
-- Online Retail BI - Data Warehouse Schema
-- SGBD : PostgreSQL
-- Schéma : Star Schema
-- ============================================================
-- Tables :
--   dim_date
--   dim_produit
--   dim_client
--   dim_pays
--   fact_ventes
--
-- Important :
--   Ce script crée uniquement la structure (tables, PK, FK, indexes).
--   Il ne charge aucune donnée.
--   À exécuter sur une base de test vide, par exemple OnlineRetailDW_Test.
-- ============================================================

-- ----------------------------
-- 1. Dimension Date
-- ----------------------------
CREATE TABLE IF NOT EXISTS dim_date (
    date_key       INTEGER PRIMARY KEY,
    full_date      DATE NOT NULL UNIQUE,
    day_number     INTEGER NOT NULL,
    month_number   INTEGER NOT NULL,
    month_name     VARCHAR(20) NOT NULL,
    quarter_number INTEGER NOT NULL,
    year_number    INTEGER NOT NULL,
    day_name       VARCHAR(20) NOT NULL,
    is_weekend     BOOLEAN NOT NULL
);

-- ----------------------------
-- 2. Dimension Produit
-- ----------------------------
CREATE TABLE IF NOT EXISTS dim_produit (
    product_key SERIAL PRIMARY KEY,
    stock_code  VARCHAR(50) NOT NULL UNIQUE,
    description TEXT
);

-- ----------------------------
-- 3. Dimension Client
-- ----------------------------
CREATE TABLE IF NOT EXISTS dim_client (
    customer_key SERIAL PRIMARY KEY,
    customer_id  VARCHAR(50) NOT NULL UNIQUE
);

-- ----------------------------
-- 4. Dimension Pays
-- ----------------------------
CREATE TABLE IF NOT EXISTS dim_pays (
    country_key  SERIAL PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL UNIQUE
);

-- ----------------------------
-- 5. Table de faits Ventes
-- Grain : une ligne par ligne de facture (invoice line)
-- ----------------------------
CREATE TABLE IF NOT EXISTS fact_ventes (
    sale_key     BIGSERIAL PRIMARY KEY,
    invoice_no   VARCHAR(20) NOT NULL,
    date_key     INTEGER NOT NULL,
    product_key  INTEGER NOT NULL,
    customer_key INTEGER NOT NULL,
    country_key  INTEGER NOT NULL,
    quantity     INTEGER NOT NULL,
    unit_price   NUMERIC(12, 4) NOT NULL,
    sales_amount NUMERIC(14, 4) NOT NULL,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,
    is_return    BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT fk_fact_date
        FOREIGN KEY (date_key) REFERENCES dim_date(date_key),

    CONSTRAINT fk_fact_produit
        FOREIGN KEY (product_key) REFERENCES dim_produit(product_key),

    CONSTRAINT fk_fact_client
        FOREIGN KEY (customer_key) REFERENCES dim_client(customer_key),

    CONSTRAINT fk_fact_pays
        FOREIGN KEY (country_key) REFERENCES dim_pays(country_key)
);

-- ----------------------------
-- 6. Indexes pour les jointures et recherches
-- ----------------------------
CREATE INDEX IF NOT EXISTS idx_fact_ventes_date
    ON fact_ventes(date_key);

CREATE INDEX IF NOT EXISTS idx_fact_ventes_produit
    ON fact_ventes(product_key);

CREATE INDEX IF NOT EXISTS idx_fact_ventes_client
    ON fact_ventes(customer_key);

CREATE INDEX IF NOT EXISTS idx_fact_ventes_pays
    ON fact_ventes(country_key);

CREATE INDEX IF NOT EXISTS idx_fact_ventes_invoice
    ON fact_ventes(invoice_no);

-- ============================================================
-- Fin du script
-- ============================================================
