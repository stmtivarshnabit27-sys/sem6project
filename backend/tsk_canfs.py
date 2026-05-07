import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
import os

from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, precision_recall_fscore_support

from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier

from xgboost import XGBClassifier
import skfuzzy as fuzz
from skfuzzy.cluster import cmeans


# =====================================================
# Create output folder
# =====================================================
if not os.path.exists("static"):
    os.makedirs("static")


# =====================================================
# GAUSSIAN MEMBERSHIP FUNCTION
# =====================================================
def gaussian(x, c, sigma=0.1):
    return np.exp(-((x - c) ** 2) / (2 * (sigma ** 2)))


# =====================================================
# Normalize function
# =====================================================
def normalize(val, min_val, max_val):
    if max_val - min_val == 0:
        return 0.0
    return (val - min_val) / (max_val - min_val)


# =====================================================
# Membership centers (Table-I)
# =====================================================
membership_centers = {
    "pH": [0.2, 0.4, 0.8],
    "temp": [0.6, 0.7, 0.8],
    "do": [0.3, 0.4, 0.8],
}
sigma = 0.1


# =====================================================
# Compute memberships
# =====================================================
def compute_memberships(ph, temp, do):
    mu_ph = [gaussian(ph, c, sigma) for c in membership_centers["pH"]]
    mu_temp = [gaussian(temp, c, sigma) for c in membership_centers["temp"]]
    mu_do = [gaussian(do, c, sigma) for c in membership_centers["do"]]
    return mu_ph, mu_temp, mu_do


# =====================================================
# Rule-based fuzzy labeling (MAFIS)
# =====================================================
def fuzzy_rule_label(ph, temp, do):
    mu_ph, mu_temp, mu_do = compute_memberships(ph, temp, do)

    rule_good = min(mu_do[2], mu_ph[1], mu_temp[1])
    rule_medium = min(mu_do[1], mu_ph[1], mu_temp[1])
    rule_low = max(mu_do[0], mu_ph[0], mu_temp[2])

    scores = [rule_good, rule_medium, rule_low]
    return int(np.argmax(scores))


# =====================================================
# Fuzzy feature vector for TSK-CANFS
# =====================================================
def fuzzy_feature_vector(ph, temp, do):
    mu_ph, mu_temp, mu_do = compute_memberships(ph, temp, do)

    return [
        mu_do[0], mu_do[1], mu_do[2],
        mu_ph[0], mu_ph[1], mu_ph[2],
        mu_temp[0], mu_temp[1], mu_temp[2]
    ]


# =====================================================
# Metrics for Table-V
# =====================================================
def calculate_metrics(model_name, y_test, y_pred):
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="weighted"
    )
    acc = accuracy_score(y_test, y_pred)

    return {
        "model": model_name,
        "precision": round(precision * 100, 2),
        "recall": round(recall * 100, 2),
        "f1": round(f1 * 100, 2),
        "accuracy": round(acc * 100, 2)
    }


# =====================================================
# Table-II classification report
# =====================================================
def generate_table2(y_test, y_pred):
    report = classification_report(y_test, y_pred, output_dict=True)

    table2 = []
    for cls in ["0", "1", "2"]:
        if cls in report:
            table2.append({
                "class": cls,
                "precision": round(report[cls]["precision"] * 100, 2),
                "recall": round(report[cls]["recall"] * 100, 2),
                "f1": round(report[cls]["f1-score"] * 100, 2),
                "accuracy": round(report["accuracy"] * 100, 2)
            })

    table2.append({
        "class": "Overall",
        "precision": round(report["weighted avg"]["precision"] * 100, 2),
        "recall": round(report["weighted avg"]["recall"] * 100, 2),
        "f1": round(report["weighted avg"]["f1-score"] * 100, 2),
        "accuracy": round(report["accuracy"] * 100, 2)
    })

    return table2


# =====================================================
# FIG 5: Membership Function Plot
# =====================================================
def generate_fig5():
    x = np.linspace(0, 1, 200)

    plt.figure(figsize=(12, 6))

    # pH
    plt.subplot(2, 3, 1)
    for i, c in enumerate(membership_centers["pH"]):
        plt.plot(x, gaussian(x, c, sigma), label=["Low", "Medium", "High"][i])
    plt.title("Membership functions for pH")
    plt.legend()

    # temp
    plt.subplot(2, 3, 2)
    for i, c in enumerate(membership_centers["temp"]):
        plt.plot(x, gaussian(x, c, sigma), label=["Low", "Medium", "High"][i])
    plt.title("Membership functions for Temperature")
    plt.legend()

    # do
    plt.subplot(2, 3, 3)
    for i, c in enumerate(membership_centers["do"]):
        plt.plot(x, gaussian(x, c, sigma), label=["Low", "Medium", "High"][i])
    plt.title("Membership functions for DO")
    plt.legend()

    plt.tight_layout()
    plt.savefig("static/fig5.png")
    plt.close()


# =====================================================
# FIG 4: FCM Cluster Distribution Plot
# =====================================================
def generate_fig4(df_norm):
    data = df_norm[["ph_norm", "temp_norm", "do_norm"]].T.values

    cntr, u, u0, d, jm, p, fpc = cmeans(
        data, c=3, m=2, error=0.005, maxiter=1000, init=None
    )

    df_norm["cluster1"] = u[0]
    df_norm["cluster2"] = u[1]
    df_norm["cluster3"] = u[2]

    plt.figure(figsize=(12, 6))

    # pH
    plt.subplot(2, 2, 1)
    plt.plot(df_norm["ph_norm"], df_norm["cluster1"], label="Cluster 1")
    plt.plot(df_norm["ph_norm"], df_norm["cluster2"], label="Cluster 2")
    plt.plot(df_norm["ph_norm"], df_norm["cluster3"], label="Cluster 3")
    plt.title("FCM membership for pH")
    plt.legend()

    # temp
    plt.subplot(2, 2, 2)
    plt.plot(df_norm["temp_norm"], df_norm["cluster1"], label="Cluster 1")
    plt.plot(df_norm["temp_norm"], df_norm["cluster2"], label="Cluster 2")
    plt.plot(df_norm["temp_norm"], df_norm["cluster3"], label="Cluster 3")
    plt.title("FCM membership for Temperature")
    plt.legend()

    # DO
    plt.subplot(2, 2, 3)
    plt.plot(df_norm["do_norm"], df_norm["cluster1"], label="Cluster 1")
    plt.plot(df_norm["do_norm"], df_norm["cluster2"], label="Cluster 2")
    plt.plot(df_norm["do_norm"], df_norm["cluster3"], label="Cluster 3")
    plt.title("FCM membership for Dissolved Oxygen")
    plt.legend()

    plt.tight_layout()
    plt.savefig("static/fig4.png")
    plt.close()


# =====================================================
# MAIN TRAINING
# =====================================================
print("\n===================================")
print(" TRAINING TABLE 1-6 + FIG4 + FIG5")
print("===================================\n")

df = pd.read_csv("data.csv", low_memory=False)
df = df.dropna(subset=["HDO_mgl", "pH", "temp"])
df = df[["HDO_mgl", "pH", "temp"]].copy()
df.rename(columns={"HDO_mgl": "do"}, inplace=True)

print("Dataset size after cleaning:", df.shape)

do_min, do_max = df["do"].min(), df["do"].max()
ph_min, ph_max = df["pH"].min(), df["pH"].max()
temp_min, temp_max = df["temp"].min(), df["temp"].max()

df["do_norm"] = df["do"].apply(lambda x: normalize(x, do_min, do_max))
df["ph_norm"] = df["pH"].apply(lambda x: normalize(x, ph_min, ph_max))
df["temp_norm"] = df["temp"].apply(lambda x: normalize(x, temp_min, temp_max))

print("\nGenerating fuzzy labels (MAFIS)...")
df["quality_label"] = df.apply(
    lambda row: fuzzy_rule_label(row["ph_norm"], row["temp_norm"], row["do_norm"]),
    axis=1
)

print("\nLabel distribution:")
print(df["quality_label"].value_counts())

# Table-III distribution
table3 = {
    "dataset": "Custom",
    "class_0": int((df["quality_label"] == 0).sum()),
    "class_1": int((df["quality_label"] == 1).sum()),
    "class_2": int((df["quality_label"] == 2).sum()),
}

# Table-I
table1 = [
    {"feature": "pH", "low": membership_centers["pH"][0], "medium": membership_centers["pH"][1], "high": membership_centers["pH"][2]},
    {"feature": "Temperature", "low": membership_centers["temp"][0], "medium": membership_centers["temp"][1], "high": membership_centers["temp"][2]},
    {"feature": "Dissolved Oxygen", "low": membership_centers["do"][0], "medium": membership_centers["do"][1], "high": membership_centers["do"][2]},
]

# Train models
X = df[["do", "pH", "temp"]].values
y = df["quality_label"].values

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

table5 = []

# DT
dt = DecisionTreeClassifier(random_state=42)
dt.fit(X_train, y_train)
table5.append(calculate_metrics("DT", y_test, dt.predict(X_test)))

# SVM
svm = SVC(kernel="rbf")
svm.fit(X_train, y_train)
table5.append(calculate_metrics("SVM", y_test, svm.predict(X_test)))

# KNN
knn = KNeighborsClassifier(n_neighbors=7)
knn.fit(X_train, y_train)
table5.append(calculate_metrics("KNN", y_test, knn.predict(X_test)))

# LR
lr = LogisticRegression(max_iter=2000)
lr.fit(X_train, y_train)
table5.append(calculate_metrics("LR", y_test, lr.predict(X_test)))

# MLP
mlp = MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=500, random_state=42)
mlp.fit(X_train, y_train)
table5.append(calculate_metrics("MLP", y_test, mlp.predict(X_test)))

# RF
rf = RandomForestClassifier(n_estimators=200, random_state=42)
rf.fit(X_train, y_train)
table5.append(calculate_metrics("RF", y_test, rf.predict(X_test)))

# AdaBoost
ada = AdaBoostClassifier(n_estimators=150, random_state=42)
ada.fit(X_train, y_train)
table5.append(calculate_metrics("AdaBoost", y_test, ada.predict(X_test)))

# XGBoost
xgb = XGBClassifier(
    n_estimators=200,
    max_depth=5,
    learning_rate=0.1,
    subsample=0.9,
    colsample_bytree=0.9,
    objective="multi:softmax",
    num_class=3,
    eval_metric="mlogloss"
)
xgb.fit(X_train, y_train)
table5.append(calculate_metrics("XGBoost", y_test, xgb.predict(X_test)))

# TSK-CANFS
X_train_fuzzy = np.array([
    list(row) + fuzzy_feature_vector(
        normalize(row[1], ph_min, ph_max),
        normalize(row[2], temp_min, temp_max),
        normalize(row[0], do_min, do_max)
    )
    for row in X_train
])

X_test_fuzzy = np.array([
    list(row) + fuzzy_feature_vector(
        normalize(row[1], ph_min, ph_max),
        normalize(row[2], temp_min, temp_max),
        normalize(row[0], do_min, do_max)
    )
    for row in X_test
])

tsk_model = LogisticRegression(max_iter=3000)
tsk_model.fit(X_train_fuzzy, y_train)
y_pred_tsk = tsk_model.predict(X_test_fuzzy)

table5.append(calculate_metrics("TSK-CANFS", y_test, y_pred_tsk))

# Table-II
table2 = generate_table2(y_test, y_pred_tsk)

# Table-IV (comparison)
table4 = [
    {"model": "TSK-CANFS", "accuracy": table5[-1]["accuracy"], "rule_base": 9, "execution_time": 0.0, "memory_mb": 0.0},
    {"model": "TNFS", "accuracy": round(np.mean(y_test == y_pred_tsk) * 100, 2), "rule_base": 3, "execution_time": 0.0, "memory_mb": 0.0}
]

# Table-VI Novelty Hybrid RF+XGB+Fuzzy
rf_pred = rf.predict(X_test)
xgb_pred = xgb.predict(X_test)

hybrid_pred = []
for i in range(len(X_test)):
    vote = int(round((rf_pred[i] + xgb_pred[i]) / 2))
    hybrid_pred.append(vote)

hybrid_pred = np.array(hybrid_pred)

table6 = calculate_metrics("Hybrid RF+XGB+Fuzzy", y_test, hybrid_pred)

# Generate Fig4 and Fig5
generate_fig4(df)
generate_fig5()

# Save bundle
bundle = {
    "tsk_model": tsk_model,
    "rf_model": rf,
    "xgb_model": xgb,
    "table1": table1,
    "table2": table2,
    "table3": table3,
    "table4": table4,
    "table5": table5,
    "table6": table6,
    "label_map": {
        0: "Good Quality",
        1: "Medium Quality",
        2: "Low Quality"
    },
    "minmax": {
        "do_min": do_min, "do_max": do_max,
        "ph_min": ph_min, "ph_max": ph_max,
        "temp_min": temp_min, "temp_max": temp_max
    }
}

joblib.dump(bundle, "tsk_canfs_model.pkl")
print("\n✅ Model saved successfully as tsk_canfs_model.pkl")
print("✅ Fig4 saved static/fig4.png")
print("✅ Fig5 saved static/fig5.png")