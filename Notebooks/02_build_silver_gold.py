# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — Build silver_orders and gold_sales_daily
# MAGIC
# MAGIC Reads from `bronze_orders` (and `customers` if needed). Applies simple quality rules.
# MAGIC Builds `silver_orders` (cleaned) and `gold_sales_daily` (daily rollups).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Config

# COMMAND ----------

CATALOG = "lead_university_demo"
SCHEMA = "default"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver: clean orders (filter invalid price, valid timestamp)
# MAGIC Quality rules: `price >= 0`, `order_id` not null, `order_ts` in 1.5y window (2024-07-01 to 2026-01-01).

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE lead_university_demo.default.silver_orders AS
# MAGIC SELECT
# MAGIC   order_id,
# MAGIC   order_ts,
# MAGIC   store,
# MAGIC   items,
# MAGIC   price,
# MAGIC   channel,
# MAGIC   customer_id
# MAGIC FROM lead_university_demo.default.bronze_orders
# MAGIC WHERE price >= 0
# MAGIC   AND order_id IS NOT NULL
# MAGIC   AND order_ts IS NOT NULL
# MAGIC   AND order_ts >= '2024-07-01'
# MAGIC   AND order_ts <  '2026-01-01'

# COMMAND ----------

# MAGIC %md
# MAGIC ## Gold: daily sales rollup (date, store, channel, revenue, order_count)

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE lead_university_demo.default.gold_sales_daily AS
# MAGIC SELECT
# MAGIC   DATE(order_ts) AS sale_date,
# MAGIC   store,
# MAGIC   channel,
# MAGIC   COUNT(*) AS order_count,
# MAGIC   SUM(price) AS revenue
# MAGIC FROM lead_university_demo.default.silver_orders
# MAGIC GROUP BY DATE(order_ts), store, channel
# MAGIC ORDER BY sale_date, store, channel

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM lead_university_demo.default.gold_sales_daily ORDER BY sale_date, store LIMIT 20

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT COUNT(*) AS silver_rows FROM lead_university_demo.default.silver_orders

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optional: view `orders` (alias for bronze_orders for demo naming)

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW lead_university_demo.default.orders AS
# MAGIC SELECT * FROM lead_university_demo.default.bronze_orders
