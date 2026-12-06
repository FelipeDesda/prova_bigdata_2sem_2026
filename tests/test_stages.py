import csv
import json

from src.stages import dw, nlp, nosql, viz, wordcount


def test_wordcount_sort_and_case(tmp_path):
    source, output = tmp_path / "titles.txt", tmp_path / "out.csv"
    source.write_text("A b a\nb\n", encoding="utf-8")
    wordcount(source, output)
    assert list(csv.reader(output.open(encoding="utf-8"))) == [
        ["word", "count"], ["b", "2"], ["A", "1"], ["a", "1"]
    ]


def test_nosql_outputs_sorted_category_keys(tmp_path):
    source, output = tmp_path / "products.json", tmp_path / "out.json"
    source.write_text(
        '[{"product_id":"2","category":"z","brand":"b","price":"1","title":"x"},'
        '{"product_id":"3","category":"a","brand":"b","price":"2","title":"y"}]',
        encoding="utf-8",
    )
    nosql(source, output)
    assert json.loads(output.read_text(encoding="utf-8")) == {"a": 1, "z": 1}


def test_nlp_counts_tokens_and_resolves_tie_as_neutral(tmp_path):
    source, output = tmp_path / "reviews.jsonl", tmp_path / "out.csv"
    source.write_text(
        '{"review_id":"b","text":"excelente ruim"}\n'
        '{"review_id":"a","text":"Muito bom"}\n',
        encoding="utf-8",
    )
    nlp(source, output)
    assert list(csv.reader(output.open(encoding="utf-8"))) == [
        ["review_id", "tokens", "sentiment"], ["a", "2", "pos"], ["b", "2", "neu"]
    ]


def test_dw_and_viz_rank_and_share(tmp_path):
    source, ranked, dashboard = (
        tmp_path / "revenue.csv", tmp_path / "rank.csv", tmp_path / "dashboard.csv"
    )
    source.write_text(
        "category,revenue\nb,10\na,10\nc,5\n", encoding="utf-8"
    )
    dw(source, ranked)
    viz(ranked, dashboard)
    assert list(csv.reader(ranked.open(encoding="utf-8"))) == [
        ["category", "revenue", "rank"], ["a", "10.00", "1"],
        ["b", "10.00", "2"], ["c", "5.00", "3"]
    ]
    assert list(csv.reader(dashboard.open(encoding="utf-8")))[1:] == [
        ["a", "10.00", "1", "40.00"], ["b", "10.00", "2", "40.00"],
        ["c", "5.00", "3", "20.00"]
    ]
