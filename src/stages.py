import csv
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from src.catalog import parse_catalog, print_catalog


POSITIVE = set(
    "excelente adorei recomendo otima rapida satisfeito perfeito funcionou bem "
    "gostei muito bastante super qualidade".split()
)
NEGATIVE = set(
    "pessimo quebrou nao ruim defeito horrivel decepcionado fraco perda".split()
)


def write_csv(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def wordcount(source, output):
    counts = Counter()
    with open(source, encoding="utf-8") as stream:
        for line in stream:
            for word in line.split():
                counts[word] += 1
    rows = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    write_csv(output, ("word", "count"), rows)


def nosql(source, output):
    catalog = parse_catalog(Path(source).read_text(encoding="utf-8"))
    # Map de documentos por categoria: a categoria é chave de partição para a agregação.
    by_category = defaultdict(list)
    for product in catalog:
        by_category[product["category"]].append(product)
    result = {category: len(by_category[category]) for category in sorted(by_category)}
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )


def rdd(source, output):
    from pyspark import SparkConf, SparkContext

    conf = SparkConf().setAppName("MercadoFacilRDD").setMaster("local[*]")
    sc = SparkContext.getOrCreate(conf)
    sc.setLogLevel("ERROR")
    try:
        totals = (
            sc.textFile(str(source))
            .map(json.loads)
            .filter(lambda event: event["event_type"] == "purchase")
            .map(lambda event: (int(event["user_id"]), float(event["price"])))
            .reduceByKey(lambda left, right: left + right)
            .collect()
        )
        rows = [(user, f"{revenue:.2f}") for user, revenue in sorted(totals)]
        write_csv(output, ("user_id", "revenue"), rows)
    finally:
        sc.stop()


def sql(source, output):
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName("MercadoFacilSQL")
        .master("local[*]")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    try:
        root = Path(source)
        spark.read.parquet(str(root / "events.parquet")).createOrReplaceTempView("events")
        spark.read.parquet(str(root / "products.parquet")).createOrReplaceTempView(
            "products"
        )
        result = spark.sql(
            """
            SELECT p.category AS category, SUM(e.price) AS revenue
            FROM events e
            JOIN products p ON e.product_id = p.product_id
            WHERE e.event_type = 'purchase'
            GROUP BY p.category
            ORDER BY p.category
            """
        ).collect()
        rows = [(row.category, f"{row.revenue:.2f}") for row in result]
        write_csv(output, ("category", "revenue"), rows)
    finally:
        spark.stop()


def stream(source, output):
    """Consume JSONL as a Spark Structured Streaming file source."""
    from pyspark.sql import SparkSession
    from pyspark.sql.functions import col
    with tempfile.TemporaryDirectory(prefix="mercado-stream-") as temp_dir:
        stream_dir = Path(temp_dir) / "in"
        stream_dir.mkdir()
        shutil.copyfile(source, stream_dir / "events.jsonl")
        spark = (
            SparkSession.builder.appName("MercadoFacilStream")
            .master("local[*]")
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("ERROR")
        counts = Counter()
        try:
            events = (
                spark.readStream.format("text")
                .load(str(stream_dir))
            )

            def accumulate(batch, _batch_id):
                for row in batch.select(col("value")).toLocalIterator():
                    event = json.loads(row.value)
                    counts[event["event_type"]] += 1

            query = (
                events.writeStream.foreachBatch(accumulate)
                .outputMode("append")
                .trigger(availableNow=True)
                .start()
            )
            query.awaitTermination()
        finally:
            spark.stop()
    write_csv(
        output,
        ("event_type", "count"),
        [(kind, counts[kind]) for kind in sorted(counts)],
    )


def ml(source, output):
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.tree import DecisionTreeClassifier

    frame = pd.read_parquet(source)
    features = frame[["price", "price_ratio", "user_bucket"]]
    label = frame["converteu"]
    x_train, x_test, y_train, y_test = train_test_split(
        features, label, test_size=0.3, random_state=42, shuffle=True
    )
    model = DecisionTreeClassifier(random_state=42)
    model.fit(x_train, y_train)
    accuracy = round(float(model.score(x_test, y_test)), 4)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps({"accuracy": accuracy}, sort_keys=True) + "\n", encoding="utf-8"
    )


def nlp(source, output):
    rows = []
    with open(source, encoding="utf-8") as stream:
        for line in stream:
            review = json.loads(line)
            tokens = review["text"].split()
            normalized = [token.lower() for token in tokens]
            positive = sum(token in POSITIVE for token in normalized)
            negative = sum(token in NEGATIVE for token in normalized)
            sentiment = "pos" if positive > negative else "neg" if negative > positive else "neu"
            rows.append((review["review_id"], len(tokens), sentiment))
    write_csv(output, ("review_id", "tokens", "sentiment"), sorted(rows))


def dw(source, output):
    with open(source, encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream))
    entries.sort(key=lambda row: (-float(row["revenue"]), row["category"]))
    rows = [
        (row["category"], f"{float(row['revenue']):.2f}", rank)
        for rank, row in enumerate(entries[:5], start=1)
    ]
    write_csv(output, ("category", "revenue", "rank"), rows)


def viz(source, output):
    with open(source, encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream))
    total = sum(float(row["revenue"]) for row in entries)
    rows = [
        (
            row["category"],
            f"{float(row['revenue']):.2f}",
            int(row["rank"]),
            f"{(float(row['revenue']) / total * 100 if total else 0):.2f}",
        )
        for row in sorted(entries, key=lambda row: int(row["rank"]))
    ]
    write_csv(output, ("category", "revenue", "rank", "pct_share"), rows)


def pipeline(source, output):
    source = Path(source)
    with tempfile.TemporaryDirectory(prefix="mercado-pipeline-") as temp:
        temp = Path(temp)
        paths = {name: temp / name for name in (
            "wordcount.csv", "event_counts.csv", "catalog_query.json",
            "revenue_by_user.csv", "revenue_by_category.csv", "ml_metrics.json",
            "sentiment.csv", "top_categories.csv", "dashboard_dataset.csv",
        )}
        wordcount(source / "titles.txt", temp / "wordcount.csv")
        stream(source / "events.jsonl", paths["event_counts.csv"])
        nosql(source / "products.json", paths["catalog_query.json"])
        rdd(source / "events.jsonl", paths["revenue_by_user.csv"])
        sql(source, paths["revenue_by_category.csv"])
        ml(source / "features.parquet", paths["ml_metrics.json"])
        nlp(source / "reviews.jsonl", paths["sentiment.csv"])
        dw(paths["revenue_by_category.csv"], paths["top_categories.csv"])
        viz(paths["top_categories.csv"], paths["dashboard_dataset.csv"])

        with open(paths["event_counts.csv"], encoding="utf-8", newline="") as stream_file:
            event_counts = {row["event_type"]: int(row["count"]) for row in csv.DictReader(stream_file)}
        products_by_category = json.loads(paths["catalog_query.json"].read_text(encoding="utf-8"))
        with open(paths["revenue_by_user.csv"], encoding="utf-8", newline="") as stream_file:
            user_count = sum(1 for _ in csv.DictReader(stream_file))
        with open(paths["top_categories.csv"], encoding="utf-8", newline="") as stream_file:
            ranked_categories = [row["category"] for row in csv.DictReader(stream_file)]
        accuracy = json.loads(paths["ml_metrics.json"].read_text(encoding="utf-8"))["accuracy"]
        sentiments = Counter()
        with open(paths["sentiment.csv"], encoding="utf-8", newline="") as stream_file:
            for row in csv.DictReader(stream_file):
                sentiments[row["sentiment"]] += 1
        summary = {
            "event_counts": event_counts,
            "products_por_categoria": products_by_category,
            "usuarios_com_receita": user_count,
            "categorias_ranqueadas": ranked_categories,
            "top_category": ranked_categories[0] if ranked_categories else None,
            "ml_accuracy": accuracy,
            "sentiment_counts": {key: sentiments[key] for key in ("neg", "neu", "pos")},
        }
    Path(output).write_text(
        json.dumps(summary, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )


def api(source, port):
    from src.api import serve

    serve(source, port)
