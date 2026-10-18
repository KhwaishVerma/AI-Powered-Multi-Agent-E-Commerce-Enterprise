from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "dataset.csv"

REQUIRED_COLUMNS = {
    "Order_ID",
    "Customer_ID",
    "Product_Category",
    "Order_Quantity",
    "Inventory_Level",
    "Warehouse_ID",
    "Delivery_Time",
    "Shipping_Distance_km",
    "Logistics_Cost",
    "Customer_Demand_Index",
    "Product_Price",
    "Discount_Percentage",
    "Order_Value",
    "Customer_Satisfaction",
    "Return_Probability",
    "Carbon_Emission_kg",
    "Sustainability_Score",
    "Weather_Condition",
    "Traffic_Level",
    "Order_Status",
    "Fraud_Risk_Score",
}


def load_dataset() -> pd.DataFrame:
    """Load and validate the project's primary CSV dataset."""
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    df = pd.read_csv(DATASET_PATH, encoding="utf-8-sig")
    df.columns = df.columns.astype(str).str.strip()

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            "Dataset is missing required columns: " + ", ".join(sorted(missing))
        )

    return df


def _round_dict(values, digits=2):
    return {str(k): round(float(v), digits) for k, v in values.items()}


def get_overview(df: pd.DataFrame) -> dict:
    """Calculate dashboard KPIs from the current dataset."""
    return {
        "total_orders": int(len(df)),
        "avg_delivery": round(float(df["Delivery_Time"].mean()), 2),
        "avg_satisfaction": round(float(df["Customer_Satisfaction"].mean()), 2),
        "total_logistics_cost": round(float(df["Logistics_Cost"].sum()), 2),
        "avg_return_probability": round(float(df["Return_Probability"].mean()), 4),
        "avg_sustainability": round(float(df["Sustainability_Score"].mean()), 2),
        "avg_carbon_emission": round(float(df["Carbon_Emission_kg"].mean()), 2),
        "avg_shipping_distance": round(float(df["Shipping_Distance_km"].mean()), 2),
        "avg_order_value": round(float(df["Order_Value"].mean()), 2),
    }


def get_charts(df: pd.DataFrame) -> dict:
    """Return dataset-backed series used by the Step 2 overview charts."""
    delivery = df["Delivery_Time"].value_counts().sort_index()

    category_orders = (
        df.groupby("Product_Category")
        .size()
        .sort_values(ascending=False)
    )

    category_value = (
        df.groupby("Product_Category")["Order_Value"]
        .sum()
        .sort_values(ascending=False)
    )

    traffic = df["Traffic_Level"].value_counts().sort_index()
    weather = df["Weather_Condition"].value_counts().sort_index()

    # A bounded sample keeps the scatter plot responsive while preserving
    # deterministic, dataset-backed observations.
    scatter = df[
        ["Shipping_Distance_km", "Logistics_Cost", "Customer_Satisfaction", "Return_Probability"]
    ].dropna().head(500)

    return {
        "delivery_distribution": {
            "labels": [str(x) for x in delivery.index.tolist()],
            "values": [int(x) for x in delivery.values.tolist()],
        },
        "category_orders": {
            "labels": [str(x) for x in category_orders.index.tolist()],
            "values": [int(x) for x in category_orders.values.tolist()],
        },
        "category_order_value": {
            "labels": [str(x) for x in category_value.index.tolist()],
            "values": [round(float(x), 2) for x in category_value.values.tolist()],
        },
        "traffic": {
            "labels": [str(x) for x in traffic.index.tolist()],
            "values": [int(x) for x in traffic.values.tolist()],
        },
        "weather": {
            "labels": [str(x) for x in weather.index.tolist()],
            "values": [int(x) for x in weather.values.tolist()],
        },
        "logistics_scatter": [
            {
                "x": round(float(row["Shipping_Distance_km"]), 2),
                "y": round(float(row["Logistics_Cost"]), 2),
            }
            for _, row in scatter.iterrows()
        ],
        "satisfaction_return_scatter": [
            {
                "x": round(float(row["Customer_Satisfaction"]), 2),
                "y": round(float(row["Return_Probability"]), 4),
            }
            for _, row in scatter.iterrows()
        ],
    }


def get_insights(df: pd.DataFrame) -> dict:
    """Return descriptive, non-predictive insights calculated from the dataset."""
    top_category = df["Product_Category"].value_counts().idxmax()
    most_common_delivery = int(df["Delivery_Time"].mode().iloc[0])
    top_warehouse = df["Warehouse_ID"].value_counts().idxmax()
    top_traffic = df["Traffic_Level"].value_counts().idxmax()
    top_weather = df["Weather_Condition"].value_counts().idxmax()

    return {
        "top_category_by_orders": str(top_category),
        "top_category_order_count": int(df["Product_Category"].value_counts().max()),
        "most_common_delivery_days": most_common_delivery,
        "most_common_warehouse": str(top_warehouse),
        "most_common_traffic": str(top_traffic),
        "most_common_weather": str(top_weather),
        "top_category_by_order_value": str(
            df.groupby("Product_Category")["Order_Value"].sum().idxmax()
        ),
        "top_category_order_value": round(
            float(df.groupby("Product_Category")["Order_Value"].sum().max()), 2
        ),
    }


def get_breakdowns(df: pd.DataFrame) -> dict:
    """Return compact categorical distributions for the overview."""
    return {
        "order_status": {
            "labels": [str(x) for x in df["Order_Status"].value_counts().index.tolist()],
            "values": [int(x) for x in df["Order_Status"].value_counts().values.tolist()],
        },
        "traffic": {
            "labels": [str(x) for x in df["Traffic_Level"].value_counts().index.tolist()],
            "values": [int(x) for x in df["Traffic_Level"].value_counts().values.tolist()],
        },
        "weather": {
            "labels": [str(x) for x in df["Weather_Condition"].value_counts().index.tolist()],
            "values": [int(x) for x in df["Weather_Condition"].value_counts().values.tolist()],
        },
    }


def _clean_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, float):
        return round(value, 4)
    return value.item() if hasattr(value, "item") else value


def _order_row(row):
    fields = [
        "Order_ID", "Customer_ID", "Product_Category", "Order_Quantity",
        "Inventory_Level", "Warehouse_ID", "Delivery_Time", "Shipping_Distance_km",
        "Logistics_Cost", "Customer_Demand_Index", "Product_Price",
        "Discount_Percentage", "Order_Value", "Payment_Method", "Customer_Satisfaction",
        "Return_Probability", "Carbon_Emission_kg", "Sustainability_Score",
        "Weather_Condition", "Traffic_Level", "Order_Status", "Fraud_Risk_Score",
    ]
    return {field: _clean_value(row[field]) for field in fields}


def get_orders(df: pd.DataFrame, search="", status="", category="", warehouse="", page=1, per_page=15) -> dict:
    """Return a filtered, paginated order table for the dashboard."""
    work = df.copy()
    search = str(search).strip().lower()

    if search:
        mask = (
            work["Order_ID"].astype(str).str.lower().str.contains(search, na=False)
            | work["Customer_ID"].astype(str).str.lower().str.contains(search, na=False)
        )
        work = work[mask]
    if status:
        work = work[work["Order_Status"].astype(str) == status]
    if category:
        work = work[work["Product_Category"].astype(str) == category]
    if warehouse:
        work = work[work["Warehouse_ID"].astype(str) == warehouse]

    total = len(work)
    per_page = max(1, min(int(per_page), 100))
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(int(page), pages))
    start = (page - 1) * per_page
    rows = [_order_row(row) for _, row in work.iloc[start:start + per_page].iterrows()]

    return {"rows": rows, "total": int(total), "page": page, "per_page": per_page, "pages": pages}


def get_order(df: pd.DataFrame, order_id: str):
    """Return one order and its operational context."""
    matches = df[df["Order_ID"].astype(str).str.lower() == str(order_id).strip().lower()]
    if matches.empty:
        return None
    row = matches.iloc[0]
    return _order_row(row)


def get_inventory(df: pd.DataFrame) -> dict:
    """Calculate warehouse-level inventory intelligence from the dataset."""
    work = df.copy()
    grouped = work.groupby("Warehouse_ID", dropna=False).agg(
        inventory_level=("Inventory_Level", "mean"),
        order_quantity=("Order_Quantity", "sum"),
        demand_index=("Customer_Demand_Index", "mean"),
        utilization=("Warehouse_Utilization", "mean"),
        delivery_time=("Delivery_Time", "mean"),
        logistics_cost=("Logistics_Cost", "mean"),
        order_count=("Order_ID", "count"),
    ).reset_index()

    # A transparent dashboard classification: demand relative to available inventory.
    grouped["demand_to_inventory"] = grouped["order_quantity"] / grouped["inventory_level"].replace(0, pd.NA)
    def status(row):
        ratio = float(row["demand_to_inventory"]) if pd.notna(row["demand_to_inventory"]) else 0
        if ratio >= 1.0:
            return "High Demand Pressure"
        if ratio >= 0.70:
            return "Watch"
        return "Stable"

    grouped["inventory_status"] = grouped.apply(status, axis=1)
    grouped = grouped.sort_values("inventory_level", ascending=False)

    rows = []
    for _, row in grouped.iterrows():
        rows.append({
            "warehouse_id": str(row["Warehouse_ID"]),
            "inventory_level": round(float(row["inventory_level"]), 2),
            "order_quantity": int(round(float(row["order_quantity"]))),
            "demand_index": round(float(row["demand_index"]), 3),
            "utilization": round(float(row["utilization"]), 2),
            "delivery_time": round(float(row["delivery_time"]), 2),
            "logistics_cost": round(float(row["logistics_cost"]), 2),
            "order_count": int(row["order_count"]),
            "demand_to_inventory": round(float(row["demand_to_inventory"]), 3),
            "status": row["inventory_status"],
        })

    return {
        "warehouses": rows,
        "totals": {
            "warehouses": len(rows),
            "inventory": round(float(work["Inventory_Level"].sum()), 2),
            "quantity": int(work["Order_Quantity"].sum()),
            "avg_utilization": round(float(work["Warehouse_Utilization"].mean()), 2),
            "avg_demand": round(float(work["Customer_Demand_Index"].mean()), 3),
        },
    }


def get_inventory_detail(df: pd.DataFrame, warehouse_id: str):
    result = get_inventory(df)
    for warehouse in result["warehouses"]:
        if warehouse["warehouse_id"].lower() == str(warehouse_id).lower():
            subset = df[df["Warehouse_ID"].astype(str).str.lower() == str(warehouse_id).lower()]
            return {
                **warehouse,
                "top_categories": [
                    {"category": str(k), "orders": int(v)}
                    for k, v in subset["Product_Category"].value_counts().head(5).items()
                ],
                "order_status": [
                    {"status": str(k), "orders": int(v)}
                    for k, v in subset["Order_Status"].value_counts().items()
                ],
            }
    return None
