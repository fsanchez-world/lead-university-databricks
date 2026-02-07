# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — Train, register, and prepare for serving
# MAGIC
# MAGIC Loads from `gold_sales_daily`, trains a small classifier (e.g. high-demand day) with MLflow autolog,
# MAGIC registers the model to Unity Catalog for Model Serving.
# MAGIC
# MAGIC **Cluster:** Attach a cluster with **Databricks Runtime ML** (or any runtime with MLflow + Unity Catalog).
# MAGIC **Permissions:** USE CATALOG, USE SCHEMA, CREATE MODEL on `lead_university_demo.default`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Config

# COMMAND ----------

CATALOG = "lead_university_demo"
SCHEMA = "default"
TABLE_GOLD = "gold_sales_daily"
FULL_TABLE = f"{CATALOG}.{SCHEMA}.{TABLE_GOLD}"
REGISTERED_MODEL_NAME = f"{CATALOG}.{SCHEMA}.late_delivery_risk_model"
EXPERIMENT_PATH = "/Shared/LeadUniversityDemo/lead-university-mlflow"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Set MLflow experiment (optional)
# MAGIC All runs will be logged to this workspace experiment. If omitted, runs go to the notebook's default experiment.

# COMMAND ----------

import mlflow

mlflow.set_experiment(EXPERIMENT_PATH)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load data from gold table
# MAGIC Uses `gold_sales_daily`: sale_date, store, channel, order_count, revenue.

# COMMAND ----------

df = spark.table(FULL_TABLE)
df = df.orderBy("sale_date", "store", "channel")
df.display(5)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Prepare features and target
# MAGIC - **Features:** store, channel, order_count, revenue (same schema as serving request).
# MAGIC - **Target:** binary "high_demand" = 1 if order_count above median (proxy for demand / busy day).

# COMMAND ----------

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier

# Convert to pandas for sklearn (gold table is small)
pdf = df.toPandas()

feature_cols = ["store", "channel", "order_count", "revenue"]
X = pdf[feature_cols].copy()
# Binary target: high demand = order_count above median
median_orders = pdf["order_count"].median()
y = (pdf["order_count"] > median_orders).astype(int)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Enable MLflow autolog and train
# MAGIC Autolog records params, metrics, and artifacts. We log the model with `input_example` so the signature is inferred and Serving UI can show **Show Example**.

# COMMAND ----------

mlflow.sklearn.autolog()

# Preprocessor: one-hot encode store and channel; pass through order_count, revenue
preprocessor = ColumnTransformer(
    transformers=[
        (
            "cat",
            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ["store", "channel"],
        ),
        ("num", "passthrough", ["order_count", "revenue"]),
    ],
    remainder="drop",
)

model = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            RandomForestClassifier(max_depth=5, n_estimators=50, random_state=42),
        ),
    ]
)

# COMMAND ----------

with mlflow.start_run():
    model.fit(X_train, y_train)

    # Input example must match serving schema: store, channel, order_count, revenue
    input_example = X_train.head(3)

    mlflow.sklearn.log_model(
        sk_model=model,
        artifact_path="model",
        input_example=input_example,
        registered_model_name=REGISTERED_MODEL_NAME,
    )

    # Optional: log training metric for visibility in MLflow UI
    train_acc = model.score(X_train, y_train)
    test_acc = model.score(X_test, y_test)
    mlflow.log_metric("train_accuracy", train_acc)
    mlflow.log_metric("test_accuracy", test_acc)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify registration (optional)
# MAGIC If you did not use `registered_model_name` in `log_model`, register manually:
# MAGIC `run = mlflow.last_active_run(); mlflow.register_model(f"runs:/{run.info.run_id}/model", "lead_university_demo.default.late_delivery_risk_model")`

# COMMAND ----------

run = mlflow.last_active_run()
print(f"Run ID: {run.info.run_id}")
print(f"Model registered as: {REGISTERED_MODEL_NAME}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Next steps
# MAGIC - **MLflow:** Open the experiment in the sidebar to see the run, parameters, metrics, and artifact.
# MAGIC - **Catalog:** **Catalog** → **lead_university_demo** → **default** → **Models** → **late_delivery_risk_model**.
# MAGIC - **Serving:** Create a serving endpoint, deploy this model, and call it with a payload like `{"inputs": [{"store": "San Jose Centro", "channel": "delivery", "order_count": 5, "revenue": 42.5}]}` (or use **Show Example** in the Serving UI).
