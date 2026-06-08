"""Tests for the model <-> mart <-> source protocol definition."""

from src.data import protocol


def test_feature_columns_are_cql_safe():
    assert all("-" not in c for c in protocol.FEATURE_COLUMNS)
    assert len(protocol.FEATURE_COLUMNS) == 8


def test_mart_interface_tables_distinct_from_source():
    # The model talks to mart tables, never the source tables directly.
    mart = {protocol.FEATURES_TABLE, protocol.PREDICTIONS_TABLE}
    source = {protocol.PRODUCTS_TABLE, protocol.CLUSTERS_TABLE}
    assert mart.isdisjoint(source)


def test_feature_input_and_prediction_columns():
    assert protocol.FEATURE_INPUT_COLUMNS == [protocol.ID_COLUMN, protocol.FEATURES_COLUMN]
    assert protocol.PREDICTION_COLUMNS == [protocol.ID_COLUMN, protocol.CLUSTER_COLUMN]


def test_csv_mapping_targets_canonical_features():
    assert set(protocol.CSV_TO_CANONICAL.values()) == set(protocol.FEATURE_COLUMNS)
    assert protocol.CSV_TO_CANONICAL["saturated-fat_100g"] == "saturated_fat_100g"
