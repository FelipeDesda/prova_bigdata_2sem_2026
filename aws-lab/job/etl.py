import argparse
import sys

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    concat_ws,
    count,
    countDistinct,
    lit,
    sum as spark_sum,
    when,
)
from pyspark.sql.types import DoubleType, IntegerType, LongType, StringType


VALID_EVENT_TYPES = ("view", "add_to_cart", "purchase")


def _read_inputs(spark, input_root):
    events = spark.read.json(f"{input_root.rstrip('/')}/events.jsonl")
    products = spark.read.option("multiLine", "true").json(
        f"{input_root.rstrip('/')}/products.json"
    )
    return events, products


def _invalid_reason(df, checks):
    reasons = [when(condition, lit(message)) for condition, message in checks]
    return concat_ws("|", *reasons)


def run(spark, input_root, output_root):
    raw_events, raw_products = _read_inputs(spark, input_root)
    events = (
        raw_events.withColumn("event_id", col("event_id").cast(StringType()))
        .withColumn("user_id", col("user_id").cast(LongType()))
        .withColumn("product_id", col("product_id").cast(LongType()))
        .withColumn("event_type", col("event_type").cast(StringType()))
        .withColumn("price", col("price").cast(DoubleType()))
        .withColumn("ts", col("ts").cast(LongType()))
    )
    duplicate_ids = (
        events.groupBy("event_id").agg(count(lit(1)).alias("_n"))
        .filter(col("_n") > 1)
        .select("event_id")
    )
    events = events.join(duplicate_ids.withColumn("_duplicate", lit(True)), "event_id", "left")
    event_reason = _invalid_reason(
        events,
        [
            (col("event_id").isNull(), "null_event_id"),
            (col("user_id").isNull(), "invalid_user_id"),
            (col("product_id").isNull(), "invalid_product_id"),
            (col("event_type").isNull(), "null_event_type"),
            (~col("event_type").isin(*VALID_EVENT_TYPES), "event_type_out_of_domain"),
            (col("price").isNull(), "invalid_price_type"),
            (col("price") <= 0, "price_not_positive"),
            (col("ts").isNull(), "invalid_ts"),
            (col("_duplicate").isNotNull(), "duplicate_event_id"),
        ],
    )
    events = events.withColumn("motivo", event_reason)
    valid_events = events.filter(col("motivo") == "").drop("motivo", "_duplicate")
    rejected_events = events.filter(col("motivo") != "").drop("_duplicate")

    products = (
        raw_products.withColumn("product_id", col("product_id").cast(LongType()))
        .withColumn("category", col("category").cast(StringType()))
        .withColumn("brand", col("brand").cast(StringType()))
        .withColumn("price", col("price").cast(DoubleType()))
        .withColumn("title", col("title").cast(StringType()))
    )
    product_reason = _invalid_reason(
        products,
        [
            (col("product_id").isNull(), "invalid_product_id"),
            (col("category").isNull(), "null_category"),
            (col("brand").isNull(), "null_brand"),
            (col("price").isNull() | (col("price") <= 0), "invalid_price"),
            (col("title").isNull(), "null_title"),
        ],
    )
    products = products.withColumn("motivo", product_reason)
    valid_products = products.filter(col("motivo") == "").drop("motivo")
    rejected_products = products.filter(col("motivo") != "")

    output_root = output_root.rstrip("/")
    valid_events.write.mode("overwrite").parquet(f"{output_root}/silver/events")
    valid_products.write.mode("overwrite").parquet(f"{output_root}/silver/products")
    rejected_events.write.mode("overwrite").parquet(
        f"{output_root}/quarantine/events"
    )
    rejected_products.write.mode("overwrite").parquet(
        f"{output_root}/quarantine/products"
    )

    valid_events.createOrReplaceTempView("events")
    valid_products.createOrReplaceTempView("products")
    revenue = spark.sql(
        """
        SELECT p.category, ROUND(SUM(e.price), 2) AS revenue
        FROM events e JOIN products p ON e.product_id = p.product_id
        WHERE e.event_type = 'purchase'
        GROUP BY p.category
        """
    )
    counts = spark.sql(
        "SELECT event_type, COUNT(*) AS event_count FROM events GROUP BY event_type"
    )
    revenue.write.mode("overwrite").parquet(f"{output_root}/gold/revenue_by_category")
    counts.write.mode("overwrite").parquet(f"{output_root}/gold/event_counts")


def main():
    if "--local-input" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--local-input", required=True)
        parser.add_argument("--local-output", required=True)
        args = parser.parse_args()
        spark = SparkSession.builder.appName("MercadoFacilLocalETL").master("local[*]").getOrCreate()
        spark.sparkContext.setLogLevel("ERROR")
        try:
            run(spark, args.local_input, args.local_output)
        finally:
            spark.stop()
        return

    from awsglue.utils import getResolvedOptions

    args = getResolvedOptions(sys.argv, ["JOB_NAME", "INPUT_PREFIX", "OUTPUT_PREFIX"])
    spark = SparkSession.builder.appName(args["JOB_NAME"]).getOrCreate()
    run(spark, args["INPUT_PREFIX"], args["OUTPUT_PREFIX"])


if __name__ == "__main__":
    main()
