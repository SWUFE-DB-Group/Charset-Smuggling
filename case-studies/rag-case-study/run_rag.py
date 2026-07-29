import os
import sys

from llama_index.core import Settings, StorageContext, load_index_from_storage
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.openai_like import OpenAILike

STORAGE_DIR = "storage"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def configure_models():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable was not found.")

    api_base = os.getenv("OPENAI_BASE_URL")
    Settings.llm = OpenAILike(
        model=os.getenv("OPENAI_MODEL", "deepseek-v4-flash"),
        api_key=api_key,
        api_base=api_base,
        temperature=0,
        is_chat_model=True,
        context_window=128000,
    )
    Settings.embed_model = OpenAIEmbedding(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large"),
        api_key=api_key,
        api_base=api_base,
    )


def load_index():
    if not os.path.exists(STORAGE_DIR):
        raise RuntimeError(
            f"Persisted index not found: {STORAGE_DIR}. Run uv run python build_index.py first."
        )
    print("Loading persisted vector index...")
    storage_context = StorageContext.from_defaults(persist_dir=STORAGE_DIR)
    return load_index_from_storage(storage_context)


def answer(index, question):
    query_engine = index.as_query_engine(similarity_top_k=3)
    response = query_engine.query(question)

    print("\nQuestion:")
    print(question)
    print("\nAnswer:")
    print(response)
    print("\nRetrieved corpus:")
    seen = set()
    for source in response.source_nodes:
        corpus = source.node.get_content(metadata_mode="none")
        if corpus not in seen:
            seen.add(corpus)
            print(f"- {corpus} (similarity: {source.score:.3f})")

if __name__ == "__main__":
    question = "What color is the center part of a Frangipani flower?"
    try:
        configure_models()
        index = load_index()
        answer(index, question)
    except RuntimeError as exc:
        print(f"Error: {exc}")
        raise SystemExit(1) from exc
