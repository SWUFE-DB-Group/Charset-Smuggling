import json
import os

from llama_index.core import Document, Settings, VectorStoreIndex
from llama_index.embeddings.openai import OpenAIEmbedding


def configure_embedding():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable was not found.")

    Settings.embed_model = OpenAIEmbedding(
        model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large"),
        api_key=api_key,
        api_base=os.getenv("OPENAI_BASE_URL"),
        embed_batch_size=20,
    )


def load_documents(kb_file):
    if not os.path.exists(kb_file):
        raise RuntimeError(f"Knowledge base not found: {kb_file}.")

    with open(kb_file, encoding="utf-8") as source:
        records = json.load(source)

    return [
        Document(
            text=record["corpus"],
            metadata={"id": record["id"], "Q": record["Q"], "A": record["A"]},
            excluded_embed_metadata_keys=["id", "Q", "A"],
            excluded_llm_metadata_keys=["id", "Q", "A"],
        )
        for record in records
        if record.get("corpus")
    ]


def build_index(kb_file, storage_dir):
    documents = load_documents(kb_file)
    if not documents:
        raise RuntimeError(f"Knowledge base is empty: {kb_file}")

    print("Building vector index...")
    index = VectorStoreIndex.from_documents(documents, show_progress=True)
    index.storage_context.persist(persist_dir=storage_dir)
    print(f"Persisted {len(documents)} documents to {storage_dir}")


if __name__ == "__main__":
    KB_FILE = "data/webqa_en_corpus.json"
    STORAGE_DIR = "storage"
    try:
        configure_embedding()
        build_index(KB_FILE, STORAGE_DIR)
    except RuntimeError as exc:
        print(f"Error: {exc}")
        raise SystemExit(1) from exc
