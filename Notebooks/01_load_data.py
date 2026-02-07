# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — Load / generate raw data (orders, customers, support_tickets)
# MAGIC
# MAGIC Generates synthetic coffee shop + delivery ops data for Costa Rica:
# MAGIC - **1.5 years** of activity (2024-07-01 to 2026-01-01)
# MAGIC - **Spanish** labels: tiendas, productos, segmentos, canales, textos de tickets
# MAGIC - **CRC colones** for order amounts (precios en colones costarricenses)
# MAGIC Writes to Unity Catalog: `lead_university_demo.default` as bronze-layer tables.
# MAGIC Includes a few intentionally messy rows for data quality rules to catch.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Config

# COMMAND ----------

CATALOG = "lead_university_demo"
SCHEMA = "default"
SEED = 42

# COMMAND ----------

# MAGIC %md
# MAGIC ## Generate synthetic data

# COMMAND ----------

import random
from datetime import datetime, timedelta
from pyspark.sql import SparkSession
from pyspark.sql import Row
from pyspark.sql.types import StructType, StructField, StringType, LongType, DoubleType, TimestampType

spark = SparkSession.builder.getOrCreate()
random.seed(SEED)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Customers (hashed id, segment)

# COMMAND ----------

segments = ["habitual", "premium", "nuevo"]
n_customers = 80
customers = [
    Row(
        customer_id=f"cust_{i:04d}",
        segment=random.choice(segments),
    )
    for i in range(1, n_customers + 1)
]
df_customers = spark.createDataFrame(customers)
df_customers.write.saveAsTable(f"{CATALOG}.{SCHEMA}.customers", mode="overwrite")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Orders (timestamp, store, items, price in CRC colones, channel) + a few messy rows

# COMMAND ----------

stores = ["San José Centro", "Escazú", "Cartago", "Alajuela", "Heredia"]
channels = ["en_tienda", "domicilio", "app"]
items_options = ["café_con_leche", "cortado", "americano", "capuchino", "pastel", "sándwich", "empanada"]

# 1.5 years = 549 days (2024-07-01 to 2026-01-01); scale orders for full period
days_span = 549
n_orders = 8000  # ~15 orders/day over 1.5 years
base_start = datetime(2024, 7, 1)
orders = []
for i in range(1, n_orders + 1):
    ts = base_start + timedelta(
        days=random.randint(0, days_span - 1),
        hours=random.randint(6, 20),
        minutes=random.randint(0, 59),
    )
    store = random.choice(stores)
    channel = random.choice(channels)
    n_items = random.randint(1, 4)
    items = ",".join(random.choices(items_options, k=n_items))
    # Price in CRC colones (typical café order 1,500–12,000 CRC); round to 500
    if i in (7, 13, 99):
        price = -2000.0  # bad: negative (colones)
    elif i == 42:
        price = 0.0  # edge case
    else:
        price = float(random.choice(range(1500, 12501, 500)))  # 1500, 2000, ..., 12000 CRC
    customer_id = f"cust_{random.randint(1, n_customers):04d}"
    orders.append(Row(
        order_id=f"ord_{i:05d}",
        order_ts=ts,
        store=store,
        items=items,
        price=price,
        channel=channel,
        customer_id=customer_id,
    ))

df_orders = spark.createDataFrame(orders)
df_orders.write.saveAsTable(f"{CATALOG}.{SCHEMA}.bronze_orders", mode="overwrite")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Support tickets (short text: late delivery, wrong order, etc.)

# COMMAND ----------

ticket_templates = [
    "Entrega tardía, el pedido llegó 45 min después de lo estimado.",
    "Producto equivocado: pedí cortado, vino americano.",
    "Faltó el pastel en el pedido.",
    "El repartidor no encontró la dirección.",
    "El pedido llegó frío.",
    "Me cobraron dos veces en la app.",
    "Solicitud de reembolso por pedido cancelado.",
]
n_tickets = 400  # scale with 1.5 years of activity
tickets = [
    Row(
        ticket_id=f"tkt_{i:04d}",
        order_id=f"ord_{random.randint(1, n_orders):05d}",
        text=random.choice(ticket_templates),
        created_ts=base_start + timedelta(days=random.randint(0, days_span - 1)),
    )
    for i in range(1, n_tickets + 1)
]
df_tickets = spark.createDataFrame(tickets)
df_tickets.write.saveAsTable(f"{CATALOG}.{SCHEMA}.support_tickets", mode="overwrite")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT 'bronze_orders' AS tbl, COUNT(*) AS n FROM lead_university_demo.default.bronze_orders
# MAGIC UNION ALL
# MAGIC SELECT 'customers', COUNT(*) FROM lead_university_demo.default.customers
# MAGIC UNION ALL
# MAGIC SELECT 'support_tickets', COUNT(*) FROM lead_university_demo.default.support_tickets

# COMMAND ----------

# MAGIC %md
# MAGIC Run **02_build_silver_gold** next to build `silver_orders` and `gold_sales_daily`.
