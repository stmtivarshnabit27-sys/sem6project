import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report


# =====================================================
# SLIDING WINDOW RULE GENERATION ALGORITHM (SWRGA)
# =====================================================
def sliding_window_rules(M, K=4):
    """
    Generates compact rule base using Sliding Window Rule Generation Algorithm
    Returns list of rules, each rule is list of fuzzy set indices.
    """
    rules = []

    # Base rules (C-FRB): [1,1,1,1], [2,2,2,2], [3,3,3,3], [4,4,4,4]
    base_rules = [[k] * M for k in range(1, K + 1)]

    for base in base_rules:
        rules.append(base)

        # window sizes from 1 to M-1
        for w in range(1, M):
            for i in range(M - w + 1):
                rule_plus = base.copy()
                rule_minus = base.copy()

                for j in range(i, i + w):
                    rule_plus[j] += 1
                    rule_minus[j] -= 1

                    # handle wrap-around (paper condition)
                    if rule_plus[j] > K:
                        rule_plus[j] = 1
                    if rule_minus[j] < 1:
                        rule_minus[j] = K

                rules.append(rule_plus)
                rules.append(rule_minus)

    # Remove duplicates
    unique_rules = []
    seen = set()
    for r in rules:
        tup = tuple(r)
        if tup not in seen:
            seen.add(tup)
            unique_rules.append(r)

    print(f"[SWRGA] Total Unique Rules Generated: {len(unique_rules)}")
    return unique_rules


# =====================================================
# BELL MEMBERSHIP FUNCTION (Eq.12)
# =====================================================
def bell_membership(d, epsilon, sigma, c):
    """
    µ(d) = 1 / (1 + ((d-ε)/σ)^(2c))
    """
    return 1.0 / (1.0 + ((d - epsilon) / (sigma + 1e-9)) ** (2 * c))


# =====================================================
# REAL TSK-CANFS MODEL (Eq.11 - Eq.16)
# =====================================================
class TSK_CANFS:
    def __init__(self, rule_base, M, L):
        self.rule_base = rule_base
        self.M = M
        self.L = L
        self.N = len(rule_base)

        # Premise parameters (ε, σ, c)
        self.epsilon = np.random.uniform(0, 1, (self.N, self.M))
        self.sigma = np.random.uniform(0.5, 1.5, (self.N, self.M))
        self.c = np.random.uniform(1.0, 3.0, (self.N, self.M))

        # Consequent parameters p(l,n,m)
        self.p = np.random.uniform(-1, 1, (self.N, self.L, self.M + 1))

    # Eq.13 firing strength
    def firing_strength(self, x):
        f = np.ones(self.N)

        for n in range(self.N):
            for m in range(self.M):
                mu = bell_membership(x[m], self.epsilon[n, m], self.sigma[n, m], self.c[n, m])
                f[n] *= mu

        return f

    # Eq.16 final output
    def forward(self, x):
        f = self.firing_strength(x)
        f_sum = np.sum(f) + 1e-9
        f_norm = f / f_sum  # Eq.15

        outputs = np.zeros(self.L)

        for l in range(self.L):
            for n in range(self.N):
                # Eq.14 consequent
                g_ln = self.p[n, l, 0] + np.dot(self.p[n, l, 1:], x)
                outputs[l] += f_norm[n] * g_ln

        return outputs

    def predict(self, X):
        preds = []
        for x in X:
            out = self.forward(x)
            preds.append(np.argmax(out))
        return np.array(preds)


# =====================================================
# SIMPLE PSO OPTIMIZER (Eq.22 - Eq.23)
# =====================================================
class PSO_Optimizer:
    def __init__(self, model, X, y, particles=10, iterations=30):
        self.model = model
        self.X = X
        self.y = y
        self.particles = particles
        self.iterations = iterations

        self.best_loss = float("inf")
        self.best_params = None

    def loss(self):
        preds = self.model.predict(self.X)
        return np.mean(preds != self.y)

    def optimize(self):
        print("\n[PSO] Optimizing TSK-CANFS parameters...")

        for t in range(self.iterations):
            for p in range(self.particles):
                # random perturbation (simplified PSO update)
                self.model.epsilon += np.random.normal(0, 0.05, self.model.epsilon.shape)
                self.model.sigma += np.random.normal(0, 0.02, self.model.sigma.shape)
                self.model.c += np.random.normal(0, 0.02, self.model.c.shape)
                self.model.p += np.random.normal(0, 0.05, self.model.p.shape)

                current_loss = self.loss()

                if current_loss < self.best_loss:
                    self.best_loss = current_loss
                    self.best_params = {
                        "epsilon": self.model.epsilon.copy(),
                        "sigma": self.model.sigma.copy(),
                        "c": self.model.c.copy(),
                        "p": self.model.p.copy()
                    }

            print(f"[PSO] Iteration {t+1}/{self.iterations} | Best Loss: {self.best_loss:.4f}")

        # Load best parameters back
        self.model.epsilon = self.best_params["epsilon"]
        self.model.sigma = self.best_params["sigma"]
        self.model.c = self.best_params["c"]
        self.model.p = self.best_params["p"]

        print("[PSO] Optimization Completed!\n")


# =====================================================
# FUZZY LABELING (MAFIS)
# =====================================================
def fuzzy_labeling(temp, ph, do, salinity):
    """
    This creates expert-like labels (Low / Medium / High)
    """

    # Rule-based expert constraints
    if do < 4.5 or ph < 6.5 or ph > 8.5 or temp > 35:
        return 2  # Low Quality
    elif do < 6 or temp > 32:
        return 1  # Medium Quality
    else:
        return 0  # Good Quality


# =====================================================
# MAIN TRAINING PIPELINE
# =====================================================
print("\n===============================")
print("TRAINING WATER QUALITY MODEL")
print("===============================\n")

print("Loading data.csv ...")
df = pd.read_csv("data.csv", low_memory=False)

# Convert required columns to numeric
df["temp"] = pd.to_numeric(df["temp"], errors="coerce")
df["pH"] = pd.to_numeric(df["pH"], errors="coerce")
df["HDO_mgl"] = pd.to_numeric(df["HDO_mgl"], errors="coerce")
df["salinity"] = pd.to_numeric(df["salinity"], errors="coerce")

df = df.dropna(subset=["temp", "pH", "HDO_mgl", "salinity"])
df = df[["temp", "pH", "HDO_mgl", "salinity"]]

print("Dataset after cleaning:", df.shape)

# OPTIONAL: sample for faster training
if len(df) > 50000:
    df = df.sample(50000, random_state=42)
    print("Dataset sampled to:", df.shape)

# Generate fuzzy labels
print("Generating fuzzy labels...")
df["quality_label"] = df.apply(lambda row: fuzzy_labeling(
    row["temp"], row["pH"], row["HDO_mgl"], row["salinity"]
), axis=1)

print("\nLabel distribution:")
print(df["quality_label"].value_counts())

# Features and target
X = df[["temp", "pH", "HDO_mgl", "salinity"]].values
y = df["quality_label"].values.astype(int)

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# =====================================================
# RANDOM FOREST TRAINING
# =====================================================
print("\nTraining RandomForest...")
rf_model = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
rf_model.fit(X_train, y_train)

rf_pred = rf_model.predict(X_test)

rf_acc = accuracy_score(y_test, rf_pred)
rf_prec = precision_score(y_test, rf_pred, average="macro")
rf_rec = recall_score(y_test, rf_pred, average="macro")
rf_f1 = f1_score(y_test, rf_pred, average="macro")

print("\n[RandomForest Report]")
print(classification_report(y_test, rf_pred))


# =====================================================
# TSK-CANFS TRAINING
# =====================================================
print("\nGenerating Sliding Window Rules...")
rule_base = sliding_window_rules(M=4, K=4)

print("\nTraining TSK-CANFS model...")
tsk_model = TSK_CANFS(rule_base=rule_base, M=4, L=3)

# PSO optimize
pso = PSO_Optimizer(tsk_model, X_train, y_train, particles=6, iterations=10)
pso.optimize()

tsk_pred = tsk_model.predict(X_test)

tsk_acc = accuracy_score(y_test, tsk_pred)
tsk_prec = precision_score(y_test, tsk_pred, average="macro")
tsk_rec = recall_score(y_test, tsk_pred, average="macro")
tsk_f1 = f1_score(y_test, tsk_pred, average="macro")

print("\n[TSK-CANFS Report]")
print(classification_report(y_test, tsk_pred))


# =====================================================
# SAVE MODEL BUNDLE
# =====================================================
label_map = {
    0: "Good Quality",
    1: "Medium Quality",
    2: "Low Quality"
}

metrics = {
    "random_forest": {
        "accuracy": float(rf_acc),
        "precision": float(rf_prec),
        "recall": float(rf_rec),
        "f1_score": float(rf_f1)
    },
    "tsk_canfs": {
        "accuracy": float(tsk_acc),
        "precision": float(tsk_prec),
        "recall": float(tsk_rec),
        "f1_score": float(tsk_f1)
    }
}

bundle = {
    "rf_model": rf_model,
    "tsk_model": tsk_model,
    "label_map": label_map,
    "metrics": metrics,
    "rule_base": rule_base
}

joblib.dump(bundle, "water_quality_model.pkl")

print("\n====================================")
print("TRAINING COMPLETED SUCCESSFULLY")
print("Saved model -> water_quality_model.pkl")
print("====================================\n")

print("\nMODEL PERFORMANCE SUMMARY")
print("Random Forest Accuracy:", rf_acc)
print("TSK-CANFS Accuracy:", tsk_acc)