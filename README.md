# ☕ Lead University — Databricks Demo

**From raw data to ML and RAG on the Lakehouse.**  
A hands-on portfolio project: synthetic coffee shop & delivery operations in Costa Rica, built on **Databricks**, **Unity Catalog**, and the **medallion architecture**.

---

## What You'll Build

- **Bronze → Silver → Gold** pipelines with real data-quality rules (invalid prices, timestamps).
- **ML on the Lakehouse**: train a demand classifier, register it in Unity Catalog, and prepare it for **Model Serving**.
- **RAG over support tickets**: vector search + LLM to summarize complaint themes and suggest fixes.

All data is **Spanish-labeled** and in **CRC colones** — tiendas, canales, tickets de soporte — so you can practice with a realistic, locale-aware scenario.

---

## Architecture at a Glance

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  01_load_data          →  Bronze: customers, bronze_orders, support_tickets  │
│  (synthetic 1.5y)         • 8K orders, 80 customers, 400 tickets             │
│                            • Intentional dirty rows for quality rules         │
└─────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  02_build_silver_gold   →  Silver: silver_orders (cleaned)                   │
│  (quality + rollups)       Gold: gold_sales_daily (date, store, channel)     │
└─────────────────────────────────────────────────────────────────────────────┘
                    │                                    │
                    ▼                                    ▼
┌──────────────────────────────┐    ┌─────────────────────────────────────────┐
│  03_train_register_serve      │    │  04_rag_demo                             │
│  • gold_sales_daily → ML      │    │  • Vector search on support_tickets      │
│  • High-demand classifier    │    │  • RAG: retrieve → augment → generate    │
│  • MLflow + UC model         │    │  • LLM summarizes themes + suggestions   │
│  • Ready for Model Serving   │    │  (Foundation Model API, e.g. DBRX)       │
└──────────────────────────────┘    └─────────────────────────────────────────┘
```

---

## Project Structure

| Path | Purpose |
|------|--------|
| `Notebooks/01_load_data.py` | Generate synthetic customers, orders, support tickets → write to `lead_university_demo.default` (bronze). |
| `Notebooks/02_build_silver_gold.py` | Build `silver_orders` (quality rules) and `gold_sales_daily` (daily rollups). |
| `Notebooks/03_train_register_serve.py` | Train RandomForest, log with MLflow, register model for serving. |
| `Notebooks/04_rag_demo.py` | RAG: query vector index on tickets, build prompt, call LLM for summaries. |

---

## Prerequisites

- **Databricks workspace** with **Unity Catalog** enabled.
- **Cluster**: Standard runtime for notebooks 01–02; **Databricks Runtime ML** (or runtime with MLflow + UC) for notebook 03.
- **Permissions** on catalog `lead_university_demo`: `USE CATALOG`, `USE SCHEMA`, create tables/views, and for 03: `CREATE MODEL` in `lead_university_demo.default`.
- **Notebook 04 (RAG)**: Vector search index on `support_tickets` (see workspace setup guide Part 5 if you have it), and Foundation Model API (e.g. `databricks-dbrx-instruct`) configured.

---

## Quick Start

1. **Create the catalog** (if needed):  
   `CREATE CATALOG IF NOT EXISTS lead_university_demo;`  
   `CREATE SCHEMA IF NOT EXISTS lead_university_demo.default;`

2. **Run notebooks in order** (01 → 02 → 03; 04 after the vector index exists):
   - **01_load_data** — generates ~8K orders, 80 customers, 400 support tickets.
   - **02_build_silver_gold** — silver + gold tables and optional `orders` view.
   - **03_train_register_serve** — one training run, model in Catalog, ready for serving.
   - **04_rag_demo** — install `databricks-vectorsearch`, set index name, run retrieve → augment → generate.

3. **Optional**: Deploy the model from **Catalog → lead_university_demo → default → Models → late_delivery_risk_model** and call the serving endpoint with the example payload (store, channel, order_count, revenue).

---

## Data & Catalog

- **Catalog / schema**: `lead_university_demo.default`
- **Bronze**: `customers`, `bronze_orders`, `support_tickets`
- **Silver**: `silver_orders` (price ≥ 0, valid order_ts in 2024-07-01 … 2026-01-01)
- **Gold**: `gold_sales_daily` (sale_date, store, channel, order_count, revenue)
- **Model**: `lead_university_demo.default.late_delivery_risk_model` (binary high-demand classifier)

---

## Learn More & Portfolio

This repo is part of **Lead University** — resources to keep learning Databricks and building portfolio projects. For more context or slides, see `PortfolioProjects-Feb-2026.pdf` in this folder.

---

## License

Apache License 2.0 — see [LICENSE](LICENSE).
