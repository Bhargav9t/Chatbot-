"""
RAG Diagnostic Script
Runs live against Supabase to:
1. Check the vector column dimension
2. Test embed + RPC call end-to-end
Run: venv\Scripts\python rag_diagnostic.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

from supabase import create_client
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("=" * 60)
print("STEP 1: Check vector column dimension in Supabase")
print("=" * 60)

try:
    res = supabase.rpc("check_embedding_dim", {}).execute()
    print(f"  Dimension from RPC: {res.data}")
except Exception as e:
    print(f"  check_embedding_dim RPC not found: {e}")
    print("  Trying information_schema fallback...")

try:
    # Query the pg catalog directly via Supabase REST
    res = supabase.table("flipkart_products").select("embedding").limit(1).execute()
    if res.data:
        embedding = res.data[0].get("embedding")
        if embedding:
            dim = len(embedding)
            print(f"  [CONFIRMED] Embedding column dimension = {dim}")
        else:
            print("  [WARNING] Row returned but embedding is null/empty!")
    else:
        print("  [WARNING] No rows in flipkart_products table!")
except Exception as e:
    print(f"  [ERROR] Could not read table: {e}")

print()
print("=" * 60)
print("STEP 2: Test 384-dim query (all-MiniLM-L6-v2)")
print("=" * 60)
try:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2')
    vec = model.encode("smartphone under 20000", normalize_embeddings=True).tolist()
    print(f"  Embedding length : {len(vec)}")
    print(f"  First 5 values   : {[round(v, 6) for v in vec[:5]]}")

    res = supabase.rpc("match_products", {
        "query_embedding": vec,
        "match_threshold": 0.0,   # Zero threshold — accept everything
        "match_count": 3,
    }).execute()
    results = res.data or []
    print(f"  Results returned : {len(results)}")
    for r in results:
        print(f"    - {r.get('product_name')} | {r.get('price')}")
except Exception as e:
    print(f"  [ERROR] 384-dim test failed: {e}")

print()
print("=" * 60)
print("STEP 3: Test 768-dim query (all-mpnet-base-v2) just in case")
print("=" * 60)
try:
    from sentence_transformers import SentenceTransformer
    model2 = SentenceTransformer('all-mpnet-base-v2')
    vec2 = model2.encode("smartphone under 20000", normalize_embeddings=True).tolist()
    print(f"  Embedding length : {len(vec2)}")

    res2 = supabase.rpc("match_products", {
        "query_embedding": vec2,
        "match_threshold": 0.0,
        "match_count": 3,
    }).execute()
    results2 = res2.data or []
    print(f"  Results returned : {len(results2)}")
    for r in results2:
        print(f"    - {r.get('product_name')} | {r.get('price')}")
except Exception as e:
    print(f"  [NOTE] 768-dim test: {e}")

print()
print("DIAGNOSTIC COMPLETE")
