name := "openfoodfacts-mart"
version := "0.1.0"
scalaVersion := "2.12.18"

val sparkVersion = "3.5.3"

// Spark and the Cassandra connector are provided by the runtime image
// (spark base image + the connector jar baked into $SPARK_HOME/jars), so the
// produced jar is thin (mart classes only).
libraryDependencies ++= Seq(
  "org.apache.spark"   %% "spark-sql"                 % sparkVersion % "provided",
  "org.apache.spark"   %% "spark-mllib"               % sparkVersion % "provided",
  "com.datastax.spark" %% "spark-cassandra-connector" % "3.5.1"      % "provided"
)
