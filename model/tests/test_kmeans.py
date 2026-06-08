"""Tests for the k-means clusterer.

The model receives already-assembled feature vectors from the mart, so the test
builds vectors directly (via array_to_vector) instead of running preprocessing.
"""

from pyspark.ml.functions import array_to_vector
from pyspark.sql.functions import col

from src.clustering.kmeans import KMeansClusterer
from src.config import load_config
from src.data import protocol


def _vector_df(spark, rows):
    df = spark.createDataFrame(rows, [protocol.ID_COLUMN, protocol.FEATURES_COLUMN])
    return df.withColumn(
        protocol.FEATURES_COLUMN, array_to_vector(col(protocol.FEATURES_COLUMN))
    )


def test_kmeans_fit_and_sizes(spark):
    n = len(protocol.FEATURE_COLUMNS)
    rows = [(f"a{i}", [1.0] * n) for i in range(10)]
    rows += [(f"b{i}", [100.0] * n) for i in range(10)]
    df = _vector_df(spark, rows)

    clusterer = KMeansClusterer(load_config())
    clusterer.k = 2
    clusterer.fit(df)
    predictions = clusterer.transform(df)

    assert predictions.count() == 20
    assert protocol.CLUSTER_COLUMN in predictions.columns
    assert len(clusterer.cluster_sizes()) == 2
    assert sum(clusterer.cluster_sizes()) == 20
