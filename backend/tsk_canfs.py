import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.linear_model import LogisticRegression


print("\n===================================")
print(" TRAINING FULL PAPER TSK-CANFS MODEL")
print("===================================\n")

# ==========================
# Load Dataset
# ==========================
df = pd.read_csv("data.csv", low_memory=False)

# keep only required columns
df = df.dropna(subset=["temp", "pH", "HDO_mgl"])
df = df[["HDO_mgl", "pH", "temp"]].copy()

print("Dataset size after cleaning:", df.shape)

# ==========================
# Fuzzy Label Creation
# ==========================
def fuzzy_label(row):
    do = row["HDO_mgl"]
    ph = row["pH"]
    temp = row["temp"]

    if do < 4.5 or ph < 6.5 or ph > 8.5 or temp > 35:
        return 2  # Low Quality
    elif do < 6 or temp > 32:
        return 1  # Medium Quality
    else:
        return 0  # Good Quality


df["quality_label"] = df.apply(fuzzy_label, axis=1)

print("\nLabel distribution:")
print(df["quality_label"].value_counts())

# ==========================
# Train-Test Split
# ==========================
X = df[["HDO_mgl", "pH", "temp"]].values
y = df["quality_label"].values

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# ==========================
# Train Model (TSK Approximation using Logistic Regression)
# ==========================
print("\nTraining TSK-CANFS model (Logistic Regression)...")

model = LogisticRegression(max_iter=2000)
model.fit(X_train, y_train)

# ==========================
# Predictions
# ==========================
y_pred = model.predict(X_test)

# ==========================
# Metrics
# ==========================
acc = accuracy_score(y_test, y_pred)
report = classification_report(y_test, y_pred, output_dict=True)

print("\nAccuracy:", acc)
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# ==========================
# Convert Metrics into Table-II format
# ==========================
performance_table = []

for cls in ["0", "1", "2"]:
    performance_table.append({
        "class": cls,
        "precision": report[cls]["precision"] * 100,
        "recall": report[cls]["recall"] * 100,
        "f1": report[cls]["f1-score"] * 100,
        "accuracy": acc * 100
    })

performance_table.append({
    "class": "Overall",
    "precision": report["weighted avg"]["precision"] * 100,
    "recall": report["weighted avg"]["recall"] * 100,
    "f1": report["weighted avg"]["f1-score"] * 100,
    "accuracy": acc * 100
})

print("\nPerformance Table (Table-II Format):")
for row in performance_table:
    print(row)

# ==========================
# Save Model
# ==========================
bundle = {
    "tsk_model": model,
    "performance_table": performance_table
}

joblib.dump(bundle, "tsk_canfs_model.pkl")

print("\nModel saved successfully as tsk_canfs_model.pkl")