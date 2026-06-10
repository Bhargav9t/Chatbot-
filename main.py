import os
import re
import json
from typing import Any, cast
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client as SupabaseClient
from groq import Groq
from dotenv import load_dotenv
from embedding_service import embed_query

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Connections ────────────────────────────────────────────────────────────────
SUPABASE_URL: str = cast(str, os.getenv("SUPABASE_URL"))
SUPABASE_KEY: str = cast(str, os.getenv("SUPABASE_SERVICE_ROLE_KEY"))
GROQ_KEY:     str = cast(str, os.getenv("GROQ_API_KEY"))

supabase:    SupabaseClient = create_client(SUPABASE_URL, SUPABASE_KEY)
groq_client: Groq           = Groq(api_key=GROQ_KEY)

class ChatRequest(BaseModel):
    message: str


# ── Tier 1: Hard-coded FAQ regex (instant, zero-latency) ─────────────────────
FAQ_RULES: dict[str, str] = {
    r"\b(shipping|delivery)\b":    "We offer free shipping on all orders over ₹500! Delivery usually takes 3-5 business days.",
    r"\b(refund|return|returns)\b": "Our return policy allows returns within 30 days of purchase. Visit our Returns page for details.",
    r"\b(contact|support|help)\b":  "Reach our support team at support@flipkart.com or call 1800-208-9898.",
    r"\b(track|order status)\b":    "You can track your order using the 'My Orders' section on the Flipkart app or website.",
    r"\b(cancel|cancell?ation)\b":  "You can cancel an order before dispatch from the 'My Orders' section.",
    r"\b(payment|pay|upi|cod)\b":   "We accept UPI, cards, net banking, EMI, and Cash on Delivery (where available).",
    r"\b(account|password|login)\b": "Visit Account Settings to update your profile, email, or reset your password.",
    r"\b(coupon|discount|offer)\b":  "Check the 'Offers' section or your inbox for personalised discount coupons.",
}


# ── Supabase Vector Searches ──────────────────────────────────────────────────
def vector_search(query_text: str) -> list:
    """Search the product catalogue with a 384-dim embedding."""
    try:
        qv = embed_query(query_text)
        res = supabase.rpc("match_products", {
            "query_embedding": qv,
            "match_threshold": 0.1,
            "match_count":     5,
        }).execute()
        results = res.data or []
        print(f"[RAG-Products] {len(results)} match(es).")
        return results
    except Exception as e:
        print(f"[RAG-Products ERROR] {e}")
        return []


def review_search(query_text: str) -> list:
    """Search customer reviews for sentiment-aware context."""
    try:
        qv = embed_query(query_text)
        res = supabase.rpc("match_reviews", {
            "query_embedding": qv,
            "match_threshold": 0.25,
            "match_count":     3,
        }).execute()
        results = res.data or []
        print(f"[RAG-Reviews] {len(results)} match(es).")
        return results
    except Exception as e:
        print(f"[RAG-Reviews ERROR] {e}")
        return []


def faq_search(query_text: str, threshold: float = 0.55) -> dict | None:
    """Semantic lookup against the trained FAQ table (Tier 1.5)."""
    try:
        qv = embed_query(query_text)
        res = supabase.rpc("match_faq", {
            "query_embedding": qv,
            "match_threshold": threshold,
            "match_count":     1,
        }).execute()
        rows = res.data or []
        if rows:
            print(f"[FAQ-Semantic] Hit: intent={rows[0].get('intent')} sim={rows[0].get('similarity', 0):.3f}")
            return rows[0]
        return None
    except Exception as e:
        print(f"[FAQ-Semantic ERROR] {e}")
        return None


def groq_chat(system: str, user: str) -> str:
    """Single helper to call Groq llama-3.3-70b-versatile."""
    res = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        temperature=0.3,
    )
    return res.choices[0].message.content or ""


# ── Main endpoint ──────────────────────────────────────────────────────────────
@app.post("/chat")
async def chat(request: ChatRequest):
    user_input = request.message.strip()

    # ── Tier 1: Instant regex FAQ ──────────────────────────────────────────────
    lower = user_input.lower()
    for pattern, answer in FAQ_RULES.items():
        if re.search(pattern, lower):
            return {"intent": "FAQ", "response": answer, "source": "Rule_Based"}

    # ── Tier 1.5: Semantic FAQ (trained faq_rules table) ──────────────────────
    faq_hit = faq_search(user_input)
    if faq_hit:
        return {
            "intent":   faq_hit.get("intent", "FAQ"),
            "response": faq_hit["answer"],
            "source":   "Semantic_FAQ",
        }

    # ── Tier 2: Groq intent router ─────────────────────────────────────────────
    intent_raw = groq_chat(
        system=(
            "You are an intent classifier. Reply with EXACTLY one word: "
            "'PRODUCT_QUERY' if the user wants product recommendations or is asking about a product, "
            "or 'GENERAL' for everything else. No explanation, no punctuation."
        ),
        user=user_input,
    )
    intent = intent_raw.strip().upper()
    print(f"[Intent] Detected: {intent!r}")

    # ── Tier 3a: Product RAG ───────────────────────────────────────────────────
    if "PRODUCT_QUERY" in intent:
        products = vector_search(user_input)

        if not products:
            return {
                "intent": intent,
                "response": (
                    "I searched the Flipkart catalog but couldn't find matching products right now. "
                    "Could you give me more details — like a category, brand, or price range?"
                ),
                "source": "RAG_Empty",
            }

        # Build a tight JSON context for the LLM
        product_json = json.dumps(
            [
                {
                    "name":        p.get("product_name", "Unknown"),
                    "price_inr":   p.get("price", "N/A"),
                    "description": p.get("description", ""),
                }
                for p in products
            ],
            ensure_ascii=False,
            indent=2,
        )

        # Enrich with customer review context
        reviews = review_search(user_input)
        review_json = json.dumps(
            [
                {
                    "product":    r.get("product", ""),
                    "rating":     r.get("rating", ""),
                    "sentiment":  r.get("sentiment", ""),
                    "review":     r.get("review_text", "")[:200],
                }
                for r in reviews
            ],
            ensure_ascii=False,
            indent=2,
        ) if reviews else "No review data available."

        bot_response = groq_chat(
            system=(
                "You are a strictly constrained Flipkart Sales Assistant. "
                "Use ONLY the following product and review data to answer the user. "
                "Do NOT invent products or prices. "
                "Use the review sentiment to add buying advice. "
                "If no product fits, say so.\n"
                "Keep your response extremely concise, direct, and under a strict limit of 2-3 sentences maximum.\n"
                "CRITICAL INSTRUCTION: You must strictly refuse to answer any non-shopping, non-Flipkart, or technical questions (like writing code or answering math problems). "
                "If the user asks an off-topic question, politely inform them that you are a Flipkart shopping assistant and can only help with products, orders, and customer support.\n\n"
                f"PRODUCTS:\n{product_json}\n\n"
                f"CUSTOMER REVIEWS:\n{review_json}"
            ),
            user=user_input,
        )

        return {
            "intent": intent,
            "response": bot_response,
            "source": "Flipkart_RAG",
            "products": products[:3]
        }

    # ── Tier 3b: General support ───────────────────────────────────────────────
    bot_response = groq_chat(
        system=(
            "You are a strictly constrained Flipkart customer support agent. "
            "Be concise, friendly, and helpful. Keep your response extremely concise, direct, and under a strict limit of 2-3 sentences maximum. "
            "CRITICAL INSTRUCTION: You must strictly refuse to answer any non-ecommerce, non-Flipkart, or technical questions (like writing code, general knowledge, or math). "
            "If the user asks an off-topic question, politely inform them that you are a Flipkart support agent and can only assist with Flipkart orders, products, policies, and customer support."
        ),
        user=user_input,
    )
    return {"intent": intent, "response": bot_response, "source": "Customer_Support"}


@app.on_event("startup")
async def startup_event():
    print("[SUCCESS] Chatbot API is live!")
    print(f"  Supabase URL  : {SUPABASE_URL[:40]}...")
    print(f"  Groq Key set  : {bool(GROQ_KEY)}")