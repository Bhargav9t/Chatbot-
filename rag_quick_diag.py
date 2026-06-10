"""
RAG Quick Diagnostic (Step 1 + 2 only — no large model download)
Run: venv\Scripts\python rag_quick_diag.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

from supabase import create_client
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

print("=" * 60)
print("STEP 1: Read 1 row from flipkart_products to check embedding dim")
print("=" * 60)
res = supabase.table("flipkart_products").select("product_name, embedding").limit(1).execute()
if res.data:
    row = res.data[0]
    emb = row.get("embedding")
    print(f"  Product name     : {row.get('product_name')}")
    if emb:
        print(f"  Embedding type   : {type(emb)}")
        print(f"  Embedding length : {len(emb)}")
        print(f"  First 3 values   : {emb[:3]}")
    else:
        print("  [WARNING] embedding is null for this row!")
else:
    print("  [WARNING] No rows found in flipkart_products!")

print()
print("=" * 60)
print("STEP 2: Test match_products RPC with 384-dim vector (threshold=0.0)")
print("=" * 60)
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
vec = model.encode("smartphone under 20000", normalize_embeddings=True).tolist()
print(f"  Embedding dim    : {len(vec)}")
print(f"  First 5 values   : {[round(v,6) for v in vec[:5]]}")

try:
    rpc = supabase.rpc("match_products", {
        "query_embedding": vec,
        "match_threshold": 0.0,
        "match_count": 3,
    }).execute()
    results = rpc.data or []
    print(f"  Match count (threshold=0.0): {len(results)}")
    for r in results:
        print(f"    -> {r.get('product_name')} | {r.get('price')}")

    if not results:
        # Try as string type — some Supabase setups need explicit cast
        print("\n  Trying with match_threshold=0.3 ...")
        rpc2 = supabase.rpc("match_products", {
            "query_embedding": vec,
            "match_threshold": 0.3,
            "match_count": 3,
        }).execute()
        results2 = rpc2.data or []
        print(f"  Match count (threshold=0.3): {len(results2)}")
except Exception as e:
    print(f"  [ERROR] RPC failed: {e}")

print("\nDONE")
