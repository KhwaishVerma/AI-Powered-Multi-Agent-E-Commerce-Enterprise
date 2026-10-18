from algorithms.decision_tree import train_delivery_tree
from algorithms.kmeans import run_customer_clustering
from algorithms.factor_analysis import run_factor_analysis
from algorithms.optimization import run_optimization
from algorithms.risk_intelligence import run_risk_intelligence
from algorithms.agent_orchestration import run_agent_center, analyze_order
from algorithms.demand_intelligence import train_demand_model, recommend_demand_action
from algorithms.logistics_intelligence import run_logistics_intelligence
from reports import customer_pdf, optimization_pdf, dataset_pdf, all_reports_zip
import pandas as pd
import numpy as np
from flask import Flask, jsonify, render_template, request, send_file

from services.data_service import (
    get_breakdowns,
    get_charts,
    get_insights,
    get_inventory,
    get_inventory_detail,
    get_order,
    get_orders,
    get_overview,
    load_dataset,
)

app = Flask(__name__)
df = load_dataset()


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "dataset": "dataset.csv", "rows": int(len(df)), "columns": int(len(df.columns))})


@app.route("/api/overview")
def overview():
    return jsonify(get_overview(df))


@app.route("/api/charts")
def charts():
    return jsonify(get_charts(df))


@app.route("/api/insights")
def insights():
    return jsonify(get_insights(df))


@app.route("/api/breakdowns")
def breakdowns():
    return jsonify(get_breakdowns(df))


@app.route("/api/orders")
def orders():
    return jsonify(get_orders(
        df,
        search=request.args.get("search", ""),
        status=request.args.get("status", ""),
        category=request.args.get("category", ""),
        warehouse=request.args.get("warehouse", ""),
        page=request.args.get("page", 1, type=int),
        per_page=request.args.get("per_page", 15, type=int),
    ))


@app.route("/api/orders/<order_id>")
def order_detail(order_id):
    result = get_order(df, order_id)
    if result is None:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(result)


@app.route("/api/order-filters")
def order_filters():
    return jsonify({
        "statuses": sorted(df["Order_Status"].dropna().astype(str).unique().tolist()),
        "categories": sorted(df["Product_Category"].dropna().astype(str).unique().tolist()),
        "warehouses": sorted(df["Warehouse_ID"].dropna().astype(str).unique().tolist()),
    })


@app.route("/api/inventory")
def inventory():
    return jsonify(get_inventory(df))


@app.route("/api/inventory/<warehouse_id>")
def inventory_detail(warehouse_id):
    result = get_inventory_detail(df, warehouse_id)
    if result is None:
        return jsonify({"error": "Warehouse not found"}), 404
    return jsonify(result)


@app.route("/api/data")
def data():
    return jsonify(get_overview(df))


@app.route("/api/customer-clusters")
def customer_clusters():
    result = run_customer_clustering(df)
    return jsonify(result)

_FA_CACHE=None

def _fa():
    global _FA_CACHE
    if _FA_CACHE is None: _FA_CACHE=run_factor_analysis(df, output_dir=".")
    return _FA_CACHE

@app.route("/api/factor-analysis")
def factor_analysis():
    return jsonify(_fa())

_OPT_CACHE=None

def _opt():
    global _OPT_CACHE
    if _OPT_CACHE is None: _OPT_CACHE=run_optimization(df)
    return _OPT_CACHE

@app.route("/api/optimization")
def optimization():
    return jsonify(_opt())

_DT_CACHE=None
def _dt():
    global _DT_CACHE
    if _DT_CACHE is None: _DT_CACHE=train_delivery_tree(df)
    return _DT_CACHE

@app.route("/api/decision-tree")
def decision_tree():
    r=_dt()
    return jsonify({"accuracy":round(r["accuracy"]*100,2),"classes":["Fast","Medium","Slow"],
                    "confusion_matrix":r["confusion_matrix"],"feature_importance":r["feature_importance"]})

@app.route("/api/decision-tree/predict",methods=["POST"])
def decision_tree_predict():
    r=_dt(); p=request.get_json(silent=True) or {}
    required=["Shipping_Distance_km","Customer_Satisfaction","Carbon_Emission_kg","Customer_Demand_Index","Warehouse_Utilization"]
    try: vals={k:float(p[k]) for k in required}
    except (KeyError,TypeError,ValueError): return jsonify({"error":"Enter all five numeric values."}),400
    base=df.drop(columns=[c for c in ["Delivery_Time","Delivery_Category","Order_ID","Customer_ID"] if c in df.columns])
    base=pd.get_dummies(base,drop_first=True).replace([np.inf,-np.inf],np.nan).fillna(base.median(numeric_only=True)).fillna(0)
    row=base.iloc[[0]].copy()
    for k,v in vals.items():
        if k in row.columns: row[k]=v
    row=row.reindex(columns=r["features"],fill_value=0)
    pred=r["model"].predict(row)[0]; probs=r["model"].predict_proba(row)[0]
    return jsonify({"prediction":str(pred),"probabilities":{c:round(float(v),4) for c,v in zip(r["model"].classes_,probs)}})

_AGENT_CACHE=None
def _agents():
    global _AGENT_CACHE
    if _AGENT_CACHE is None: _AGENT_CACHE=run_agent_center(df)
    return _AGENT_CACHE

@app.route("/api/agent-center")
def agent_center():
    return jsonify(_agents())

@app.route("/api/agent-center/order/<order_id>")
def agent_order(order_id):
    result=analyze_order(df, order_id)
    if result is None: return jsonify({"error":"Order not found"}),404
    return jsonify(result)

_DEMAND_CACHE=None
def _demand():
    global _DEMAND_CACHE
    if _DEMAND_CACHE is None: _DEMAND_CACHE=train_demand_model(df, output_dir=".")
    return _DEMAND_CACHE

@app.route("/api/demand-intelligence")
def demand_intelligence():
    r=_demand()
    return jsonify({"target":r["target"],"features":r["features"],"metrics":r["metrics"],"feature_importance":r["feature_importance"],"method_note":r["method_note"]})

@app.route("/api/demand-intelligence/predict", methods=["POST"])
def demand_predict():
    r=_demand(); p=request.get_json(silent=True) or {}
    try:
        vals={k:float(p[k]) for k in r["features"]}
    except (KeyError,TypeError,ValueError):
        return jsonify({"error":"Enter all model input values."}),400
    row=pd.DataFrame([vals], columns=r["features"] )
    pred=float(r["model"].predict(row)[0])
    pred=max(0.0, min(1.0, pred))
    actions=recommend_demand_action(pred, vals["Inventory_Level"], vals["Order_Quantity"], vals["Discount_Percentage"], vals["Sustainability_Score"])
    return jsonify({"predicted_demand_index":round(pred,4),"actions":actions})

_LOGISTICS_CACHE=None
def _logistics():
    global _LOGISTICS_CACHE
    if _LOGISTICS_CACHE is None: _LOGISTICS_CACHE=run_logistics_intelligence(df, output_dir=".")
    return _LOGISTICS_CACHE

@app.route("/api/logistics-intelligence")
def logistics_intelligence():
    return jsonify(_logistics())

_RISK_CACHE=None
def _risk():
    global _RISK_CACHE
    if _RISK_CACHE is None: _RISK_CACHE=run_risk_intelligence(df, output_dir=".")
    return _RISK_CACHE

@app.route("/api/risk-intelligence")
def risk_intelligence():
    return jsonify(_risk())



@app.route("/api/dataset")
def dataset_info():
    return jsonify({"source":"dataset.csv","rows":int(len(df)),"columns":int(len(df.columns)),"fields":df.columns.tolist(),"preview":df.head(20).where(pd.notna(df.head(20)), None).to_dict(orient="records")})

@app.route("/reports/<report_name>.pdf")
def export_report(report_name):
    if report_name == "customer-intelligence":
        return send_file(customer_pdf(df, run_customer_clustering(df)), mimetype="application/pdf", as_attachment=True, download_name="Customer_Intelligence_Report.pdf")
    if report_name == "optimization":
        return send_file(optimization_pdf(df, run_optimization(df)), mimetype="application/pdf", as_attachment=True, download_name="Optimization_Intelligence_Report.pdf")
    if report_name == "genetic-algorithm":
        return send_file(optimization_pdf(df, run_optimization(df), ga_only=True), mimetype="application/pdf", as_attachment=True, download_name="Genetic_Algorithm_Report.pdf")
    if report_name == "dataset":
        return send_file(dataset_pdf(df), mimetype="application/pdf", as_attachment=True, download_name="Connected_Dataset_Report.pdf")
    return jsonify({"error":"Unknown report"}),404

@app.route("/reports/all.zip")
def export_all_reports():
    return send_file(all_reports_zip(df, run_customer_clustering(df), run_optimization(df)), mimetype="application/zip", as_attachment=True, download_name="AI_Ecommerce_Reports.zip")

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
