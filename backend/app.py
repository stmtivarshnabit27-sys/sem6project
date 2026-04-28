from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
import joblib
from db_config import get_connection

app = Flask(__name__)
CORS(app)

# =====================================================
# Load trained model bundle
# =====================================================
bundle = joblib.load("tsk_canfs_model.pkl")

tsk_model = bundle["tsk_model"]
performance_table = bundle["performance_table"]

label_map = {
    0: "Good Quality",
    1: "Medium Quality",
    2: "Low Quality"
}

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

        # Input order must match training
        X = np.array([[do_val, ph_val, temp_val]])

        pred = int(tsk_model.predict(X)[0])
        result = label_map[pred]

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
            "tsk_label": result
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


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
# PERFORMANCE TABLE (Paper Table II)
# =====================================================
@app.route("/performance", methods=["GET"])
def performance():
    return jsonify(performance_table)


# =====================================================
# RUN
# =====================================================
if __name__ == "__main__":
    app.run(debug=True)