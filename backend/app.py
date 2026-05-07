from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import numpy as np
import joblib
from db_config import get_connection

app = Flask(__name__)
CORS(app)

bundle = joblib.load("tsk_canfs_model.pkl")

tsk_model = bundle["tsk_model"]
rf_model = bundle["rf_model"]
xgb_model = bundle["xgb_model"]

label_map = bundle["label_map"]
minmax = bundle["minmax"]

table1 = bundle.get("table1", [])
table2 = bundle.get("table2", [])
table3 = bundle.get("table3", {})
table4 = bundle.get("table4", [])
table5 = bundle.get("table5", [])
table6 = bundle.get("table6", {})


# Gaussian membership
def gaussian(x, c, sigma=0.1):
    return np.exp(-((x - c) ** 2) / (2 * (sigma ** 2)))


def normalize(val, min_val, max_val):
    if max_val - min_val == 0:
        return 0.0
    return (val - min_val) / (max_val - min_val)


# =====================================================
# ANALYZE ROUTE
# =====================================================
@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        data = request.json

        temp_val = float(data["temp"])
        ph_val = float(data["ph"])
        do_val = float(data["do"])

        # normalize
        do_norm = normalize(do_val, minmax["do_min"], minmax["do_max"])
        ph_norm = normalize(ph_val, minmax["ph_min"], minmax["ph_max"])
        temp_norm = normalize(temp_val, minmax["temp_min"], minmax["temp_max"])

        # membership centers
        ph_centers = [0.2, 0.4, 0.8]
        temp_centers = [0.6, 0.7, 0.8]
        do_centers = [0.3, 0.4, 0.8]

        mu_do = [gaussian(do_norm, c) for c in do_centers]
        mu_ph = [gaussian(ph_norm, c) for c in ph_centers]
        mu_temp = [gaussian(temp_norm, c) for c in temp_centers]

        fuzzy_vec = [
            mu_do[0], mu_do[1], mu_do[2],
            mu_ph[0], mu_ph[1], mu_ph[2],
            mu_temp[0], mu_temp[1], mu_temp[2]
        ]

        X = np.array([[do_val, ph_val, temp_val] + fuzzy_vec])

        pred = int(tsk_model.predict(X)[0])
        result = label_map[pred]

        # Hybrid novelty model prediction
        rf_pred = int(rf_model.predict([[do_val, ph_val, temp_val]])[0])
        xgb_pred = int(xgb_model.predict([[do_val, ph_val, temp_val]])[0])
        hybrid_vote = int(round((rf_pred + xgb_pred) / 2))
        hybrid_result = label_map[hybrid_vote]

        # Save into DB
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO pond_data (do_value, ph_value, temp_value, predicted_label)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (do_val, ph_val, temp_val, result))
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "tsk_label": result,
            "hybrid_label": hybrid_result
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================
# HISTORY ROUTE
# =====================================================
@app.route("/history", methods=["GET"])
def history():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM pond_data ORDER BY created_at DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(rows)


# =====================================================
# LABEL COUNT STATS
# =====================================================
@app.route("/stats", methods=["GET"])
def stats():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT predicted_label, COUNT(*) as count
        FROM pond_data
        GROUP BY predicted_label
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(rows)


# =====================================================
# PERFORMANCE ROUTE (All Tables)
# =====================================================
@app.route("/performance", methods=["GET"])
def performance():
    return jsonify({
        "table1": table1,
        "table2": table2,
        "table3": table3,
        "table4": table4,
        "table5": table5,
        "table6": table6,
        "fig4": "http://127.0.0.1:5000/static/fig4.png",
        "fig5": "http://127.0.0.1:5000/static/fig5.png"
    })


# =====================================================
# Serve static images
# =====================================================
@app.route("/static/<path:filename>")
def serve_static(filename):
    return send_from_directory("static", filename)


if __name__ == "__main__":
    app.run(debug=True)