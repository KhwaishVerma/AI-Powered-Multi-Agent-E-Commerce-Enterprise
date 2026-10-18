import os
import numpy as np
import pandas as pd

RISK_FEATURES = [
    "Fraud_Risk_Score", "Return_Probability", "Delivery_Time",
    "Customer_Satisfaction", "Supplier_Reliability", "Order_Value"
]


def _norm(s, inverse=False):
    x = pd.to_numeric(s, errors="coerce")
    lo, hi = x.min(), x.max()
    if pd.isna(lo) or pd.isna(hi) or hi == lo:
        z = pd.Series(0.5, index=s.index)
    else:
        z = (x - lo) / (hi - lo)
    return 1 - z if inverse else z


def run_risk_intelligence(df, output_dir="."):
    d = df.copy()
    # Composite operational risk: higher fraud/returns/delivery time and lower
    # satisfaction/supplier reliability increase the score.
    components = {
        "Fraud Risk": _norm(d["Fraud_Risk_Score"]),
        "Return Risk": _norm(d["Return_Probability"]),
        "Delivery Risk": _norm(d["Delivery_Time"]),
        "Satisfaction Risk": _norm(d["Customer_Satisfaction"], inverse=True),
        "Supplier Risk": _norm(d["Supplier_Reliability"], inverse=True),
    }
    d["Risk_Score"] = (
        components["Fraud Risk"] * 0.30 +
        components["Return Risk"] * 0.15 +
        components["Delivery Risk"] * 0.20 +
        components["Satisfaction Risk"] * 0.15 +
        components["Supplier Risk"] * 0.20
    ) * 100
    d["Risk_Level"] = pd.cut(
        d["Risk_Score"], bins=[-np.inf, 33.33, 66.66, np.inf],
        labels=["Low", "Medium", "High"]
    ).astype(str)

    risk_dist = d["Risk_Level"].value_counts().reindex(["Low", "Medium", "High"], fill_value=0)
    top = d.nlargest(10, "Risk_Score")
    top_orders = []
    for _, r in top.iterrows():
        top_orders.append({
            "order_id": str(r["Order_ID"]), "customer_id": str(r["Customer_ID"]),
            "warehouse": str(r["Warehouse_ID"]), "category": str(r["Product_Category"]),
            "risk_score": round(float(r["Risk_Score"]), 2), "risk_level": str(r["Risk_Level"]),
            "fraud_risk": round(float(r["Fraud_Risk_Score"]), 2),
            "return_probability": round(float(r["Return_Probability"]), 3),
            "delivery_time": round(float(r["Delivery_Time"]), 2),
        })

    wh = d.groupby("Warehouse_ID").agg(
        orders=("Order_ID", "count"), avg_risk=("Risk_Score", "mean"),
        high_risk=("Risk_Level", lambda x: int((x == "High").sum())),
        avg_fraud=("Fraud_Risk_Score", "mean"), avg_delivery=("Delivery_Time", "mean")
    ).reset_index()
    wh = wh.sort_values("avg_risk", ascending=False)
    warehouse_risk = [
        {"warehouse": str(r.Warehouse_ID), "orders": int(r.orders),
         "avg_risk": round(float(r.avg_risk), 2), "high_risk": int(r.high_risk),
         "avg_fraud": round(float(r.avg_fraud), 2), "avg_delivery": round(float(r.avg_delivery), 2)}
        for r in wh.itertuples()
    ]

    sustainability = {
        "avg_score": round(float(d["Sustainability_Score"].mean()), 2),
        "avg_carbon": round(float(d["Carbon_Emission_kg"].mean()), 2),
        "total_carbon": round(float(d["Carbon_Emission_kg"].sum()), 2),
        "high_sustainability_pct": round(float((d["Sustainability_Score"] >= 75).mean() * 100), 2),
        "low_carbon_pct": round(float((d["Carbon_Emission_kg"] <= d["Carbon_Emission_kg"].median()).mean() * 100), 2),
    }
    cat = d.groupby("Product_Category").agg(
        sustainability=("Sustainability_Score", "mean"), carbon=("Carbon_Emission_kg", "mean"),
        risk=("Risk_Score", "mean"), orders=("Order_ID", "count")
    ).reset_index().sort_values("risk", ascending=False)
    category = [
        {"category": str(r.Product_Category), "orders": int(r.orders),
         "risk": round(float(r.risk), 2), "sustainability": round(float(r.sustainability), 2),
         "carbon": round(float(r.carbon), 2)} for r in cat.itertuples()
    ]

    outputs = {
        "risk_distribution": [{"level": k, "count": int(v), "percentage": round(float(v/len(d)*100), 2)} for k, v in risk_dist.items()],
        "top_orders": top_orders,
        "warehouse_risk": warehouse_risk,
        "components": [{"name": k, "weight": w} for k, w in [("Fraud Risk",30), ("Return Risk",15), ("Delivery Risk",20), ("Satisfaction Risk",15), ("Supplier Risk",20)]],
        "sustainability": sustainability,
        "category": category,
        "method_note": "Risk score is a project dashboard heuristic combining normalized fraud, return, delivery, satisfaction and supplier signals. It is intended for prioritization and does not represent a validated fraud probability model. Sustainability metrics are descriptive summaries of the dataset.",
    }

    os.makedirs(output_dir, exist_ok=True)
    pd.DataFrame(top_orders).to_csv(os.path.join(output_dir, "risk_top_orders.csv"), index=False)
    pd.DataFrame(warehouse_risk).to_csv(os.path.join(output_dir, "risk_warehouse_summary.csv"), index=False)
    pd.DataFrame(category).to_csv(os.path.join(output_dir, "risk_category_summary.csv"), index=False)
    pd.DataFrame(outputs["risk_distribution"]).to_csv(os.path.join(output_dir, "risk_distribution.csv"), index=False)
    pd.DataFrame([sustainability]).to_csv(os.path.join(output_dir, "sustainability_summary.csv"), index=False)
    return outputs
