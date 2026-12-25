import argparse
import json
from .settings import OUT, save_json


def main():
    parser = argparse.ArgumentParser(description="Project 01 / Dương Diabetes Lab")
    parser.add_argument(
        "command",
        choices=[
            "prepare",
            "eda",
            "train",
            "explain",
            "knowledge",
            "download-models",
            "evaluate",
            "demo",
            "serve",
            "notebooks",
            "doctor",
            "neo4j",
            "export-cypher",
            "evaluate-mas",
        ],
    )
    parser.add_argument("--question", default="Triệu chứng tiểu đường tuýp 2 là gì?")
    parser.add_argument("--profile")
    parser.add_argument(
        "--backend", choices=["transformers", "ollama", "offline"], default=None
    )
    parser.add_argument("--reference")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.command == "prepare":
        from .provenance import prepare

        result = prepare(args.reference)
    elif args.command == "eda":
        from .learning.train import eda

        result = eda()
    elif args.command == "train":
        from .learning.train import train_all

        result = train_all()
    elif args.command == "explain":
        from .learning.diagnostics import diagnostics

        result = diagnostics()
    elif args.command == "knowledge":
        from .knowledge.pipeline import build_knowledge

        result = build_knowledge()
    elif args.command == "download-models":
        from .agents.language import download_models

        result = download_models()
    elif args.command == "demo":
        from .agents.workflow import Coordinator

        profile = (
            json.loads(open(args.profile, encoding="utf-8").read())
            if args.profile
            else {}
        )
        result = Coordinator(backend=args.backend).run(args.question, profile)
        save_json(OUT / "last_demo.json", result)
    elif args.command == "evaluate":
        from .evaluation.benchmark import benchmark

        result = benchmark(
            backend=args.backend or ("transformers" if args.live else "offline"),
            limit=args.limit,
        )
    elif args.command == "serve":
        from .interface.server import create_app

        create_app().run(host="127.0.0.1", port=8051, debug=False)
        return
    elif args.command == "notebooks":
        from .notebooks import build_notebooks

        result = build_notebooks()
    elif args.command == "export-cypher":
        from .knowledge.cypher import export_cypher

        result = export_cypher()
    elif args.command == "evaluate-mas":
        from .evaluation.mas import evaluate_mas

        result = evaluate_mas(args.backend or "offline", args.limit)
    elif args.command == "neo4j":
        from .knowledge.neo4j_store import publish

        result = publish()
    else:
        from .agents.language import status

        result = status(backend=args.backend)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
