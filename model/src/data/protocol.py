"""Model <-> mart <-> source interaction protocol (single source of truth).

Lab 7 puts a Scala data mart between the model and the Cassandra source. The
mart owns preprocessing and mediates both directions, so the model never
touches the source tables directly:

    source (products) --> [mart prepare] --> product_features --> model
    model --> model_predictions --> [mart publish] --> source (product_clusters)

The model uses only the mart tables (product_features / model_predictions).
The same constants are mirrored in the Scala mart (mart/.../Protocol.scala).
"""

from typing import Dict, List

# --- Keyspace ---------------------------------------------------------------
KEYSPACE: str = "openfoodfacts"

# --- Source tables (owned by the source; touched only by the mart) ----------
PRODUCTS_TABLE: str = "products"
CLUSTERS_TABLE: str = "product_clusters"

# --- Mart tables (the mart <-> model interface) -----------------------------
FEATURES_TABLE: str = "product_features"      # mart output -> model input
PREDICTIONS_TABLE: str = "model_predictions"  # model output -> mart input

# --- Columns ----------------------------------------------------------------
ID_COLUMN: str = "code"
CLUSTER_COLUMN: str = "cluster"
RUN_TS_COLUMN: str = "run_ts"
FEATURES_COLUMN: str = "features"  # preprocessed feature vector (list<double>)

FEATURE_COLUMNS: List[str] = [
    "energy_100g",
    "fat_100g",
    "saturated_fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "proteins_100g",
    "salt_100g",
    "fiber_100g",
]

CSV_TO_CANONICAL: Dict[str, str] = {
    "energy_100g": "energy_100g",
    "fat_100g": "fat_100g",
    "saturated-fat_100g": "saturated_fat_100g",
    "carbohydrates_100g": "carbohydrates_100g",
    "sugars_100g": "sugars_100g",
    "proteins_100g": "proteins_100g",
    "salt_100g": "salt_100g",
    "fiber_100g": "fiber_100g",
}

CSV_ID_COLUMN: str = "code"

# Columns the model reads from the mart (id + preprocessed feature vector).
FEATURE_INPUT_COLUMNS: List[str] = [ID_COLUMN, FEATURES_COLUMN]
# Columns the model writes back to the mart.
PREDICTION_COLUMNS: List[str] = [ID_COLUMN, CLUSTER_COLUMN]
# Final result columns the mart ships to the source.
RESULT_COLUMNS: List[str] = [ID_COLUMN, CLUSTER_COLUMN, RUN_TS_COLUMN]


def source_columns() -> List[str]:
    """Columns of the raw source table (id + raw features)."""
    return [ID_COLUMN] + FEATURE_COLUMNS
