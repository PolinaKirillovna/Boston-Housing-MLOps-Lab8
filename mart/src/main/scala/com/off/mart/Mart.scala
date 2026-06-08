package com.off.mart

import org.apache.spark.ml.feature.{StandardScaler, VectorAssembler}
import org.apache.spark.ml.functions.vector_to_array
import org.apache.spark.sql.functions.{col, current_timestamp}
import org.apache.spark.sql.{DataFrame, SparkSession}

/** Data mart (Scala/Spark) sitting between the model and the Cassandra source.
  *
  *  - `prepare`: query the source (`products`), run all preprocessing
  *    (cleaning, outlier filtering, standardization) and store ready feature
  *    vectors in `product_features` for the model to consume.
  *  - `publish`: take the model's output from `model_predictions` and ship it
  *    to the source's `product_clusters` table.
  *
  * The model thus never talks to the source directly, only to the mart tables.
  */
object Mart {

  private val CassandraFormat = "org.apache.spark.sql.cassandra"

  def main(args: Array[String]): Unit = {
    val mode = if (args.nonEmpty) args(0) else "prepare"
    val spark = SparkSession
      .builder()
      .appName(s"openfoodfacts-mart-$mode")
      .getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try {
      mode match {
        case "prepare" => prepare(spark)
        case "publish" => publish(spark)
        case other =>
          throw new IllegalArgumentException(
            s"Unknown mode: $other (expected 'prepare' or 'publish')"
          )
      }
    } finally {
      spark.stop()
    }
  }

  private def readTable(spark: SparkSession, table: String): DataFrame =
    spark.read
      .format(CassandraFormat)
      .options(Map("keyspace" -> Protocol.Keyspace, "table" -> table))
      .load()

  private def writeTable(df: DataFrame, table: String): Unit =
    df.write
      .format(CassandraFormat)
      .options(Map("keyspace" -> Protocol.Keyspace, "table" -> table))
      .mode("append")
      .save()

  /** Read the source, preprocess, and store feature vectors for the model. */
  def prepare(spark: SparkSession): Unit = {
    val products =
      readTable(spark, Protocol.ProductsTable)
        .select(Protocol.IdColumn, Protocol.FeatureColumns: _*)

    // Clean: drop rows missing id/features, keep finite values in a plausible range.
    val nonNull = products.na.drop(Protocol.IdColumn +: Protocol.FeatureColumns)
    val cleaned = Protocol.FeatureColumns.foldLeft(nonNull) { (df, c) =>
      df.filter(col(c) >= 0.0 && col(c) <= Protocol.MaxPlausibleValue)
    }

    // Assemble + standardize the features (this is the preprocessing the model
    // used to do; in Lab 7 it lives here, in the mart).
    val assembler = new VectorAssembler()
      .setInputCols(Protocol.FeatureColumns.toArray)
      .setOutputCol("raw_features")
      .setHandleInvalid("skip")
    val scaler = new StandardScaler()
      .setInputCol("raw_features")
      .setOutputCol(Protocol.FeaturesColumn)
      .setWithMean(true)
      .setWithStd(true)

    val assembled = assembler.transform(cleaned)
    val scaled = scaler.fit(assembled).transform(assembled)

    // Store the scaled vector as an array<double> (Cassandra list<double>).
    val features = scaled.select(
      col(Protocol.IdColumn),
      vector_to_array(col(Protocol.FeaturesColumn)).alias(Protocol.FeaturesColumn)
    )

    val count = features.count()
    writeTable(features, Protocol.FeaturesTable)
    println(s"[mart prepare] wrote $count feature rows to ${Protocol.FeaturesTable}")
  }

  /** Ship the model's predictions to the source's results table. */
  def publish(spark: SparkSession): Unit = {
    val predictions =
      readTable(spark, Protocol.PredictionsTable)
        .select(Protocol.IdColumn, Protocol.ClusterColumn)

    val results = predictions.withColumn(Protocol.RunTsColumn, current_timestamp())

    val count = results.count()
    writeTable(results, Protocol.ClustersTable)
    println(s"[mart publish] shipped $count results to ${Protocol.ClustersTable}")
  }
}
