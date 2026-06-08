-- Data storage format (Lab 7). Applied once at startup by cassandra-init.

CREATE KEYSPACE IF NOT EXISTS openfoodfacts
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

-- Source: raw product features (written by the seed step, read by the mart).
CREATE TABLE IF NOT EXISTS openfoodfacts.products (
    code               text PRIMARY KEY,
    energy_100g        double,
    fat_100g           double,
    saturated_fat_100g double,
    carbohydrates_100g double,
    sugars_100g        double,
    proteins_100g      double,
    salt_100g          double,
    fiber_100g         double
);

-- Mart output -> model input: preprocessed feature vectors.
CREATE TABLE IF NOT EXISTS openfoodfacts.product_features (
    code     text PRIMARY KEY,
    features list<double>
);

-- Model output -> mart input: cluster assignments.
CREATE TABLE IF NOT EXISTS openfoodfacts.model_predictions (
    code    text PRIMARY KEY,
    cluster int
);

-- Source results: final cluster assignments shipped by the mart.
CREATE TABLE IF NOT EXISTS openfoodfacts.product_clusters (
    code    text PRIMARY KEY,
    cluster int,
    run_ts  timestamp
);
