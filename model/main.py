"""Clustering model entrypoint (Lab 7: talks only to the data mart).

The mart delivers already-preprocessed feature vectors, so the model does no
cleaning or feature engineering of its own. On every run it:
  1. reads preprocessed feature vectors from the mart (product_features);
  2. runs k-means;
  3. writes the per-product cluster assignment to the mart (model_predictions).

The mart then ships those results to the source. The model never touches the
source tables.
"""

import logging

from pyspark.ml.functions import array_to_vector
from pyspark.sql.functions import col

from src.clustering.kmeans import KMeansClusterer
from src.config import load_config
from src.data import protocol
from src.data.cassandra_io import CassandraIO
from src.spark.session import build_spark_session

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("clustering")


def run() -> None:
    config = load_config()
    spark = build_spark_session(config)
    try:
        io = CassandraIO(spark, config)
        features_df = io.read_features()
        # The mart delivers preprocessed feature vectors as arrays; wrap them
        # into an ML vector column (pure format adaptation, not preprocessing).
        prepared = features_df.withColumn(
            protocol.FEATURES_COLUMN, array_to_vector(col(protocol.FEATURES_COLUMN))
        )
        logger.info("Feature rows read from mart: %d", prepared.count())

        clusterer = KMeansClusterer(config)
        clusterer.fit(prepared)
        predictions = clusterer.transform(prepared)
        logger.info("Cluster sizes: %s", clusterer.cluster_sizes())
        logger.info("Silhouette score: %.4f", clusterer.silhouette(predictions))

        results = predictions.select(protocol.ID_COLUMN, protocol.CLUSTER_COLUMN)
        io.write_predictions(results)
        logger.info(
            "Wrote %d predictions to %s.%s",
            results.count(),
            protocol.KEYSPACE,
            protocol.PREDICTIONS_TABLE,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    run()
