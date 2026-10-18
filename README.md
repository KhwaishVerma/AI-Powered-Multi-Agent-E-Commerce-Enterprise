# AI-Powered Multi-Agent E-Commerce Enterprise — Step 9

Step 9 is cumulative from Step 8.

## Added: Multi-Agent Orchestration / Agent Center
- Dataset-backed AI Agent Center for the project architecture.
- 13 project agents mapped to their domain and currently available evidence/signals.
- Coordinator-level enterprise signal snapshot.
- Order-level coordinator analysis combining:
  - Decision Tree delivery-category prediction
  - K-Means customer-behaviour cluster assignment
  - Step 8 composite risk score
  - inventory and demand signals
  - sustainability/carbon signals
- Transparent agent coordination flow.
- New APIs:
  - `/api/agent-center`
  - `/api/agent-center/order/<order_id>`

### Important methodology note
"Operational" in the Agent Center means a dataset-backed signal or algorithm is connected to the dashboard for that agent's domain. It does **not** mean that every named agent is implemented as a separate autonomous process. The Coordinator is an orchestration layer over the implemented analytics modules.

## Run
```bash
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000`.

## Step 10 — Demand Intelligence
Adds a Random Forest supervised model for Customer_Demand_Index estimation, feature importance, evaluation metrics, an interactive estimator, and rule-based inventory/pricing/sustainability action signals. Because the dataset contains no timestamp or historical time index, this is demand-index estimation rather than temporal time-series forecasting.


## Step 11 — Logistics & Route Intelligence
Step 11 adds Dijkstra-based route planning over a transparent warehouse logistics-network simulation. The network is derived from warehouse-level shipping distance, logistics cost, traffic and weather observations. Because the dataset has no road-network coordinates or GPS edges, this is an analytical routing model rather than a live map/GPS route.

New module: `algorithms/logistics_intelligence.py`
New API: `/api/logistics-intelligence`
New output: `logistics_route_plan.csv`

## Deployment Candidate

This release includes production deployment files (`Procfile`, `wsgi.py`, `runtime.txt`) and a release-validation record in `RELEASE_VALIDATION.md`. For production, use Gunicorn rather than Flask's development server.
