from flask import Flask, render_template, request, jsonify
import json
import os
from datetime import datetime, date
from collections import defaultdict

app = Flask(__name__)
DATA_FILE = "data.json"

CATEGORIES = [
    "Housing", "Food & Dining", "Transport", "Entertainment",
    "Healthcare", "Shopping", "Utilities", "Savings", "Income", "Other"
]

CATEGORY_COLORS = {
    "Housing": "#6366f1",
    "Food & Dining": "#f59e0b",
    "Transport": "#10b981",
    "Entertainment": "#ec4899",
    "Healthcare": "#14b8a6",
    "Shopping": "#f97316",
    "Utilities": "#8b5cf6",
    "Savings": "#22c55e",
    "Income": "#3b82f6",
    "Other": "#94a3b8"
}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"transactions": [], "budgets": {}}
    with open(DATA_FILE) as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


@app.route("/")
def index():
    return render_template("index.html", categories=CATEGORIES, category_colors=CATEGORY_COLORS)


# --- Transactions ---

@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    data = load_data()
    txns = sorted(data["transactions"], key=lambda x: x["date"], reverse=True)
    return jsonify(txns)


@app.route("/api/transactions", methods=["POST"])
def add_transaction():
    payload = request.json
    data = load_data()
    txn = {
        "id": int(datetime.now().timestamp() * 1000),
        "date": payload["date"],
        "description": payload["description"],
        "amount": float(payload["amount"]),
        "category": payload["category"],
        "type": payload["type"]   # "income" or "expense"
    }
    data["transactions"].append(txn)
    save_data(data)
    return jsonify(txn), 201


@app.route("/api/transactions/<int:txn_id>", methods=["DELETE"])
def delete_transaction(txn_id):
    data = load_data()
    data["transactions"] = [t for t in data["transactions"] if t["id"] != txn_id]
    save_data(data)
    return jsonify({"ok": True})


# --- Budgets ---

@app.route("/api/budgets", methods=["GET"])
def get_budgets():
    data = load_data()
    return jsonify(data.get("budgets", {}))


@app.route("/api/budgets", methods=["POST"])
def set_budget():
    payload = request.json
    data = load_data()
    if "budgets" not in data:
        data["budgets"] = {}
    data["budgets"][payload["category"]] = float(payload["limit"])
    save_data(data)
    return jsonify({"ok": True})


@app.route("/api/budgets/<category>", methods=["DELETE"])
def delete_budget(category):
    data = load_data()
    data.get("budgets", {}).pop(category, None)
    save_data(data)
    return jsonify({"ok": True})


# --- Insights ---

@app.route("/api/insights")
def insights():
    data = load_data()
    txns = data["transactions"]
    budgets = data.get("budgets", {})

    now = date.today()
    current_month = now.strftime("%Y-%m")

    monthly_expense = defaultdict(float)
    monthly_income = defaultdict(float)
    category_totals = defaultdict(float)
    monthly_by_month = defaultdict(lambda: defaultdict(float))

    for t in txns:
        month = t["date"][:7]
        if t["type"] == "expense":
            monthly_expense[month] += t["amount"]
            category_totals[t["category"]] += t["amount"]
            monthly_by_month[month][t["category"]] += t["amount"]
        else:
            monthly_income[month] += t["amount"]

    # Last 6 months
    months = sorted(set(list(monthly_expense.keys()) + list(monthly_income.keys())))[-6:]

    budget_status = []
    for cat, limit in budgets.items():
        spent = monthly_by_month[current_month].get(cat, 0)
        budget_status.append({
            "category": cat,
            "limit": limit,
            "spent": spent,
            "pct": round(min(spent / limit * 100, 100), 1) if limit else 0,
            "over": spent > limit
        })

    return jsonify({
        "months": months,
        "monthly_expense": [monthly_expense.get(m, 0) for m in months],
        "monthly_income": [monthly_income.get(m, 0) for m in months],
        "category_totals": dict(category_totals),
        "budget_status": budget_status,
        "current_month_expense": monthly_expense.get(current_month, 0),
        "current_month_income": monthly_income.get(current_month, 0),
    })


if __name__ == "__main__":
    app.run(debug=True)
