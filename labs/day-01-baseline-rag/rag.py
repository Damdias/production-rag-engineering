import json
from pathlib import Path
from time import perf_counter
from typing import TypedDict
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parent


class Policy(TypedDict):
    id: str
    title: str
    text: str


def load_documents() -> list[Document]:
    path = BASE_DIR / "data" / "policy.json"

    records: list[Policy] = json.loads(path.read_text(encoding="utf-8"))

    return [
        Document(
            page_content=f"{item["title"]} \n {item['text']}",
            metadata={"document_id": item["id"], "title": item["title"], "chunk_id": 0},
        )
        for item in records
    ]


def build_index() -> InMemoryVectorStore:
    documents = load_documents()

    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=40)

    chunks = splitter.split_documents(documents)

    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = f"{chunk.metadata["document_id"]}-{index}"

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    store = InMemoryVectorStore(embedding=embeddings)
    store.add_documents(chunks)
    print(f"Indexed {len(chunks)} chunks")
    return store


def retrieve(store: InMemoryVectorStore, question: str, k: int = 3) -> dict:
    if not question.strip():
        raise ValueError("Question cannot be empty")

    if k < 1:
        raise ValueError("k must be greater than zero")

    start = perf_counter()

    results = store.similarity_search_with_score(query=question, k=k)

    elapsed_ms = (perf_counter() - start) * 1000
    return {
        "question": question,
        "latency_ms": elapsed_ms,
        "results": [
            {
                "document_id": doc.metadata["document_id"],
                "chunk_id": doc.metadata["chunk_id"],
                "text": doc.page_content,
                "score": float(score),
            }
            for doc, score in results
        ],
    }


if __name__ == "__main__":
    store = build_index()

    result = retrieve(
        store,
        "How many days of annual leave do I receive?",
        k=2,
    )

    print(json.dumps(result, indent=2))
