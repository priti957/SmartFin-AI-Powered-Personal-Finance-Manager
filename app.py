
import os
from datetime import date, datetime
from functools import wraps

import mysql.connector
from flask import (
    Flask, flash, redirect, render_template,
    request, session, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash

from ml_engine import (
    predict_category,
    forecast_next_month,
    make_budget_recommendations
)

# Initialize Flask application
app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "dev-only-change-this-secret"
)


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Priti@134",
        database="smart_finance"
    )


def query_all(sql, params=()):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def execute(sql, params=()):
    conn = get_db()
    cur = conn.cursor()

    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        cur.close()
        conn.close()


# ---------------- LOGIN REQUIRED ----------------

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


# ---------------- HOME PAGE ----------------

@app.route("/")
def index():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ---------------- USER REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:

            flash(
                "Enter your name, valid email and password of at least 8 characters.",
                "error"
            )

            return render_template("register.html")

        try:

            hashed_password = generate_password_hash(password)

            execute(
                """
                INSERT INTO users
                (name, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (name, email, hashed_password)
            )

            flash("Registration successful! Please login.", "success")

            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:

            flash("Email already registered.", "error")

        except mysql.connector.Error:

            flash("Database connection error.", "error")

    return render_template("register.html")


# ---------------- USER LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        users = query_all(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        if users and check_password_hash(
            users[0]["password_hash"], password
        ):

            session.clear()

            session["user_id"] = users[0]["id"]
            session["name"] = users[0]["name"]

            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


# ---------------- USER LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():

    uid = session["user_id"]

    today = date.today()
    month = today.strftime("%Y-%m")

    # Monthly income and expenses
    summary = query_all(
        """
        SELECT txn_type, COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id=%s
        AND DATE_FORMAT(txn_date, '%%Y-%%m')=%s
        GROUP BY txn_type
        """,
        (uid, month)
    )

    totals = {
        "income": 0.0,
        "expense": 0.0
    }

    for row in summary:
        totals[row["txn_type"]] = float(row["total"])

    # Category-wise expenses
    categories = query_all(
        """
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id=%s
        AND txn_type='expense'
        AND DATE_FORMAT(txn_date, '%%Y-%%m')=%s
        GROUP BY category
        ORDER BY total DESC
        """,
        (uid, month)
    )

    # Recent transactions
    recent = query_all(
        """
        SELECT * FROM transactions
        WHERE user_id=%s
        ORDER BY txn_date DESC, id DESC
        LIMIT 8
        """,
        (uid,)
    )

    # Budget progress
    budgets = query_all(
        """
        SELECT
            b.category,
            b.limit_amount,
            COALESCE(SUM(t.amount), 0) AS spent
        FROM budgets b
        LEFT JOIN transactions t
            ON t.user_id=b.user_id
            AND t.category=b.category
            AND t.txn_type='expense'
            AND DATE_FORMAT(t.txn_date, '%%Y-%%m')=b.month
        WHERE b.user_id=%s
        AND b.month=%s
        GROUP BY b.id, b.category, b.limit_amount
        """,
        (uid, month)
    )

    return render_template(
        "dashboard.html",
        totals=totals,
        categories=categories,
        recent=recent,
        budgets=budgets,
        month=month
    )


# ---------------- ADD TRANSACTIONS ----------------

@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():

    uid = session["user_id"]

    if request.method == "POST":

        txn_type = request.form.get("txn_type")

        description = request.form.get(
            "description", ""
        ).strip()

        category = request.form.get(
            "category", ""
        ).strip()

        try:

            amount = float(request.form.get("amount", "0"))

            txn_date = datetime.strptime(
                request.form.get("txn_date", ""),
                "%Y-%m-%d"
            ).date()

            if amount <= 0 or txn_type not in (
                "income", "expense"
            ):
                raise ValueError()

            # AI expense categorization
            if txn_type == "expense" and (
                not category or category == "Auto-detect"
            ):

                category = predict_category(description)

            elif not category:

                category = "Income"

            execute(
                """
                INSERT INTO transactions
                (
                    user_id, txn_type, amount,
                    category, description, txn_date
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    uid,
                    txn_type,
                    amount,
                    category,
                    description,
                    txn_date
                )
            )

            flash(
                f"Transaction saved. Category: {category}",
                "success"
            )

            return redirect(url_for("transactions"))

        except (ValueError, TypeError):

            flash("Please enter valid transaction details.", "error")

    rows = query_all(
        """
        SELECT * FROM transactions
        WHERE user_id=%s
        ORDER BY txn_date DESC, id DESC
        """,
        (uid,)
    )

    return render_template(
        "transactions.html",
        rows=rows,
        today=date.today().isoformat()
    )


# ---------------- DELETE TRANSACTION ----------------

@app.route("/delete-transaction/<int:txn_id>", methods=["POST"])
@login_required
def delete_transaction(txn_id):

    execute(
        """
        DELETE FROM transactions
        WHERE id=%s AND user_id=%s
        """,
        (txn_id, session["user_id"])
    )

    flash("Transaction deleted successfully.", "success")

    return redirect(url_for("transactions"))


# ---------------- BUDGET MANAGEMENT ----------------

@app.route("/budget", methods=["GET", "POST"])
@login_required
def budget():

    uid = session["user_id"]

    current_month = date.today().strftime("%Y-%m")

    if request.method == "POST":

        category = request.form.get(
            "category", ""
        ).strip()

        month = request.form.get(
            "month", current_month
        )

        try:

            limit_amount = float(
                request.form.get("limit_amount", "0")
            )

            datetime.strptime(
                month + "-01",
                "%Y-%m-%d"
            )

            if not category or limit_amount <= 0:
                raise ValueError()

            execute(
                """
                INSERT INTO budgets
                (user_id, month, category, limit_amount)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                limit_amount=VALUES(limit_amount)
                """,
                (uid, month, category, limit_amount)
            )

            flash("Budget saved successfully.", "success")

            return redirect(url_for("budget"))

        except ValueError:

            flash("Enter valid budget details.", "error")

    rows = query_all(
        """
        SELECT * FROM budgets
        WHERE user_id=%s
        ORDER BY month DESC, category
        """,
        (uid,)
    )

    return render_template(
        "budget.html",
        rows=rows,
        current_month=current_month
    )


# ---------------- AI FINANCIAL INSIGHTS ----------------

@app.route("/insights")
@login_required
def insights():

    uid = session["user_id"]

    # Historical monthly expenses
    monthly = query_all(
        """
        SELECT
            DATE_FORMAT(txn_date, '%%Y-%%m') AS month,
            SUM(amount) AS total
        FROM transactions
        WHERE user_id=%s
        AND txn_type='expense'
        GROUP BY DATE_FORMAT(txn_date, '%%Y-%%m')
        ORDER BY month
        """,
        (uid,)
    )

    # Current month income
    month_income = query_all(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id=%s
        AND txn_type='income'
        AND DATE_FORMAT(txn_date, '%%Y-%%m')
            = DATE_FORMAT(CURDATE(), '%%Y-%%m')
        """,
        (uid,)
    )

    # Current month category expenses
    category_rows = query_all(
        """
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id=%s
        AND txn_type='expense'
        AND DATE_FORMAT(txn_date, '%%Y-%%m')
            = DATE_FORMAT(CURDATE(), '%%Y-%%m')
        GROUP BY category
        """,
        (uid,)
    )

    # Prepare data for ML
    monthly_values = [
        float(row["total"])
        for row in monthly
    ]

    prediction, method = forecast_next_month(
        monthly_values
    )

    income = float(month_income[0]["total"])

    category_spend = {
        row["category"]: float(row["total"])
        for row in category_rows
    }

    # Budget recommendations
    savings, tips = make_budget_recommendations(
        income,
        category_spend,
        prediction
    )

    return render_template(
        "insights.html",
        monthly=monthly,
        prediction=prediction,
        method=method,
        income=income,
        category_spend=category_spend,
        savings=savings,
        tips=tips
    )


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
