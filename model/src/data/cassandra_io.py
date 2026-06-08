"""Cassandra access for the model, limited to the mart's interface tables.

In Lab 7 the model no longer reads the raw source or writes the final results:
it reads preprocessed feature vectors from the mart's ``product_features`` table
and writes its cluster assignments to the mart's ``model_predictions`` table.
The mart is responsible for talking to the source.
"""

from configparser import ConfigParser
from typing import Optional

from pyspark.sql import DataFrame, SparkSession

from src.config import load_config
from src.data import protocol

_CASSANDRA_FORMAT = "org.apache.spark.sql.cassandra"


class CassandraIO:
    """Reads mart features from / writes model predictions to Cassandra."""

    def __init__(self, spark: SparkSession, config: Optional[ConfigParser] = None) -> None:
        self.spark = spark
        self.config = config or load_config()

    def read_features(self) -> DataFrame:
        """Read preprocessed feature vectors produced by the mart."""
        df = (
            self.spark.read.format(_CASSANDRA_FORMAT)
            .options(keyspace=protocol.KEYSPACE, table=protocol.FEATURES_TABLE)
            .load()
        )
        return df.select(*protocol.FEATURE_INPUT_COLUMNS)

    def write_predictions(self, df: DataFrame) -> None:
        """Write cluster assignments back to the mart's inbox table."""
        (
            df.select(*protocol.PREDICTION_COLUMNS)
            .write.format(_CASSANDRA_FORMAT)
            .options(keyspace=protocol.KEYSPACE, table=protocol.PREDICTIONS_TABLE)
            .mode("append")
            .save()
        )
