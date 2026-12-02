from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import GEMINI_EMBEDDING_MODEL, GOOGLE_API_KEY, PGVECTOR_DB_URL, POLICY_PATH

_COLLECTION_NAME = "leave_policy"
_vector_store: PGVector | None = None


def _get_vector_store() -> PGVector:
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    embeddings = GoogleGenerativeAIEmbeddings(
        model=GEMINI_EMBEDDING_MODEL,
        google_api_key=GOOGLE_API_KEY,
    )
    store = PGVector(
        embeddings=embeddings,
        collection_name=_COLLECTION_NAME,
        connection=PGVECTOR_DB_URL,
        use_jsonb=True,
    )

    # Index leave_policy.md once if the pgvector collection is empty
    if not store.similarity_search("leave policy", k=1):
        policy_text = POLICY_PATH.read_text(encoding="utf-8")
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=80,
            separators=["\n## ", "\n- ", "\n", " "],
        )
        docs = splitter.create_documents(
            [policy_text],
            metadatas=[{"source": POLICY_PATH.name}],
        )
        store.add_documents(docs)

    _vector_store = store
    return _vector_store


def retrieve_policy(query: str, k: int = 4) -> list[str]:
    """Retrieve the top-k relevant chunks from the embedded leave policy."""
    docs = _get_vector_store().similarity_search(query, k=k)
    return [doc.page_content for doc in docs]

