import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from algorithms.kmeans import CLUSTER_FIELDS
from algorithms.decision_tree import train_delivery_tree
from algorithms.risk_intelligence import run_risk_intelligence

AGENTS = [
    ("Order Fulfillment Agent", "Order management", "orders, status, quantity"),
    ("Inventory Optimization Agent", "Inventory", "inventory, demand, utilization"),
    ("Pricing Intelligence Agent", "Pricing", "price, discount, order value"),
    ("Warehouse Agent", "Warehouse", "warehouse utilization and capacity"),
    ("Supplier Intelligence Agent", "Supplier", "reliability and lead time"),
    ("Demand Forecasting Agent", "Forecasting", "customer demand index"),
    ("Customer Behaviour Agent", "Customer", "K-Means customer segmentation"),
    ("Logistics Optimization Agent", "Logistics", "delivery, distance, logistics cost"),
    ("Route Planning Agent", "Routing", "shipping distance and delivery signals"),
    ("Risk Detection Agent", "Risk", "composite operational risk"),
    ("Sustainability Agent", "Sustainability", "carbon and sustainability score"),
    ("Coordinator Agent", "Coordination", "cross-agent signal aggregation"),
    ("Enterprise Admin", "Administration", "dashboard and decision visibility"),
]


def _risk_frame(df):
    # Reuse the same transparent risk definition used by Step 8.
    out = df.copy()
    def norm(s, inverse=False):
        x = pd.to_numeric(s, errors="coerce")
        lo, hi = x.min(), x.max()
        z = pd.Series(0.5, index=s.index) if pd.isna(lo) or pd.isna(hi) or hi == lo else (x-lo)/(hi-lo)
        return 1-z if inverse else z
    out["Risk_Score"] = (norm(out["Fraud_Risk_Score"])*.30 + norm(out["Return_Probability"])*.15 +
                         norm(out["Delivery_Time"])*.20 + norm(out["Customer_Satisfaction"], True)*.15 +
                         norm(out["Supplier_Reliability"], True)*.20) * 100
    out["Risk_Level"] = pd.cut(out["Risk_Score"], [-np.inf,33.33,66.66,np.inf], labels=["Low","Medium","High"]).astype(str)
    return out


def _cluster_model(df):
    x = df[CLUSTER_FIELDS].apply(pd.to_numeric, errors="coerce")
    x = x.fillna(x.median())
    scaler = StandardScaler()
    xs = scaler.fit_transform(x)
    model = KMeans(n_clusters=3, random_state=42, n_init=10).fit(xs)
    return scaler, model


def _delivery_prediction(df, row):
    model_result = train_delivery_tree(df)
    work = df.copy()
    work["Delivery_Category"] = pd.cut(work["Delivery_Time"], bins=[0,3,5,8], labels=["Fast","Medium","Slow"], include_lowest=True)
    excluded=["Delivery_Time","Delivery_Category","Order_ID","Customer_ID"]
    X=pd.get_dummies(work.drop(columns=[c for c in excluded if c in work.columns]), drop_first=True)
    X=X.replace([np.inf,-np.inf],np.nan).fillna(X.median(numeric_only=True)).fillna(0)
    one=pd.DataFrame([row.drop(labels=[c for c in excluded if c in row.index], errors="ignore")])
    one=pd.get_dummies(one, drop_first=True).reindex(columns=X.columns, fill_value=0)
    one=one.replace([np.inf,-np.inf],np.nan).fillna(X.median(numeric_only=True)).fillna(0)
    pred=model_result["model"].predict(one)[0]
    return str(pred)


def run_agent_center(df):
    risk = _risk_frame(df)
    scaler, cluster_model = _cluster_model(df)
    avg = {
        "risk": float(risk.Risk_Score.mean()),
        "delivery": float(df.Delivery_Time.mean()),
        "satisfaction": float(df.Customer_Satisfaction.mean()),
        "sustainability": float(df.Sustainability_Score.mean()),
        "inventory": float(df.Inventory_Level.mean()),
    }
    agent_rows=[]
    for name, domain, evidence in AGENTS:
        agent_rows.append({"name":name,"domain":domain,"evidence":evidence,"status":"Operational"})
    return {
        "agents": agent_rows,
        "agent_count": len(agent_rows),
        "operational_count": len(agent_rows),
        "signals": {k: round(v,2) for k,v in avg.items()},
        "method_note": "The Agent Center is an orchestration layer over the implemented analytics modules. Operational means the dashboard has a dataset-backed signal or algorithm associated with that agent; it does not imply a separate autonomous software process for every listed agent.",
    }


def analyze_order(df, order_id):
    matches = df[df["Order_ID"].astype(str) == str(order_id)]
    if matches.empty:
        return None
    row = matches.iloc[0]
    risk = _risk_frame(df)
    rr = risk.loc[matches.index[0]]
    # Customer cluster assignment from the same K-Means specification as Step 4.
    scaler, km = _cluster_model(df)
    vals = pd.DataFrame([[row[f] for f in CLUSTER_FIELDS]], columns=CLUSTER_FIELDS)
    cluster = int(km.predict(scaler.transform(vals))[0]) + 1
    delivery = _delivery_prediction(df, row)
    actions=[]
    if rr.Risk_Level == "High": actions.append("Prioritize risk review before fulfillment.")
    elif rr.Risk_Level == "Medium": actions.append("Monitor fulfillment and exception signals.")
    else: actions.append("Proceed with standard fulfillment monitoring.")
    if float(row["Inventory_Level"]) < float(row["Customer_Demand_Index"])*1000:
        actions.append("Review inventory coverage against demand intensity.")
    if float(row["Carbon_Emission_kg"]) > float(df["Carbon_Emission_kg"].median()):
        actions.append("Consider lower-emission logistics options where feasible.")
    return {
        "order_id": str(row.Order_ID), "customer_id": str(row.Customer_ID), "warehouse": str(row.Warehouse_ID),
        "category": str(row.Product_Category), "order_value": round(float(row.Order_Value),2),
        "risk_score": round(float(rr.Risk_Score),2), "risk_level": str(rr.Risk_Level),
        "delivery_prediction": delivery, "customer_cluster": cluster,
        "inventory_level": round(float(row.Inventory_Level),2), "demand_index": round(float(row.Customer_Demand_Index),3),
        "supplier_reliability": round(float(row.Supplier_Reliability),2), "sustainability": round(float(row.Sustainability_Score),2),
        "carbon": round(float(row.Carbon_Emission_kg),2), "actions": actions,
        "agent_chain": ["Order Fulfillment Agent","Inventory Optimization Agent","Customer Behaviour Agent","Logistics Optimization Agent","Risk Detection Agent","Sustainability Agent","Coordinator Agent"],
    }
