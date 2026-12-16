"""Run: python main.py --ask "What can I cook with paneer and rice?" """
import argparse
import os
from pathlib import Path

from embeddings import KeywordEmbeddings, SemanticEmbeddings, tokenize
from rag import RecipeRAG, answer
from recipes import load_recipes


def main():
    parser = argparse.ArgumentParser(description="Ask questions about your cookbook.")
    parser.add_argument("--data", type=Path,
                        default=Path(__file__).parent / "data" / "sample_recipes.json")
    parser.add_argument("--ask", help="Run a single question instead of interactive mode.")
    parser.add_argument("--semantic", action="store_true", help="Use dense sentence embeddings.")
    parser.add_argument("--embedding-model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--gemini-model", help="Opt into Gemini; requires GEMINI_API_KEY.")
    parser.add_argument("--show-tokens", action="store_true", help="Show word-level debug tokens.")
    parser.add_argument("--min-score", type=float, help="Tune the retrieval cutoff for your data.")
    args = parser.parse_args()
    if args.gemini_model and not os.environ.get("GEMINI_API_KEY"):
        parser.error("Set GEMINI_API_KEY before using --gemini-model.")
    try:
        recipes = load_recipes(args.data)
        embedder = (SemanticEmbeddings(args.embedding_model) if args.semantic
                    else KeywordEmbeddings())
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))
    threshold = args.min_score
    if threshold is None:
        threshold = 0.30 if args.semantic else 0.03
    if not 0 < threshold <= 1:
        parser.error("--min-score must be greater than 0 and at most 1.")
    pipeline = RecipeRAG(recipes, embedder, threshold)

    def reply(question):
        if args.show_tokens:
            print("Word tokens:", tokenize(question))
        matches = pipeline.search(question)
        print(answer(question, matches, args.gemini_model))

    if args.ask is not None:
        if args.ask.strip():
            reply(args.ask)
        else:
            parser.error("--ask cannot be empty.")
        return

    print(f"Loaded {len(recipes)} recipes. Type exit to quit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.casefold() in {"exit", "quit"}:
            break
        if question:
            reply(question)


if __name__ == "__main__":
    main()
