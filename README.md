# Flipkart AI Support Assistant & Shopping Bot

An intelligent, multi-tier AI shopping assistant built with FastAPI, React, Supabase (pgvector), and Groq (Llama-3.3). This chatbot serves as a knowledgeable Flipkart sales and customer support agent, capable of finding products, analyzing customer review sentiments, and instantly answering FAQs.

## 🚀 Key Features

### 1. Multi-Tiered Architecture for Speed & Accuracy
The bot uses a smart routing system to balance speed (zero-latency responses) with deep reasoning (LLM responses):
- **Tier 1 (Instant Rule-Based FAQ):** Uses Regex to instantly catch and answer common queries like shipping policies, refunds, order tracking, and cancellations without needing an LLM.
- **Tier 1.5 (Semantic FAQ RAG):** For support questions that don't match exact regex, the bot uses vector similarity to search a dataset of ~70k customer support intents and provides the approved response.
- **Tier 2 (Intent Classifier):** A fast LLM call that strictly classifies complex user inputs as either a `PRODUCT_QUERY` or `GENERAL` support query.
- **Tier 3a (Product RAG + Review Sentiment):** For shopping queries, the bot performs a vector search against a catalog of ~300k products. It also pulls relevant **Customer Reviews** and their sentiments to provide the user with well-rounded, data-backed buying advice.
- **Tier 3b (Constrained General Support):** For general questions, it acts as a polite customer service agent. It features strict prompt engineering to refuse off-topic, technical, or non-shopping related questions.

### 2. Massive Data Ingestion Pipeline
The included `ingest_all.py` script powers the backend by parsing, embedding, and uploading massive datasets into Supabase:
- **Product Catalogues:** Merges and normalizes multiple CSV sources (`flipkart_com-ecommerce_sample.csv`, `flipkard.csv`) to build a comprehensive product knowledge base.
- **Customer Reviews:** Processes ~360k product reviews, automatically generating sentiment labels (positive/neutral/negative) based on star ratings to enrich the LLM's advice.
- **Customer Support Rules:** Embeds thousands of Bitext customer support scenarios to train the bot on proper company policies.
- **Local Embedding:** Uses the lightning-fast `sentence-transformers/all-MiniLM-L6-v2` model locally (with CUDA GPU acceleration if available) to generate 384-dimensional vectors.

### 3. Supabase pgvector Integration
- Stores all embeddings in Supabase Postgres.
- Utilizes `VECTOR(384)` columns with `ivfflat` indexes for highly optimized cosine-similarity searches.
- Custom Postgres RPC functions (`match_products`, `match_reviews`, `match_faq`) process the vector math directly on the database level for low-latency retrieval.

### 4. Modern Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, SentenceTransformers (HuggingFace)
- **Frontend:** React, Vite (communicates with the API at `localhost:8000/chat`)
- **Database:** Supabase (PostgreSQL + pgvector)
- **LLM Provider:** Groq API (Llama-3.3-70b-versatile) for blazing-fast inference.

## 🛠️ Getting Started

1. **Extract Data:** Run `.\extract_data.ps1` to unzip the training data into the `data/` folder.
2. **Train the Database:** Run `python ingest_all.py` to embed and upload the data to Supabase. *(Make sure to run the SQL commands found at the top of the script in your Supabase SQL Editor first).*
3. **Launch the Servers:** Run `.\start_dev.ps1` to automatically launch both the FastAPI backend and the React frontend.
4. **Chat:** Open `http://localhost:5173` in your browser!

---
*Note: This chatbot is strictly constrained to Flipkart e-commerce interactions. It will politely decline to write code, solve math problems, or discuss unrelated topics.*
