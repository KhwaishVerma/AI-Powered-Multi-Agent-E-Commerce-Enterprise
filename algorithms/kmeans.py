import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

CLUSTER_FIELDS = [
    "Customer_Demand_Index",
    "Order_Quantity",
    "Order_Value",
    "Product_Price",
    "Discount_Percentage",
    "Return_Probability",
]

def run_customer_clustering(df, n_clusters=3):
    """Run K-Means customer-behaviour clustering on the project dataset."""
    x = df[CLUSTER_FIELDS].copy()
    x = x.apply(pd.to_numeric, errors="coerce")
    x = x.fillna(x.median())

    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x)

    model = KMeans(
        n_clusters=n_clusters,
        random_state=42,
        n_init=10
    )
    labels = model.fit_predict(x_scaled)
    centers = scaler.inverse_transform(model.cluster_centers_)

    counts = pd.Series(labels).value_counts().sort_index()

    clusters = []
    for i in range(n_clusters):
        centroid = {
            field: round(float(centers[i][j]), 2)
            for j, field in enumerate(CLUSTER_FIELDS)
        }
        clusters.append({
            "cluster": i + 1,
            "size": int(counts.get(i, 0)),
            "percentage": round(float(counts.get(i, 0) / len(x) * 100), 2),
            "centroid": centroid,
        })

    return {
        "algorithm": "K-Means",
        "n_clusters": n_clusters,
        "fields": CLUSTER_FIELDS,
        "clusters": clusters,
    }
