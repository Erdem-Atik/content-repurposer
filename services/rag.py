import chromadb
from chromadb.utils import embedding_functions

# Persistent local vector store — data survives restarts, stored in ./chroma_store
chroma_client = chromadb.PersistentClient(path="./chroma_store")

# ChromaDB's built-in embedding model — no external API call needed
embedding_fn = embedding_functions.DefaultEmbeddingFunction()

collection = chroma_client.get_or_create_collection(
    name="video_transcripts",
    embedding_function=embedding_fn
)

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    # Split the transcript into overlapping chunks so retrieval can find
    # relevant sections without needing the full transcript every time
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks

def index_transcript(video_id: str, transcript: str):
    # Break the transcript into chunks and store each with its embedding
    chunks = chunk_text(transcript)
    ids = [f"{video_id}_{i}" for i in range(len(chunks))]
    metadatas = [{"video_id": video_id} for _ in chunks]
    collection.upsert(documents=chunks, ids=ids, metadatas=metadatas)

def retrieve_relevant_chunks(video_id: str, question: str, n_results: int = 3) -> list[str]:
    # DEBUG: check what's actually stored for this video_id, regardless of query
    debug_check = collection.get(where={"video_id": video_id})
    print(f"[DEBUG] video_id='{video_id}' — stored chunks found: {len(debug_check['ids'])}")

    results = collection.query(
        query_texts=[question],
        n_results=n_results,
        where={"video_id": video_id}
    )
    print(f"[DEBUG] query returned: {results['documents']}")
    return results["documents"][0] if results["documents"] else []