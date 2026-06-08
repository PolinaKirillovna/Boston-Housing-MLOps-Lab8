"""Tests for the model's CassandraIO using mocks (no running Cassandra).

Verify the model reads the mart's product_features and writes model_predictions
with the right format, keyspace, table and write mode.
"""

from unittest.mock import MagicMock

from src.config import load_config
from src.data import protocol
from src.data.cassandra_io import CassandraIO

CASSANDRA_FORMAT = "org.apache.spark.sql.cassandra"


def test_read_features_uses_mart_table():
    spark = MagicMock()
    reader = spark.read.format.return_value
    reader.options.return_value = reader
    loaded = reader.load.return_value

    CassandraIO(spark, load_config()).read_features()

    spark.read.format.assert_called_once_with(CASSANDRA_FORMAT)
    reader.options.assert_called_once_with(
        keyspace=protocol.KEYSPACE, table=protocol.FEATURES_TABLE
    )
    loaded.select.assert_called_once_with(*protocol.FEATURE_INPUT_COLUMNS)


def test_write_predictions_appends_to_predictions_table():
    io = CassandraIO(MagicMock(), load_config())

    df = MagicMock()
    projected = df.select.return_value
    writer = projected.write.format.return_value
    writer.options.return_value = writer
    writer.mode.return_value = writer

    io.write_predictions(df)

    df.select.assert_called_once_with(*protocol.PREDICTION_COLUMNS)
    projected.write.format.assert_called_once_with(CASSANDRA_FORMAT)
    writer.options.assert_called_once_with(
        keyspace=protocol.KEYSPACE, table=protocol.PREDICTIONS_TABLE
    )
    writer.mode.assert_called_once_with("append")
    writer.save.assert_called_once()
