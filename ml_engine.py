
"""
ML Engine for AI-Based Smart Personal Finance
and Budget Optimization System.

Functions:
1. predict_category()
2. forecast_next_month()
3. make_budget_recommendations()
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor


# -------------------------------------------------
# 1. EXPENSE CATEGORY PREDICTION USING NLP
# -------------------------------------------------

# Sample training dataset
training_data = [
    ("grocery vegetables fruits milk", "Food"),
    ("restaurant dinner lunch pizza", "Food"),
    ("swiggy zomato food delivery", "Food"),
    ("electricity water gas bill", "Utilities"),
    ("mobile recharge internet wifi", "Utilities"),
    ("petrol diesel fuel car", "Transport"),
    ("bus train metro auto fare", "Transport"),
    ("uber ola taxi cab", "Transport"),
    ("amazon shopping clothes shoes", "Shopping"),
    ("mall dress cosmetics", "Shopping"),
    ("doctor medicine hospital", "Healthcare"),
    ("medical pharmacy tablets", "Healthcare"),
    ("college school tuition fees", "Education"),
    ("books notebook stationery", "Education"),
    ("movie cinema entertainment", "Entertainment"),
    ("netflix subscription games", "Entertainment"),
    ("house rent apartment", "Housing"),
    ("room rent maintenance", "Housing"),
    ("salary monthly income", "Income"),
    ("freelancing payment bonus", "Income"),
]

# Create and train the ML pipeline
category_model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
    ("classifier", LogisticRegression(max_iter=1000))
])

category_model.fit(
    [item[0] for item in training_data],
    [item[1] for item in training_data]
)


def predict_category(description):
    """
    Predicts the category of a transaction
    using TF-IDF and Logistic Regression.
    """

    if not description or not description.strip():
        return "Other"

    try:
        prediction = category_model.predict([description.lower()])
        return prediction[0]

    except Exception:
        return "Other"


# -------------------------------------------------
# 2. MONTHLY EXPENSE PREDICTION
# -------------------------------------------------

def forecast_next_month(monthly_expenses):
    """
    Predicts next month's total expenses.

    Input:
        monthly_expenses = [
            {"month": "2026-01", "total": 12000},
            {"month": "2026-02", "total": 15000}
        ]

    Output:
        Predicted expense and explanation.
    """

    if not monthly_expenses:
        return 0, "No previous expense history available."

    # Sort expenses chronologically
    monthly_expenses = sorted(
        monthly_expenses,
        key=lambda x: x["month"]
    )

    values = [
        float(item["total"])
        for item in monthly_expenses
    ]

    # If less than 4 months of data,
    # use a recent-average baseline.
    if len(values) < 4:
        recent_values = values[-3:]
        prediction = np.mean(recent_values)

        return round(max(0, prediction), 2), (
            "Estimated using the average of recent months "
            "because limited historical data is available."
        )

    # Prepare ML training data
    X = np.arange(len(values)).reshape(-1, 1)
    y = np.array(values)

    # Random Forest Regression model
    model = RandomForestRegressor(
        n_estimators=150,
        random_state=42
    )

    model.fit(X, y)

    # Predict next month
    next_month = np.array([[len(values)]])
    prediction = model.predict(next_month)[0]

    prediction = max(0, prediction)

    return round(float(prediction), 2), (
        "Prediction generated using Random Forest Regression."
    )


# -------------------------------------------------
# 3. BUDGET OPTIMIZATION AND RECOMMENDATIONS
# -------------------------------------------------

def make_budget_recommendations(
    monthly_income,
    category_spend,
    forecast_total
):
    """
    Generates personalized budget recommendations.

    Input:
        monthly_income = 30000

        category_spend = {
            "Food": 5000,
            "Shopping": 4000,
            "Transport": 2000
        }

        forecast_total = 18000
    """

    recommendations = []

    monthly_income = float(monthly_income or 0)
    forecast_total = float(forecast_total or 0)

    # Calculate total expenses
    total_expenses = sum(
        float(amount)
        for amount in category_spend.values()
    )

    # Calculate savings
    savings = monthly_income - total_expenses

    # Rule 1: Expenses greater than income
    if total_expenses > monthly_income and monthly_income > 0:

        recommendations.append(
            "Warning: Your expenses are higher than your income. "
            "Reduce unnecessary spending."
        )

    # Rule 2: Savings analysis
    elif monthly_income > 0:

        savings_percentage = (
            savings / monthly_income
        ) * 100

        if savings_percentage < 10:
            recommendations.append(
                "Your savings are below 10%. "
                "Try to save at least 10-20% of your income."
            )

        elif savings_percentage < 20:
            recommendations.append(
                "Your savings are reasonable. "
                "Try gradually increasing them to 20%."
            )

        else:
            recommendations.append(
                "Great! You are maintaining a healthy savings rate."
            )

    else:
        recommendations.append(
            "Add your monthly income to receive savings recommendations."
        )

    # Rule 3: Identify high spending categories
    if total_expenses > 0:

        for category, amount in category_spend.items():

            amount = float(amount)

            percentage = (
                amount / total_expenses
            ) * 100

            if percentage > 40:

                recommendations.append(
                    f"Your spending on {category} is "
                    f"{percentage:.1f}% of total expenses. "
                    "Consider reducing this category's spending."
                )

    # Rule 4: Next month's predicted expenses
    if monthly_income > 0 and forecast_total > monthly_income:

        recommendations.append(
            "Your predicted next-month expenses may exceed "
            "your monthly income. Plan your budget carefully."
        )

    elif monthly_income > 0 and forecast_total > 0:

        remaining = monthly_income - forecast_total

        recommendations.append(
            f"Based on the expense forecast, approximately "
            f"Rs. {remaining:.2f} may remain from your income."
        )

    # Rule 5: No expenses recorded
    if total_expenses == 0:

        recommendations.append(
            "Start recording your daily transactions "
            "to receive better budget recommendations."
        )

    return recommendations
