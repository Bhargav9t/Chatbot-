import os
import pandas as pd
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import create_client

# 1. Setup Paths and Environment
current_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(current_dir, '.env')
load_dotenv(dotenv_path=env_path)

# 2. Configuration from .env
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print(f"❌ ERROR: Missing credentials in {env_path}")
    exit()
else:
    print(f"✅ Success! Connected to: {SUPABASE_URL}")

# 3. Initialize Supabase and Model
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("--- Initializing Embedding Model on GPU ---")
# Using your LOQ's RTX 3050
model = SentenceTransformer('all-MiniLM-L6-v2', device='cuda')

# 4. Load Flipkart Dataset
DATA_PATH = os.path.join(current_dir, "data", "flipkard.csv") 

if not os.path.exists(DATA_PATH):
    print(f"❌ ERROR: File not found at {DATA_PATH}")
    exit()

print(f"--- Loading data from {DATA_PATH} ---")
df = pd.read_csv(DATA_PATH)

# --- TAILORED COLUMN LOGIC ---
# We combine multiple columns into a single 'context' string for the embedding
# This helps the bot understand queries like "Red Nike shoes size XL"
df['combined_text'] = (
    "Product: " + df['product_name'].astype(str) + 
    " | Category: " + df['category'].astype(str) + 
    " | Brand: " + df['brand'].fillna('Generic').astype(str) +
    " | Color: " + df['color'].fillna('N/A').astype(str) +
    " | Size: " + df['size'].fillna('N/A').astype(str)
)

# 5. Processing in Batches
BATCH_SIZE = 50 
print(f"--- Starting Ingestion ({len(df)} rows) ---")

for i in range(0, len(df), BATCH_SIZE):
    batch_df = df.iloc[i : i + BATCH_SIZE]
    
    # Generate Embeddings using GPU
    texts = batch_df['combined_text'].tolist()
    embeddings = model.encode(texts, show_progress_bar=False).tolist()
    
    rows_to_insert = []
    for j, (_, row) in enumerate(batch_df.iterrows()):
        # Synthesize a description since the column doesn't exist
        description_str = f"Category: {row['category']}, Brand: {row['brand']}, Color: {row['color']}, Size: {row['size']}"
        
        rows_to_insert.append({
            "product_name": row['product_name'],
            "description": description_str,
            "price": str(row['final_price']), # Using final_price from your CSV
            "embedding": embeddings[j]
        })
    
    # Upload to Supabase
    try:
        supabase.table("flipkart_products").insert(rows_to_insert).execute()
        print(f"Successfully uploaded rows {i} to {i + len(batch_df)}")
    except Exception as e:
        print(f"Error at batch {i}: {e}")

print("--- 🚀 Ingestion Complete! ---")