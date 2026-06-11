"""
ingest_all.py  -  Full Training Pipeline
=========================================
Processes ALL datasets in ./data/ and uploads them to Supabase so the
three-tier chatbot (Rule-Based -> RAG -> LLM) has rich, accurate context.

Datasets handled
-----------------
1. data/ProductDATA/          <- product catalogue (name, price, category ...)
2. data/ProductReviewDataset/ <- customer reviews (Product_name, Rate, Review, Summary)
3. data/flipkard.csv          <- existing Flipkart catalogue
4. data/Bitext_Sample_...csv  <- customer-support intents / FAQ phrases

Supabase tables used
---------------------
  flipkart_products   - product vectors   (existing, already has match_products RPC)
  product_reviews     - review vectors    (NEW - see SQL below)
  faq_rules           - rule-based phrases (NEW - see SQL below)

Run
----
  python ingest_all.py                  # ingest everything
  python ingest_all.py --table products # only products
  python ingest_all.py --table reviews  # only reviews
  python ingest_all.py --table faq      # only FAQ / rules
  python ingest_all.py --dry-run        # parse & print counts, no uploads

====================================================
  REQUIRED SUPABASE SQL  (run once in the SQL editor)
====================================================

-- 1. Product reviews table
CREATE TABLE IF NOT EXISTS product_reviews (
    id          BIGSERIAL PRIMARY KEY,
    product     TEXT,
    rating      NUMERIC,
    review_text TEXT,
    sentiment   TEXT,
    embedding   VECTOR(384)
);
CREATE INDEX IF NOT EXISTS product_reviews_embedding_idx
    ON product_reviews USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE OR REPLACE FUNCTION match_reviews(
    query_embedding VECTOR(384),
    match_threshold FLOAT,
    match_count     INT
)
RETURNS TABLE (product TEXT, rating NUMERIC, review_text TEXT, sentiment TEXT, similarity FLOAT)
LANGUAGE SQL STABLE AS $$
    SELECT product, rating, review_text, sentiment,
           1 - (embedding <=> query_embedding) AS similarity
    FROM product_reviews
    WHERE 1 - (embedding <=> query_embedding) > match_threshold
    ORDER BY similarity DESC
    LIMIT match_count;
$$;

-- 2. FAQ / rule-based phrases table
CREATE TABLE IF NOT EXISTS faq_rules (
    id        BIGSERIAL PRIMARY KEY,
    intent    TEXT,
    question  TEXT,
    answer    TEXT,
    embedding VECTOR(384)
);
CREATE INDEX IF NOT EXISTS faq_rules_embedding_idx
    ON faq_rules USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);

CREATE OR REPLACE FUNCTION match_faq(
    query_embedding VECTOR(384),
    match_threshold FLOAT,
    match_count     INT
)
RETURNS TABLE (intent TEXT, question TEXT, answer TEXT, similarity FLOAT)
LANGUAGE SQL STABLE AS $$
    SELECT intent, question, answer,
           1 - (embedding <=> query_embedding) AS similarity
    FROM faq_rules
    WHERE 1 - (embedding <=> query_embedding) > match_threshold
    ORDER BY similarity DESC
    LIMIT match_count;
$$;
"""

import os
import sys
import argparse
import pathlib

import pandas as pd
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import create_client

# Force UTF-8 output so Windows terminal doesn't choke on any stray chars
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("[ERROR] Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY in .env")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
print(f"[OK] Connected to Supabase: {SUPABASE_URL[:55]}...")

# ---------------------------------------------------------------------------
# Embedding model
# ---------------------------------------------------------------------------
print("[LOAD] Loading SentenceTransformer (all-MiniLM-L6-v2) ...")
try:
    MODEL = SentenceTransformer("all-MiniLM-L6-v2", device="cuda")
    print("[OK] Model loaded on CUDA (RTX 3050).")
except Exception:
    MODEL = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    print("[WARN] CUDA unavailable - running on CPU (slower).")

BATCH_SIZE = 64


def embed(texts: list[str]) -> list[list[float]]:
    return MODEL.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()


def upsert(table: str, rows: list[dict], dry_run: bool) -> int:
    if dry_run:
        print(f"   [DRY-RUN] Would insert {len(rows)} rows -> {table}")
        return len(rows)
    try:
        supabase.table(table).insert(rows).execute()
        return len(rows)
    except Exception as e:
        print(f"   [WARN] Supabase error on {table}: {e}")
        return 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def find_files(folder: pathlib.Path, exts=("csv", "json", "jsonl")) -> list[pathlib.Path]:
    files = []
    for ext in exts:
        files.extend(folder.rglob(f"*.{ext}"))
    return sorted(files)


def read_csv_smart(path: pathlib.Path, **kwargs) -> pd.DataFrame:
    """Try multiple encodings so CSVs with special chars still load."""
    for enc in ("utf-8", "latin-1", "cp1252", "utf-8-sig"):
        try:
            return pd.read_csv(
                path, encoding=enc, on_bad_lines="skip", low_memory=False, **kwargs
            )
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not read {path} with any known encoding.")


def safe_str(val) -> str:
    return "" if pd.isna(val) else str(val).strip()


# ===========================================================================
#  PIPELINE 1 - PRODUCT CATALOGUE
# ===========================================================================
def ingest_products(dry_run: bool):
    print("\n--- PIPELINE 1: PRODUCT CATALOGUE ---")

    frames: list[pd.DataFrame] = []

    # ProductDATA ZIP contents
    product_data_dir = BASE_DIR / "data" / "ProductDATA"
    if product_data_dir.exists():
        for f in find_files(product_data_dir):
            print(f"   [FILE] Loading {f.name} ...")
            try:
                df = read_csv_smart(f) if f.suffix == ".csv" \
                     else pd.read_json(f, lines=f.suffix == ".jsonl")
                frames.append(df)
                print(f"   -> {len(df)} rows, columns: {list(df.columns)[:6]}")
            except Exception as e:
                print(f"   [WARN] Could not read {f.name}: {e}")
    else:
        print("   [WARN] data/ProductDATA/ not found - run extract_data.ps1 first.")

    # Existing flipkard.csv
    flipkart_csv = BASE_DIR / "data" / "flipkard.csv"
    if flipkart_csv.exists():
        df_flip = read_csv_smart(flipkart_csv)
        frames.append(df_flip)
        print(f"   [FILE] flipkard.csv -> {len(df_flip)} rows")

    if not frames:
        print("   [ERROR] No product files found. Skipping.")
        return

    # Normalise column names across different naming conventions
    # Covers: flipkard.csv, flipkart_com-ecommerce_sample.csv, generic CSVs
    COL_MAP = {
        # product name
        "product_name":          "product_name",
        "name":                  "product_name",
        "title":                 "product_name",
        "product":               "product_name",
        "Product Name":          "product_name",
        # price  (discounted preferred; retail as fallback if discounted absent)
        "final_price":           "price",
        "price":                 "price",
        "selling_price":         "price",
        "discounted_price":      "price",
        "retail_price":          "price",   # always map to price; overridden by discounted if both exist
        "Price":                 "price",
        # category
        "category":              "category",
        "Category":              "category",
        "sub_category":          "category",
        "product_category_tree": "category",   # flipkart_com-ecommerce_sample
        # brand
        "brand":                 "brand",
        "Brand":                 "brand",
        # description
        "description":           "description",
        "about_product":         "description",
        "product_details":       "description",
        "About Product":         "description",
        # colour / size
        "color":                 "color",
        "Color":                 "color",
        "colour":                "color",
        "size":                  "size",
        "Size":                  "size",
    }

    total_uploaded = 0

    for df in frames:
        df = df.rename(columns={k: v for k, v in COL_MAP.items() if k in df.columns})

        # If after rename we have both 'price' (from discounted_price) and 'retail_price'
        # in separate columns, prefer discounted; if only retail_price survived, use it.
        # (No longer needed since COL_MAP maps retail_price -> price directly)
        for col in ["product_name", "price", "category", "brand", "description", "color", "size"]:
            if col not in df.columns:
                df[col] = ""

        df = df.dropna(subset=["product_name"])
        df = df[df["product_name"].astype(str).str.strip() != ""]

        df["combined_text"] = (
            "Product: "     + df["product_name"].astype(str) +
            " | Category: " + df["category"].astype(str) +
            " | Brand: "    + df["brand"].fillna("Generic").astype(str) +
            " | Color: "    + df["color"].fillna("N/A").astype(str) +
            " | Size: "     + df["size"].fillna("N/A").astype(str) +
            " | Info: "     + df["description"].fillna("").astype(str).str[:200]
        )

        for i in range(0, len(df), BATCH_SIZE):
            batch = df.iloc[i : i + BATCH_SIZE]
            embeddings = embed(batch["combined_text"].tolist())

            rows = []
            for j, (_, row) in enumerate(batch.iterrows()):
                desc = safe_str(row["description"])[:500] or (
                    f"Category: {safe_str(row['category'])}, Brand: {safe_str(row['brand'])}, "
                    f"Color: {safe_str(row['color'])}, Size: {safe_str(row['size'])}"
                )
                rows.append({
                    "product_name": safe_str(row["product_name"]),
                    "description":  desc,
                    "price":        str(row["price"]).strip() if not isinstance(row["price"], float) or not pd.isna(row["price"]) else "",
                    "embedding":    embeddings[j],
                })

            uploaded = upsert("flipkart_products", rows, dry_run)
            total_uploaded += uploaded
            print(f"   [OK] Products rows {i} - {i + len(batch) - 1} ({uploaded} rows)")

    print(f"\n   [DONE] Product ingestion complete - {total_uploaded} total rows.")


# ===========================================================================
#  PIPELINE 2 - PRODUCT REVIEWS  (RAG for sentiment-aware answers)
# ===========================================================================
def ingest_reviews(dry_run: bool):
    print("\n--- PIPELINE 2: PRODUCT REVIEWS ---")

    review_dir = BASE_DIR / "data" / "ProductReviewDataset"
    if not review_dir.exists():
        print("   [WARN] data/ProductReviewDataset/ not found - run extract_data.ps1 first.")
        return

    files = find_files(review_dir)
    if not files:
        print("   [WARN] No data files found inside ProductReviewDataset/.")
        return

    total_uploaded = 0

    for f in files:
        print(f"   [FILE] Loading {f.name} ...")
        try:
            df = read_csv_smart(f) if f.suffix == ".csv" \
                 else pd.read_json(f, lines=f.suffix == ".jsonl")
        except Exception as e:
            print(f"   [WARN] Could not read {f.name}: {e}")
            continue

        print(f"   Columns: {list(df.columns)[:8]}")

        # Normalise column names
        # Dataset.csv uses: Product_name, Price, Rate, Review, Summary
        RCOL = {
            "product_name":  "product",
            "product":       "product",
            "name":          "product",
            "asin":          "product",
            "Product Name":  "product",
            "Product_name":  "product",     # Dataset.csv
            "review_text":   "review_text",
            "review":        "review_text",
            "reviewText":    "review_text",
            "text":          "review_text",
            "Review":        "review_text",  # Dataset.csv
            "Summary":       "summary",      # Dataset.csv - merged below
            "overall":       "rating",
            "rating":        "rating",
            "Rating":        "rating",
            "stars":         "rating",
            "Rate":          "rating",       # Dataset.csv
        }
        df = df.rename(columns={k: v for k, v in RCOL.items() if k in df.columns})

        for col in ["product", "review_text", "rating"]:
            if col not in df.columns:
                df[col] = ""

        # Merge Summary into review_text for richer embeddings
        if "summary" in df.columns:
            df["review_text"] = (
                df["review_text"].fillna("").astype(str) + " " +
                df["summary"].fillna("").astype(str)
            ).str.strip()

        df = df.dropna(subset=["review_text"])
        df = df[df["review_text"].astype(str).str.strip().str.len() > 10]

        def sentiment(r):
            try:
                r = float(r)
                return "positive" if r >= 4 else ("negative" if r <= 2 else "neutral")
            except Exception:
                return "neutral"

        df["sentiment"] = df["rating"].apply(sentiment)
        df["embed_text"] = (
            "Product: " + df["product"].astype(str) +
            " | Rating: " + df["rating"].astype(str) +
            " | Review: " + df["review_text"].astype(str).str[:300]
        )

        for i in range(0, len(df), BATCH_SIZE):
            batch = df.iloc[i : i + BATCH_SIZE]
            embeddings = embed(batch["embed_text"].tolist())

            rows = []
            for j, (_, row) in enumerate(batch.iterrows()):
                try:
                    rat = float(row["rating"])
                except Exception:
                    rat = None
                rows.append({
                    "product":     safe_str(row["product"])[:200],
                    "rating":      rat,
                    "review_text": safe_str(row["review_text"])[:1000],
                    "sentiment":   row["sentiment"],
                    "embedding":   embeddings[j],
                })

            uploaded = upsert("product_reviews", rows, dry_run)
            total_uploaded += uploaded
            print(f"   [OK] Review rows {i} - {i + len(batch) - 1} ({uploaded} rows)")

    print(f"\n   [DONE] Review ingestion complete - {total_uploaded} total rows.")


# ===========================================================================
#  PIPELINE 3 - FAQ / RULE-BASED TRAINING
#  Uses the Bitext customer-support CSV to learn intent -> answer pairs
# ===========================================================================
HARDCODED_FAQ: list[dict] = [
    # Shipping
    {"intent": "shipping",       "question": "How long does delivery take?",
     "answer": "Standard delivery takes 3-5 business days. Express delivery is available at checkout."},
    {"intent": "shipping",       "question": "Do you offer free shipping?",
     "answer": "Yes! Free shipping on all orders above Rs 500."},
    {"intent": "shipping",       "question": "Can I change my delivery address?",
     "answer": "Yes, you can change your delivery address before the order is dispatched via 'My Orders'."},
    # Returns & Refunds
    {"intent": "return",         "question": "What is your return policy?",
     "answer": "Returns are accepted within 30 days of delivery. Items must be unused and in original packaging."},
    {"intent": "return",         "question": "How do I initiate a return?",
     "answer": "Go to 'My Orders', select the item, and click 'Return'. Our team will schedule a pickup."},
    {"intent": "refund",         "question": "When will I get my refund?",
     "answer": "Refunds are processed within 5-7 business days after we receive the returned item."},
    # Order tracking
    {"intent": "tracking",       "question": "How can I track my order?",
     "answer": "Use the 'My Orders' section on the Flipkart app or website to track your shipment in real time."},
    {"intent": "tracking",       "question": "My order is delayed. What should I do?",
     "answer": "Please wait 24 hours for updates. If the delay persists, contact support at support@flipkart.com."},
    # Payments
    {"intent": "payment",        "question": "What payment methods are accepted?",
     "answer": "We accept UPI, credit/debit cards, net banking, EMI, and Flipkart Pay Later."},
    {"intent": "payment",        "question": "Is it safe to pay on Flipkart?",
     "answer": "Yes, all transactions are secured with 256-bit SSL encryption."},
    {"intent": "payment",        "question": "Can I pay cash on delivery?",
     "answer": "Cash on delivery (COD) is available for eligible orders. Check the product page for COD availability."},
    # Cancellations
    {"intent": "cancel",         "question": "How do I cancel my order?",
     "answer": "Go to 'My Orders', select the order, and click 'Cancel Order' before it is dispatched."},
    {"intent": "cancel",         "question": "Can I cancel after dispatch?",
     "answer": "Orders cannot be cancelled after dispatch. You can raise a return request once delivered."},
    # Contact / Support
    {"intent": "contact",        "question": "How do I contact customer support?",
     "answer": "Email us at support@flipkart.com or call 1800-208-9898 (Mon-Sat, 9am-9pm)."},
    {"intent": "contact",        "question": "Is there a live chat option?",
     "answer": "Yes! Use the chat icon on the Flipkart app or website to start a live chat with our agents."},
    # Account
    {"intent": "account",        "question": "How do I reset my password?",
     "answer": "Click 'Forgot Password' on the login page and follow the OTP verification steps."},
    {"intent": "account",        "question": "How do I change my email address?",
     "answer": "Go to Account Settings -> Personal Information -> Edit Email."},
    # Product / Reviews
    {"intent": "product_review", "question": "How do I write a product review?",
     "answer": "Visit the product page, scroll to the Reviews section, and click 'Write a Review'."},
    {"intent": "product_info",   "question": "How do I know if a product is genuine?",
     "answer": "Look for the 'Flipkart Assured' badge - it guarantees quality-checked and authentic products."},
    # Offers / Wallet
    {"intent": "offers",         "question": "Where can I find discount coupons?",
     "answer": "Visit the 'Offers' section or check your email for personalised coupon codes."},
    {"intent": "wallet",         "question": "How do I use Flipkart SuperCoins?",
     "answer": "SuperCoins can be redeemed at checkout. 1 SuperCoin = Rs 0.25 off."},
]


def ingest_faq(dry_run: bool):
    print("\n--- PIPELINE 3: FAQ / RULE-BASED TRAINING ---")

    rows_to_embed: list[dict] = list(HARDCODED_FAQ)

    # Bitext customer-support CSV
    bitext_csv = BASE_DIR / "data" / "Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv"
    if bitext_csv.exists():
        print(f"   [FILE] Loading Bitext CSV ...")
        try:
            df = read_csv_smart(bitext_csv)
            print(f"   -> {len(df)} rows, columns: {list(df.columns)}")

            if "instruction" in df.columns and "response" in df.columns:
                intent_col = "intent" if "intent" in df.columns else "category"
                for _, row in df.iterrows():
                    rows_to_embed.append({
                        "intent":   safe_str(row.get(intent_col, "general")),
                        "question": safe_str(row["instruction"])[:300],
                        "answer":   safe_str(row["response"])[:500],
                    })
                print(f"   -> Added {len(df)} Bitext rows to FAQ pipeline.")
            else:
                print("   [WARN] Unexpected Bitext columns - skipping CSV rows.")
        except Exception as e:
            print(f"   [WARN] Could not read Bitext CSV: {e}")
    else:
        print("   [WARN] Bitext CSV not found - using hard-coded FAQ only.")

    print(f"\n   [COUNT] Total FAQ entries to embed: {len(rows_to_embed)}")

    total_uploaded = 0
    texts = [f"Intent: {r['intent']} | Q: {r['question']}" for r in rows_to_embed]

    for i in range(0, len(texts), BATCH_SIZE):
        batch_texts = texts[i : i + BATCH_SIZE]
        batch_rows  = rows_to_embed[i : i + BATCH_SIZE]
        embeddings  = embed(batch_texts)

        insert_rows = [
            {
                "intent":    r["intent"],
                "question":  r["question"],
                "answer":    r["answer"],
                "embedding": embeddings[j],
            }
            for j, r in enumerate(batch_rows)
        ]

        uploaded = upsert("faq_rules", insert_rows, dry_run)
        total_uploaded += uploaded
        print(f"   [OK] FAQ rows {i} - {i + len(batch_rows) - 1} ({uploaded} rows)")

    print(f"\n   [DONE] FAQ ingestion complete - {total_uploaded} total rows.")


# ===========================================================================
#  ENTRY POINT
# ===========================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Full data ingestion pipeline for the Chatbot (RAG + Rules + LLM)."
    )
    parser.add_argument(
        "--table",
        choices=["products", "reviews", "faq", "all"],
        default="all",
        help="Which pipeline(s) to run (default: all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse & count rows without uploading to Supabase.",
    )
    args = parser.parse_args()

    print("\n============================================")
    print("  CHATBOT TRAINING PIPELINE  (RAG + Rules + LLM)")
    print("============================================\n")

    if args.dry_run:
        print("[WARN] DRY RUN MODE - no data will be uploaded.\n")

    run_all = args.table == "all"

    if run_all or args.table == "products":
        ingest_products(args.dry_run)

    if run_all or args.table == "reviews":
        ingest_reviews(args.dry_run)

    if run_all or args.table == "faq":
        ingest_faq(args.dry_run)

    print("\n============================================")
    print("  [DONE] ALL PIPELINES COMPLETE")
    print("  Restart the API server to pick up new data.")
    print("============================================\n")
