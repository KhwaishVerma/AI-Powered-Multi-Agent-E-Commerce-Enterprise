import heapq
from pathlib import Path
import pandas as pd

TRAFFIC_FACTOR = {"Low": 1.00, "Medium": 1.12, "High": 1.28}
WEATHER_FACTOR = {"Clear": 1.00, "Fog": 1.10, "Rain": 1.16, "Storm": 1.28}


def _warehouse_profiles(df):
    g = df.groupby("Warehouse_ID", dropna=False).agg(
        orders=("Order_ID", "count"),
        avg_distance=("Shipping_Distance_km", "mean"),
        avg_cost=("Logistics_Cost", "mean"),
        avg_delivery=("Delivery_Time", "mean"),
        avg_carbon=("Carbon_Emission_kg", "mean"),
        traffic=("Traffic_Level", lambda x: x.mode().iat[0] if not x.mode().empty else "Medium"),
        weather=("Weather_Condition", lambda x: x.mode().iat[0] if not x.mode().empty else "Clear"),
    ).reset_index()
    g["traffic_factor"] = g["traffic"].map(TRAFFIC_FACTOR).fillna(1.12)
    g["weather_factor"] = g["weather"].map(WEATHER_FACTOR).fillna(1.10)
    g["route_pressure"] = g["avg_distance"] * g["traffic_factor"] * g["weather_factor"]
    return g


def _dijkstra(graph, source, target):
    dist = {node: float("inf") for node in graph}
    prev = {node: None for node in graph}
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        current, node = heapq.heappop(heap)
        if current != dist[node]:
            continue
        if node == target:
            break
        for nxt, weight in graph[node]:
            candidate = current + weight
            if candidate < dist[nxt]:
                dist[nxt] = candidate
                prev[nxt] = node
                heapq.heappush(heap, (candidate, nxt))
    if dist[target] == float("inf"):
        return [], None
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = prev[node]
    return path[::-1], dist[target]


def run_logistics_intelligence(df, output_dir="."):
    profiles = _warehouse_profiles(df)
    warehouses = profiles["Warehouse_ID"].astype(str).tolist()
    hub = "ENTERPRISE-HUB"
    graph = {w: [] for w in warehouses + [hub]}

    # The graph is a transparent logistics-network simulation derived from
    # warehouse-level distance, cost, traffic and weather observations.
    p = profiles.set_index("Warehouse_ID")
    ordered = sorted(warehouses)
    for i, w in enumerate(ordered):
        nxt = ordered[(i + 1) % len(ordered)]
        for a, b in [(w, nxt)]:
            edge = ((p.loc[a, "avg_distance"] + p.loc[b, "avg_distance"]) / 2) * ((p.loc[a, "traffic_factor"] + p.loc[b, "traffic_factor"]) / 2) * ((p.loc[a, "weather_factor"] + p.loc[b, "weather_factor"]) / 2)
            graph[a].append((b, float(edge)))
            graph[b].append((a, float(edge)))

    # Add two-hop alternative links so Dijkstra has an actual routing choice.
    for i in range(len(ordered)):
        a = ordered[i]
        b = ordered[(i + 2) % len(ordered)]
        edge = ((p.loc[a, "avg_distance"] + p.loc[b, "avg_distance"]) / 2) * 0.92 * ((p.loc[a, "traffic_factor"] + p.loc[b, "traffic_factor"]) / 2)
        graph[a].append((b, float(edge)))
        graph[b].append((a, float(edge)))

    # Warehouse-to-hub edges represent the observed direct fulfillment leg.
    for w in warehouses:
        direct = p.loc[w, "avg_distance"] * p.loc[w, "traffic_factor"] * p.loc[w, "weather_factor"]
        graph[w].append((hub, float(direct)))
        graph[hub].append((w, float(direct)))

    routes = []
    for w in ordered:
        path, score = _dijkstra(graph, w, hub)
        profile = p.loc[w]
        routes.append({
            "warehouse": w,
            "route": path,
            "hops": max(len(path) - 1, 0),
            "route_score": round(float(score), 2),
            "avg_distance_km": round(float(profile.avg_distance), 2),
            "avg_logistics_cost": round(float(profile.avg_cost), 2),
            "avg_delivery_days": round(float(profile.avg_delivery), 2),
            "traffic": str(profile.traffic),
            "weather": str(profile.weather),
            "route_pressure": round(float(profile.route_pressure), 2),
        })

    route_df = pd.DataFrame(routes)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    route_df.to_csv(out / "logistics_route_plan.csv", index=False)

    traffic_counts = df["Traffic_Level"].value_counts().to_dict()
    weather_counts = df["Weather_Condition"].value_counts().to_dict()
    return {
        "network": {"nodes": warehouses + [hub], "edges": int(sum(len(v) for v in graph.values()) / 2), "hub": hub},
        "routes": routes,
        "traffic_distribution": [{"level": str(k), "count": int(v)} for k, v in traffic_counts.items()],
        "weather_distribution": [{"condition": str(k), "count": int(v)} for k, v in weather_counts.items()],
        "summary": {
            "warehouses": len(warehouses),
            "avg_distance": round(float(df["Shipping_Distance_km"].mean()), 2),
            "avg_logistics_cost": round(float(df["Logistics_Cost"].mean()), 2),
            "avg_delivery": round(float(df["Delivery_Time"].mean()), 2),
        },
        "method_note": "Dijkstra's shortest-path algorithm is applied to a transparent logistics-network simulation derived from warehouse-level distance, logistics cost, traffic and weather observations. The dataset does not contain road-network coordinates or GPS edges, so the network is an analytical routing model rather than a live map route.",
    }
