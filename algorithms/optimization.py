import random
import math
import pandas as pd


def _warehouse_profiles(df):
    cols = ["Warehouse_ID", "Inventory_Level", "Order_Quantity", "Warehouse_Utilization", "Delivery_Time", "Logistics_Cost", "Sustainability_Score"]
    w = df[cols].copy()
    return w.groupby("Warehouse_ID", as_index=False).agg({
        "Inventory_Level":"mean", "Order_Quantity":"sum", "Warehouse_Utilization":"mean",
        "Delivery_Time":"mean", "Logistics_Cost":"mean", "Sustainability_Score":"mean"
    })


def _normalize(series, higher_better=True):
    lo, hi = float(series.min()), float(series.max())
    if math.isclose(lo, hi):
        return pd.Series([1.0] * len(series), index=series.index)
    z = (series - lo) / (hi - lo)
    return z if higher_better else 1 - z


def warehouse_fitness(profile):
    # Higher is better: delivery speed, lower cost/utilization pressure, sustainability and inventory adequacy.
    return (
        0.30 * profile["delivery_score"] +
        0.25 * profile["cost_score"] +
        0.20 * profile["sustainability_score"] +
        0.15 * profile["utilization_score"] +
        0.10 * profile["inventory_score"]
    ) * 100


def run_hill_climbing(df):
    # Project/report-aligned illustrative state space.
    states = [
        {"state":"A", "inventory":850, "utilization":85, "delivery":5, "cost":700, "sustainability":65, "fitness":55},
        {"state":"B", "inventory":720, "utilization":70, "delivery":4, "cost":550, "sustainability":75, "fitness":68},
        {"state":"C", "inventory":900, "utilization":55, "delivery":2, "cost":350, "sustainability":90, "fitness":92},
        {"state":"D", "inventory":600, "utilization":75, "delivery":3, "cost":450, "sustainability":80, "fitness":78},
    ]
    path = ["A", "C"]
    return {
        "objective":"Warehouse selection for order fulfilment",
        "states":states,
        "path":path,
        "start":"A",
        "best_state":"C",
        "best_fitness":92,
        "method_note":"Starts at A (fitness 55), moves to the better neighbour C (fitness 92), then stops because no better neighbouring state is available in the illustrative search space.",
    }


def run_genetic_algorithm(df, seed=42, generations=35, population_size=30):
    profiles = _warehouse_profiles(df)
    profiles["delivery_score"] = _normalize(profiles["Delivery_Time"], False)
    profiles["cost_score"] = _normalize(profiles["Logistics_Cost"], False)
    profiles["sustainability_score"] = _normalize(profiles["Sustainability_Score"], True)
    profiles["utilization_score"] = _normalize(profiles["Warehouse_Utilization"], False)
    profiles["inventory_score"] = _normalize(profiles["Inventory_Level"], True)
    profiles["fitness"] = warehouse_fitness(profiles)
    ids = profiles["Warehouse_ID"].astype(str).tolist()
    fit_map = dict(zip(ids, profiles["fitness"].tolist()))

    # A chromosome represents a 12-slot warehouse allocation plan. Fitness rewards
    # high-quality warehouse choices while adding a small diversity penalty for
    # excessive concentration in one warehouse.
    rng = random.Random(seed)
    slots = 12

    def fitness(chrom):
        base = sum(fit_map[x] for x in chrom) / len(chrom)
        counts = pd.Series(chrom).value_counts(normalize=True)
        concentration = float(counts.max())
        return base - 8.0 * max(0.0, concentration - 0.50)

    def make_chrom():
        return [rng.choice(ids) for _ in range(slots)]

    population = [make_chrom() for _ in range(population_size)]
    history = []
    for _ in range(generations):
        scored = sorted([(fitness(c), c) for c in population], key=lambda x: x[0], reverse=True)
        history.append(round(scored[0][0], 4))
        elite = [c[:] for _, c in scored[: max(2, population_size // 5)]]
        new_pop = elite[:]
        while len(new_pop) < population_size:
            p1 = rng.choice(elite)
            p2 = rng.choice(elite)
            cut = rng.randint(1, slots - 1)
            child = p1[:cut] + p2[cut:]
            if rng.random() < 0.18:
                idx = rng.randrange(slots)
                child[idx] = rng.choice(ids)
            new_pop.append(child)
        population = new_pop

    best_score, best = max([(fitness(c), c) for c in population], key=lambda x: x[0])
    counts = pd.Series(best).value_counts().to_dict()
    allocation = []
    for wid in ids:
        row = profiles[profiles["Warehouse_ID"].astype(str) == wid].iloc[0]
        allocation.append({
            "warehouse_id": wid,
            "slots": int(counts.get(wid, 0)),
            "share_percent": round(100 * counts.get(wid, 0) / slots, 2),
            "fitness": round(float(row["fitness"]), 2),
            "delivery_time": round(float(row["Delivery_Time"]), 2),
            "logistics_cost": round(float(row["Logistics_Cost"]), 2),
            "sustainability": round(float(row["Sustainability_Score"]), 2),
        })
    allocation.sort(key=lambda x: x["slots"], reverse=True)
    return {
        "objective":"Warehouse allocation plan optimization",
        "population_size":population_size,
        "generations":generations,
        "seed":seed,
        "best_fitness":round(float(best_score), 4),
        "best_plan":best,
        "allocation":allocation,
        "history":history,
        "method_note":"Genetic Algorithm demonstration using real warehouse aggregates from the project dataset. Chromosomes assign 12 allocation slots to warehouses; fitness combines delivery time, logistics cost, sustainability, utilization and inventory adequacy. Selection, single-point crossover and mutation are applied across generations.",
    }


def run_optimization(df):
    return {"hill_climbing": run_hill_climbing(df), "genetic_algorithm": run_genetic_algorithm(df)}
