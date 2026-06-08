# --- Build stage: compile the Scala mart into a thin jar -------------------
FROM sbtscala/scala-sbt:eclipse-temurin-jammy-11.0.17_8_1.9.3_2.12.18 AS build
WORKDIR /build
COPY project/build.properties project/
COPY build.sbt .
RUN sbt update
COPY src ./src
RUN sbt package && cp target/scala-2.12/*.jar /build/mart.jar

# --- Runtime stage: Spark + baked Cassandra connector ----------------------
FROM apache/spark:3.5.3
USER root
ENV CASSANDRA_CONNECTOR_VERSION=3.5.1
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fSL -o "/opt/spark/jars/spark-cassandra-connector-assembly_2.12-${CASSANDRA_CONNECTOR_VERSION}.jar" \
       "https://repo1.maven.org/maven2/com/datastax/spark/spark-cassandra-connector-assembly_2.12/${CASSANDRA_CONNECTOR_VERSION}/spark-cassandra-connector-assembly_2.12-${CASSANDRA_CONNECTOR_VERSION}.jar"
COPY --from=build /build/mart.jar /opt/app/mart.jar
USER 185
ENTRYPOINT ["/opt/spark/bin/spark-submit", \
    "--master", "local[2]", \
    "--conf", "spark.cassandra.connection.host=cassandra", \
    "--conf", "spark.sql.shuffle.partitions=8", \
    "--class", "com.off.mart.Mart", \
    "/opt/app/mart.jar"]
CMD ["prepare"]
