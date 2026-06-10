"""
Embedding Service
=================
Uses the EXACT same model used during data ingestion (ingest.py):
  SentenceTransformer('all-MiniLM-L6-v2') -> 384-dimensional vectors

This guarantees cosine similarity is meaningful against the Supabase VECTOR(384) column.
"""
from sentence_transformers import SentenceTransformer

_model = None

def get_model() -> SentenceTransformer:
    """Lazily initialize the embedding model once at startup."""
    global _model
    if _model is None:
        print("[EmbeddingService] Loading all-MiniLM-L6-v2 (384-dim, CUDA if available)...")
        # Use cuda if RTX 3050 is available, otherwise cpu
        try:
            _model = SentenceTransformer('all-MiniLM-L6-v2', device='cuda')
            print("[EmbeddingService] Model loaded on CUDA (RTX 3050).")
        except Exception:
            _model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
            print("[EmbeddingService] CUDA unavailable, model loaded on CPU.")
    return _model


def embed_query(text: str) -> list:
    """
    Generate a 384-dimensional embedding for a query string.
    The output is a plain Python list ready for Supabase RPC.
    """
    model = get_model()
    vector = model.encode(text, normalize_embeddings=True).tolist()
    print(f"[EmbeddingService] Query: '{text[:60]}...'")
    print(f"[EmbeddingService] Embedding dim: {len(vector)}, first 5 values: {[round(v, 6) for v in vector[:5]]}")
    return vector
