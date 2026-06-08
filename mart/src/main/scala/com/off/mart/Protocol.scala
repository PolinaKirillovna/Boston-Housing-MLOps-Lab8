package com.off.mart

/** Single source of truth for the mart's data contract (mirrors the Python
  * `protocol.py`). Identifiers are valid CQL names so they map 1:1 to Cassandra.
  */
object Protocol {
  val Keyspace = "openfoodfacts"

  // Source tables (owned by the source; touched only by the mart).
  val ProductsTable = "products"
  val ClustersTable = "product_clusters"

  // Mart tables (the mart <-> model interface).
  val FeaturesTable = "product_features"
  val PredictionsTable = "model_predictions"

  // Columns.
  val IdColumn = "code"
  val ClusterColumn = "cluster"
  val RunTsColumn = "run_ts"
  val FeaturesColumn = "features"

  // Numeric features used for clustering, as stored in Cassandra.
  val FeatureColumns: Seq[String] = Seq(
    "energy_100g",
    "fat_100g",
    "saturated_fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "proteins_100g",
    "salt_100g",
    "fiber_100g"
  )

  // Plausible per-100g upper bound; values outside [0, max] are noise.
  val MaxPlausibleValue = 10000.0
}
