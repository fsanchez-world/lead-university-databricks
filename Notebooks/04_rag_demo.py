# Databricks notebook source
# MAGIC %md
# MAGIC # 04 — RAG demo: support tickets (retrieve → augment → generate)
# MAGIC
# MAGIC Queries the vector search index on **support_tickets**, builds a prompt with retrieved chunks,
# MAGIC and calls an LLM to summarize complaint themes. Requires the index from workspace-setup-guide Part 5.
# MAGIC
# MAGIC **Prerequisites:** Vector search index **lead_university_demo.default.lead_university_demo_support_tickets_index** created and synced (§5.1–5.4).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Install vector search SDK (run once, then restart Python)

# COMMAND ----------

# MAGIC %pip install databricks-vectorsearch
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Config

# COMMAND ----------

INDEX_NAME = "lead_university_demo.default.lead_university_demo_support_tickets_index"
QUERY_TEXT = "What are the main customer complaints about delivery, wrong orders, and refunds?"
NUM_RESULTS = 10
LLM_MODEL = "databricks-dbrx-instruct"  # or another Foundation Model API model in your workspace

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Retrieve: query the vector search index

# COMMAND ----------

from databricks.vector_search.client import VectorSearchClient

client = VectorSearchClient()
index = client.get_index(index_name=INDEX_NAME)

results = index.similarity_search(
    query_text=QUERY_TEXT,
    columns=["ticket_id", "text"],
    num_results=NUM_RESULTS,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Inspect retrieved chunks

# COMMAND ----------

# results is a dict with "result" (list of rows) or similar; adapt key if your SDK version differs
if hasattr(results, "get"):
    rows = results.get("result", results.get("documents", []))
else:
    rows = list(results) if not isinstance(results, list) else results

for i, row in enumerate(rows[:5]):
    print(f"--- Chunk {i+1} ---")
    print(row)
    print()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Augment: build prompt with retrieved ticket texts

# COMMAND ----------

def chunks_to_context(rows):
    if hasattr(rows, "get"):
        rows = rows.get("result", rows.get("documents", []))
    if not isinstance(rows, list):
        rows = list(rows) if rows else []
    parts = []
    for r in rows:
        text = r.get("text", r) if isinstance(r, dict) else str(r)
        if isinstance(r, dict) and "text" in r:
            tid = r.get("ticket_id", "")
            parts.append(f"[{tid}] {text}")
        else:
            parts.append(str(text))
    return "\n\n".join(parts)

retrieved_context = chunks_to_context(rows)
prompt = f"""You are summarizing customer support tickets for a coffee shop and delivery operations team.

Retrieved support ticket excerpts (use these as evidence):

{retrieved_context}

---

Task: Summarize the top complaint themes from these tickets and propose one concrete fix per theme. Quote 1–2 example ticket texts for each theme. Be concise (bullet points)."""

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Generate: call LLM (Foundation Model API)

# COMMAND ----------

from openai import OpenAI

openai_client = OpenAI()
response = openai_client.chat.completions.create(
    model=LLM_MODEL,
    messages=[{"role": "user", "content": prompt}],
    max_tokens=1024,
)

answer = response.choices[0].message.content
print(answer)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional: same flow with a different prompt
# MAGIC Change `QUERY_TEXT` and re-run the Retrieve cell, or use a second prompt (e.g. “List all refund-related tickets and suggest a process change.”).
