import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

TARGET = "Customer_Demand_Index"
FEATURES = [
    "Order_Quantity", "Inventory_Level", "Supplier_Reliability", "Supplier_Lead_Time",
    "Warehouse_Utilization", "Delivery_Time", "Shipping_Distance_km", "Logistics_Cost",
    "Product_Price", "Discount_Percentage", "Order_Value", "Customer_Satisfaction",
    "Return_Probability", "Carbon_Emission_kg", "Sustainability_Score"
]


def train_demand_model(df, output_dir="."):
    work = df.copy()
    X = work[FEATURES].apply(pd.to_numeric, errors="coerce")
    y = pd.to_numeric(work[TARGET], errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median())
    valid = y.notna()
    X, y = X.loc[valid], y.loc[valid]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42
    )
    model = RandomForestRegressor(
        n_estimators=250, max_depth=8, min_samples_leaf=4,
        random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    metrics = {
        "mae": float(mean_absolute_error(y_test, pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_test, pred))),
        "r2": float(r2_score(y_test, pred)),
        "train_records": int(len(X_train)),
        "test_records": int(len(X_test)),
    }
    importance = pd.DataFrame({"feature": FEATURES, "importance": model.feature_importances_})
    importance["percentage"] = importance["importance"] * 100
    importance = importance.sort_values("importance", ascending=False).reset_index(drop=True)

    os.makedirs(output_dir, exist_ok=True)
    importance.to_csv(os.path.join(output_dir, "demand_feature_importance.csv"), index=False)
    pd.DataFrame([metrics]).to_csv(os.path.join(output_dir, "demand_model_metrics.csv"), index=False)

    return {
        "model": model,
        "features": FEATURES,
        "metrics": metrics,
        "feature_importance": importance.to_dict(orient="records"),
        "target": TARGET,
        "method_note": (
            "Because the project dataset has no timestamp or historical time index, this module performs "
            "supervised demand-index estimation rather than temporal time-series forecasting. "
            "The target is Customer_Demand_Index and the model uses operational, pricing, customer and sustainability variables."
        ),
    }


def recommend_demand_action(demand_index, inventory_level, order_quantity, discount, sustainability):
    demand = float(demand_index)
    inventory = float(inventory_level)
    qty = float(order_quantity)
    discount = float(discount)
    sustainability = float(sustainability)

    coverage = inventory / max(qty, 1.0)
    if demand >= 0.70 and coverage < 4:
        action = "Increase replenishment priority"
    elif demand >= 0.70:
        action = "Maintain high-demand inventory coverage"
    elif demand <= 0.30 and coverage > 8:
        action = "Review excess-inventory exposure"
    else:
        action = "Maintain current inventory policy"

    if discount >= 25 and demand <= 0.45:
        pricing = "Review discount effectiveness"
    elif demand >= 0.70 and discount < 10:
        pricing = "Evaluate demand-sensitive pricing"
    else:
        pricing = "No immediate pricing signal"

    if sustainability < 50:
        sustainability_action = "Review lower-emission fulfillment options"
    else:
        sustainability_action = "Sustainability indicator within current monitoring range"

    return {
        "inventory_coverage": round(coverage, 2),
        "demand_action": action,
        "pricing_signal": pricing,
        "sustainability_action": sustainability_action,
    }
