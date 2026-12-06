import argparse
from pathlib import Path

from src import stages


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=(
            "wordcount", "stream", "nosql", "rdd", "sql", "ml", "nlp",
            "dw", "viz", "pipeline", "api",
        ),
    )
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.stage == "api":
        if args.output is not None:
            parser.error("api não aceita --output")
        if not Path(args.input).is_dir():
            parser.error("api requer --input como diretório")
        if not 1 <= args.port <= 65535:
            parser.error("--port deve estar entre 1 e 65535")
        stages.api(args.input, args.port)
    else:
        if args.output is None:
            parser.error("este estágio exige --output")
        if args.stage in ("sql", "pipeline") and not Path(args.input).is_dir():
            parser.error(f"{args.stage} requer --input como diretório")
        dispatch = {
            "wordcount": stages.wordcount,
            "stream": stages.stream,
            "nosql": stages.nosql,
            "rdd": stages.rdd,
            "sql": stages.sql,
            "ml": stages.ml,
            "nlp": stages.nlp,
            "dw": stages.dw,
            "viz": stages.viz,
            "pipeline": stages.pipeline,
        }
        dispatch[args.stage](args.input, args.output)


if __name__ == "__main__":
    main()
