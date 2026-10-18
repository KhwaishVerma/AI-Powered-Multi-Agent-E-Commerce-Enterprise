let charts = {};
let orderPage = 1;
const ORDER_PER_PAGE = 15;

async function getJSON(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url} returned ${response.status}`);
    return response.json();
}

function setText(id, value) { const el = document.getElementById(id); if (el) el.textContent = value; }
function formatINR(value) { return `₹${Number(value).toLocaleString("en-IN", {maximumFractionDigits: 0})}`; }
function esc(value) { return String(value ?? "").replace(/[&<>'"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;","\"":"&quot;"}[c])); }
function renderChart(id, config) { if (charts[id]) charts[id].destroy(); charts[id] = new Chart(document.getElementById(id), config); }

function showSection(id) {
    document.querySelectorAll(".section").forEach(s => s.classList.remove("active-section"));
    document.getElementById(id)?.classList.add("active-section");
    document.querySelectorAll(".nav").forEach(n => n.classList.toggle("active", n.dataset.section === id));
    const titles = {overview:"Step 3 — live overview analytics",orders:"Step 3 — order management",inventory:"Step 3 — inventory intelligence",customers:"Step 4 — customer intelligence",dataset:"Connected dataset",logistics:"Step 2 — logistics overview",agents:"Step 9 — multi-agent orchestration",analytics:"Step 6 — factor analysis & statistical intelligence",risk:"Step 8 — risk & sustainability intelligence",demand:"Step 10 — demand & pricing intelligence"};
    setText("page-subtitle", titles[id] || "Enterprise intelligence");
    if (id === "orders") loadOrders();
    if (id === "inventory") loadInventory();
    if (id === "customers") loadCustomerClusters();
    if (id === "dataset") loadDataset();
}

document.querySelectorAll(".nav").forEach(btn => btn.addEventListener("click", () => showSection(btn.dataset.section)));

async function loadHealth() {
    const data = await getJSON("/api/health");
    setText("dataset-meta", `${data.rows.toLocaleString()} records · ${data.columns} fields`);
    const status = document.getElementById("dashboard-status"); status.innerHTML = "<span></span> Dataset Connected"; status.classList.remove("error");
}

async function loadOverview() {
    const data = await getJSON("/api/overview");
    setText("total-orders", data.total_orders.toLocaleString()); setText("avg-satisfaction", data.avg_satisfaction.toFixed(2));
    setText("avg-delivery", `${data.avg_delivery.toFixed(2)} days`); setText("logistics-cost", formatINR(data.total_logistics_cost));
    setText("avg-return", data.avg_return_probability.toFixed(4)); setText("avg-sustainability", data.avg_sustainability.toFixed(2));
    setText("avg-carbon", `${data.avg_carbon_emission.toFixed(2)} kg`); setText("avg-distance", `${data.avg_shipping_distance.toFixed(2)} km`);
}

async function loadCharts() {
    const data = await getJSON("/api/charts");
    renderChart("deliveryChart", {type:"bar",data:{labels:data.delivery_distribution.labels.map(x=>`${x} days`),datasets:[{label:"Orders",data:data.delivery_distribution.values,borderRadius:7}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
    renderChart("categoryChart", {type:"doughnut",data:{labels:data.category_orders.labels,datasets:[{data:data.category_orders.values}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:"bottom"}}}});
    renderChart("logisticsChart", {type:"scatter",data:{datasets:[{label:"Orders",data:data.logistics_scatter,pointRadius:3}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{title:{display:true,text:"Shipping Distance (km)"}},y:{title:{display:true,text:"Logistics Cost"}}}}});
    renderChart("satisfactionChart", {type:"scatter",data:{datasets:[{label:"Orders",data:data.satisfaction_return_scatter,pointRadius:3}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{title:{display:true,text:"Customer Satisfaction"}},y:{title:{display:true,text:"Return Probability"}}}}});
}

async function loadInsights() {
    const data = await getJSON("/api/insights"); setText("top-category", data.top_category_by_orders); setText("top-category-count", `${data.top_category_order_count} records`);
    setText("common-delivery", `${data.most_common_delivery_days} days`); setText("top-warehouse", data.most_common_warehouse); setText("top-value-category", data.top_category_by_order_value); setText("top-value-amount", formatINR(data.top_category_order_value));
}
function renderBars(containerId, labels, values) { const container=document.getElementById(containerId); const max=Math.max(...values,1); container.innerHTML=labels.map((label,i)=>`<div class="bar-row"><div class="bar-label"><span>${esc(label)}</span><b>${values[i]}</b></div><div class="bar-track"><div style="width:${(values[i]/max)*100}%"></div></div></div>`).join(""); }
async function loadBreakdowns() { const data=await getJSON("/api/breakdowns"); renderBars("traffic-bars",data.traffic.labels,data.traffic.values); renderBars("weather-bars",data.weather.labels,data.weather.values); }

async function loadOrderFilters() {
    const data = await getJSON("/api/order-filters");
    for (const [id, values] of [["order-status",data.statuses],["order-category",data.categories],["order-warehouse",data.warehouses]]) {
        const el=document.getElementById(id); el.innerHTML=`<option value="">All ${id.replace("order-","")}${id==="order-status"?"es":"s"}</option>`+values.map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join("");
    }
}

function orderQuery(page=1) {
    const p=new URLSearchParams({page,per_page:ORDER_PER_PAGE,search:document.getElementById("order-search").value,status:document.getElementById("order-status").value,category:document.getElementById("order-category").value,warehouse:document.getElementById("order-warehouse").value});
    return `/api/orders?${p.toString()}`;
}

async function loadOrders() {
    const data=await getJSON(orderQuery(orderPage));
    setText("order-count", `${data.total.toLocaleString()} matching records`); setText("page-info", `Page ${data.page} of ${data.pages}`);
    document.getElementById("prev-page").disabled=data.page<=1; document.getElementById("next-page").disabled=data.page>=data.pages;
    const body=document.getElementById("orders-body");
    if (!data.rows.length) { body.innerHTML='<tr><td colspan="10" class="empty">No orders match the selected filters.</td></tr>'; return; }
    body.innerHTML=data.rows.map(r=>`<tr><td><b>${esc(r.Order_ID)}</b></td><td>${esc(r.Customer_ID)}</td><td>${esc(r.Product_Category)}</td><td>${r.Order_Quantity}</td><td>${formatINR(r.Order_Value)}</td><td>${esc(r.Warehouse_ID)}</td><td>${r.Delivery_Time} days</td><td><span class="status-tag">${esc(r.Order_Status)}</span></td><td>${Number(r.Fraud_Risk_Score).toFixed(2)}</td><td><button class="view-btn" data-order="${esc(r.Order_ID)}">View</button></td></tr>`).join("");
    body.querySelectorAll(".view-btn").forEach(btn=>btn.addEventListener("click",()=>openOrder(btn.dataset.order)));
}

async function openOrder(orderId) {
    const r=await getJSON(`/api/orders/${encodeURIComponent(orderId)}`); setText("modal-order-id", r.Order_ID);
    const fields={Customer_ID:"Customer",Product_Category:"Category",Order_Quantity:"Quantity",Inventory_Level:"Inventory",Warehouse_ID:"Warehouse",Delivery_Time:"Delivery Time (days)",Shipping_Distance_km:"Distance (km)",Logistics_Cost:"Logistics Cost",Customer_Demand_Index:"Demand Index",Product_Price:"Product Price",Discount_Percentage:"Discount %",Order_Value:"Order Value",Payment_Method:"Payment",Customer_Satisfaction:"Satisfaction",Return_Probability:"Return Probability",Carbon_Emission_kg:"Carbon (kg)",Sustainability_Score:"Sustainability",Weather_Condition:"Weather",Traffic_Level:"Traffic",Order_Status:"Status",Fraud_Risk_Score:"Fraud Risk"};
    document.getElementById("order-detail-grid").innerHTML=Object.entries(fields).map(([k,label])=>`<div class="detail-item"><span>${label}</span><b>${k.includes("Cost")||k==="Order_Value"||k==="Product_Price"?formatINR(r[k]):esc(r[k])}</b></div>`).join("");
    document.getElementById("order-modal").classList.remove("hidden");
}

async function loadInventory() {
    const data=await getJSON("/api/inventory"); const t=data.totals;
    setText("inv-warehouses",t.warehouses); setText("inv-total",t.inventory.toLocaleString()); setText("inv-quantity",t.quantity.toLocaleString()); setText("inv-utilization",`${t.avg_utilization.toFixed(2)}%`);
    const body=document.getElementById("inventory-body");
    body.innerHTML=data.warehouses.map(w=>`<tr><td><b>${esc(w.warehouse_id)}</b></td><td>${w.inventory_level.toLocaleString()}</td><td>${w.order_quantity.toLocaleString()}</td><td>${w.demand_index.toFixed(3)}</td><td>${w.utilization.toFixed(2)}%</td><td>${w.delivery_time.toFixed(2)} days</td><td>${formatINR(w.logistics_cost)}</td><td>${w.demand_to_inventory.toFixed(3)}</td><td><span class="status-tag ${w.status.includes("High")?"warn":w.status==="Watch"?"watch":"stable"}">${esc(w.status)}</span></td><td><button class="view-btn inventory-view" data-warehouse="${esc(w.warehouse_id)}">View</button></td></tr>`).join("");
    body.querySelectorAll(".inventory-view").forEach(btn=>btn.addEventListener("click",()=>openInventory(btn.dataset.warehouse)));
}

async function openInventory(warehouseId) {
    const w=await getJSON(`/api/inventory/${encodeURIComponent(warehouseId)}`); setText("modal-warehouse-id",w.warehouse_id);
    document.getElementById("inventory-detail-grid").innerHTML=`
        <div class="detail-item"><span>Inventory Level</span><b>${w.inventory_level.toLocaleString()}</b></div>
        <div class="detail-item"><span>Order Quantity</span><b>${w.order_quantity.toLocaleString()}</b></div>
        <div class="detail-item"><span>Demand Index</span><b>${w.demand_index.toFixed(3)}</b></div>
        <div class="detail-item"><span>Utilization</span><b>${w.utilization.toFixed(2)}%</b></div>
        <div class="detail-item"><span>Avg Delivery</span><b>${w.delivery_time.toFixed(2)} days</b></div>
        <div class="detail-item"><span>Avg Logistics Cost</span><b>${formatINR(w.logistics_cost)}</b></div>
        <div class="detail-item"><span>Demand / Inventory</span><b>${w.demand_to_inventory.toFixed(3)}</b></div>
        <div class="detail-item"><span>Operational Status</span><b>${esc(w.status)}</b></div>
        <div class="detail-wide"><span>Top Categories</span><b>${w.top_categories.map(x=>`${esc(x.category)} (${x.orders})`).join(" · ") || "—"}</b></div>
        <div class="detail-wide"><span>Order Status Distribution</span><b>${w.order_status.map(x=>`${esc(x.status)} (${x.orders})`).join(" · ") || "—"}</b></div>`;
    document.getElementById("inventory-modal").classList.remove("hidden");
}

document.getElementById("apply-order-filters").addEventListener("click",()=>{orderPage=1;loadOrders();});
document.getElementById("clear-order-filters").addEventListener("click",()=>{document.getElementById("order-search").value="";document.getElementById("order-status").value="";document.getElementById("order-category").value="";document.getElementById("order-warehouse").value="";orderPage=1;loadOrders();});
document.getElementById("prev-page").addEventListener("click",()=>{if(orderPage>1){orderPage--;loadOrders();}});
document.getElementById("next-page").addEventListener("click",()=>{orderPage++;loadOrders();});
document.getElementById("close-order").addEventListener("click",()=>document.getElementById("order-modal").classList.add("hidden"));
document.getElementById("close-inventory").addEventListener("click",()=>document.getElementById("inventory-modal").classList.add("hidden"));
["order-modal","inventory-modal"].forEach(id=>document.getElementById(id).addEventListener("click",e=>{if(e.target.id===id)e.target.classList.add("hidden");}));

document.addEventListener("DOMContentLoaded",async()=>{
    try { await Promise.all([loadHealth(),loadOverview(),loadCharts(),loadInsights(),loadBreakdowns(),loadOrderFilters()]); }
    catch(error) { console.error(error); const s=document.getElementById("dashboard-status"); s.innerHTML="<span></span> Data connection error"; s.classList.add("error"); }
});


async function loadCustomerClusters() {
    const container = document.getElementById("customerClusters");
    const summary = document.getElementById("clusterSummary");
    if (!container) return;

    try {
        const data = await getJSON("/api/customer-clusters");

        const labels = [
            "Customer Behaviour Cluster 1",
            "Customer Behaviour Cluster 2",
            "Customer Behaviour Cluster 3"
        ];

        const fieldLabels = {
            Customer_Demand_Index: "Demand Index",
            Order_Quantity: "Order Quantity",
            Order_Value: "Order Value",
            Product_Price: "Product Price",
            Discount_Percentage: "Discount %",
            Return_Probability: "Return Probability"
        };

        container.innerHTML = data.clusters.map((c, i) => `
            <div class="cluster-card">
                <div class="cluster-title">${labels[i] || "Customer Behaviour Cluster " + c.cluster}</div>
                <div class="cluster-size">${c.size.toLocaleString()} records · ${c.percentage}%</div>
                ${Object.entries(c.centroid).map(([key, value]) => `
                    <div class="cluster-metric">
                        <span>${fieldLabels[key] || key}</span>
                        <strong>${value}</strong>
                    </div>
                `).join("")}
            </div>
        `).join("");

        if (summary) {
            summary.textContent =
                `K-Means grouped the ${data.clusters.reduce((s, c) => s + c.size, 0).toLocaleString()} dataset records into ${data.n_clusters} clusters using demand, quantity, order value, price, discount and return probability. Cluster labels are descriptive placeholders; interpret each segment from its calculated centroid values.`;
        }
    } catch (error) {
        console.error("K-Means error:", error);
        container.innerHTML = `<div class="empty-state">Could not load customer clusters.</div>`;
    }
}


async function loadDecisionTree(){
 const a=document.getElementById("dtAccuracy"), f=document.getElementById("dtFeatures"), m=document.getElementById("dtMatrix"); if(!a)return;
 try{const d=await getJSON("/api/decision-tree"); a.textContent=d.accuracy.toFixed(1)+"%";
 const names={"Shipping_Distance_km":"Shipping Distance","Customer_Satisfaction":"Customer Satisfaction","Carbon_Emission_kg":"Carbon Emission","Customer_Demand_Index":"Customer Demand Index","Warehouse_Utilization":"Warehouse Utilization"};
 f.innerHTML=d.feature_importance.map(x=>`<div class="feature-row"><div class="feature-label"><span>${names[x.feature]||x.feature}</span><strong>${x.percentage.toFixed(2)}%</strong></div><div class="feature-bar"><span style="width:${Math.min(x.percentage,100)}%"></span></div></div>`).join("");
 m.innerHTML=d.classes.map((c,i)=>`<tr><th>Actual ${c}</th>${d.confusion_matrix[i].map(v=>`<td>${v}</td>`).join("")}</tr>`).join("");
 }catch(e){console.error(e);f.textContent="Could not load Decision Tree.";}
}
async function predictDelivery(){
 const out=document.getElementById("dtPrediction"); out.textContent="Running Decision Tree...";
 const p={Shipping_Distance_km:+document.getElementById("dtDistance").value,Customer_Satisfaction:+document.getElementById("dtSatisfaction").value,Carbon_Emission_kg:+document.getElementById("dtCarbon").value,Customer_Demand_Index:+document.getElementById("dtDemand").value,Warehouse_Utilization:+document.getElementById("dtUtilization").value};
 try{const r=await fetch("/api/decision-tree/predict",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(p)}),d=await r.json();if(!r.ok)throw Error(d.error||"Prediction failed");out.innerHTML=`<div class="prediction-main">Predicted: ${d.prediction}</div><div class="prediction-probs">${Object.entries(d.probabilities).map(([k,v])=>`<span>${k}: ${(v*100).toFixed(1)}%</span>`).join("")}</div>`;}catch(e){out.textContent=e.message;}
}

loadDecisionTree();


async function loadFactorAnalysis(){
 const k=document.getElementById("faKmo"); if(!k)return;
 try{
  const d=await getJSON("/api/factor-analysis");
  setText("faKmo", d.kmo.toFixed(4));
  setText("faBartlett", d.bartlett.chi_square.toLocaleString());
  setText("faBartlettSub", `df ${d.bartlett.df} · p ${d.bartlett.p_value < 0.0001 ? "< 0.0001" : d.bartlett.p_value.toFixed(4)}`);
  setText("faVar1", `${d.variance[0].variance_percent.toFixed(2)}%`);
  setText("faVar2", `${d.variance[1].variance_percent.toFixed(2)}%`);
  document.getElementById("faCorrelation").src=d.images.correlation;
  document.getElementById("faScree").src=d.images.scree;
  document.getElementById("faLoadingsImage").src=d.images.loadings;
  document.getElementById("faLoadings").innerHTML=d.loadings.map(x=>`<tr><td><b>${esc(x.variable)}</b></td><td>${x.factor_1.toFixed(4)}</td><td>${x.factor_2.toFixed(4)}</td><td>${x.communality.toFixed(4)}</td></tr>`).join("");
  const note = d.bartlett.p_value < 0.05
    ? `Bartlett's test is statistically significant (χ²=${d.bartlett.chi_square.toFixed(2)}, df=${d.bartlett.df}, p<0.05), so the correlation matrix contains relationships suitable for factor-analysis exploration. The KMO value is ${d.kmo.toFixed(4)}. The first two factors explain ${d.variance[1].cumulative_percent.toFixed(2)}% of the standardized-variable variance in this implementation.`
    : `Bartlett's test is not statistically significant in this implementation; interpret the factor solution cautiously.`;
  document.getElementById("faNotes").innerHTML=`<p>${note}</p><p><b>Project variables:</b> ${d.variables.map(esc).join(", ")}</p><p><b>Method note:</b> identifiers and categorical fields are excluded. The dashboard uses a two-factor principal-axis-style extraction with varimax rotation so the analysis remains reproducible without an external factor-analysis package.</p>`;
 }catch(e){console.error(e);document.getElementById("faNotes").textContent="Could not load Factor Analysis.";}
}
loadFactorAnalysis();

async function loadOptimization(){
 const root=document.getElementById("optimization"); if(!root)return;
 try{
  const d=await getJSON("/api/optimization");
  const hc=d.hill_climbing, ga=d.genetic_algorithm;
  setText("hcBest", `${hc.best_state} · ${hc.best_fitness}`);
  setText("hcPath", `Search path: ${hc.path.join(" → ")}`);
  setText("gaBest", ga.best_fitness.toFixed(2));
  setText("gaPopulation", ga.population_size);
  setText("gaGenerations", `${ga.generations} generations · seed ${ga.seed}`);
  document.getElementById("hcStates").innerHTML=hc.states.map(s=>`<tr><td><b>${s.state}</b></td><td>${s.inventory}</td><td>${s.utilization}%</td><td>${s.delivery} days</td><td>₹${s.cost}</td><td>${s.sustainability}</td><td><b>${s.fitness}</b></td></tr>`).join("");
  document.getElementById("hcNote").textContent=hc.method_note;
  document.getElementById("gaAllocation").innerHTML=ga.allocation.map(a=>`<tr><td><b>${esc(a.warehouse_id)}</b></td><td>${a.slots}</td><td>${a.share_percent}%</td><td>${a.fitness.toFixed(2)}</td><td>${a.delivery_time.toFixed(2)} days</td><td>₹${a.logistics_cost.toFixed(2)}</td><td>${a.sustainability.toFixed(2)}</td></tr>`).join("");
  document.getElementById("gaNote").textContent=ga.method_note;
  const canvas=document.getElementById("gaFitnessChart");
  if(window.Chart && canvas){
   if(window.gaFitnessChart) window.gaFitnessChart.destroy();
   window.gaFitnessChart=new Chart(canvas,{type:"line",data:{labels:ga.history.map((_,i)=>i+1),datasets:[{label:"Best fitness",data:ga.history,tension:.25,borderWidth:2,pointRadius:1.5,fill:false}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:true}},scales:{x:{title:{display:true,text:"Generation"}},y:{title:{display:true,text:"Fitness"}}}}});
  }
 }catch(e){console.error(e);document.getElementById("hcNote").textContent="Could not load optimization analysis.";}
}
loadOptimization();

async function loadRiskIntelligence(){
 const root=document.getElementById("risk"); if(!root)return;
 try{
  const d=await getJSON("/api/risk-intelligence");
  const total=d.risk_distribution.reduce((s,x)=>s+x.count,0);
  const high=d.risk_distribution.find(x=>x.level==="High")||{count:0,percentage:0};
  const avg=d.warehouse_risk.reduce((s,x)=>s+x.avg_risk*x.orders,0)/Math.max(total,1);
  setText("riskHigh",high.count.toLocaleString()); setText("riskHighSub",`${high.percentage.toFixed(2)}% of ${total.toLocaleString()} records`);
  setText("riskAvg",avg.toFixed(2)); setText("riskSustain",d.sustainability.avg_score.toFixed(2)); setText("riskCarbon",d.sustainability.avg_carbon.toFixed(2));
  document.getElementById("riskComponents").innerHTML=d.components.map(x=>`<div class="feature-row"><div class="feature-label"><span>${esc(x.name)}</span><strong>${x.weight}%</strong></div><div class="feature-bar"><span style="width:${x.weight}%"></span></div></div>`).join("");
  document.getElementById("riskOrders").innerHTML=d.top_orders.map(x=>`<tr><td><b>${esc(x.order_id)}</b></td><td>${esc(x.customer_id)}</td><td>${esc(x.warehouse)}</td><td>${esc(x.category)}</td><td><b>${x.risk_score}</b></td><td>${esc(x.risk_level)}</td><td>${x.fraud_risk}</td><td>${x.return_probability}</td><td>${x.delivery_time} d</td></tr>`).join("");
  document.getElementById("riskWarehouses").innerHTML=d.warehouse_risk.map(x=>`<tr><td><b>${esc(x.warehouse)}</b></td><td>${x.orders}</td><td>${x.avg_risk}</td><td>${x.high_risk}</td><td>${x.avg_fraud}</td><td>${x.avg_delivery} d</td></tr>`).join("");
  const s=d.sustainability;
  document.getElementById("sustainabilityMetrics").innerHTML=`<div class="risk-summary-item"><span>Average Sustainability Score</span><strong>${s.avg_score}</strong></div><div class="risk-summary-item"><span>Total Carbon</span><strong>${s.total_carbon} kg</strong></div><div class="risk-summary-item"><span>Score ≥ 75</span><strong>${s.high_sustainability_pct}%</strong></div><div class="risk-summary-item"><span>At or below median carbon</span><strong>${s.low_carbon_pct}%</strong></div>`;
  document.getElementById("riskNote").innerHTML=`<p>${esc(d.method_note)}</p><p><b>Interpretation:</b> this section prioritizes records for review using a transparent composite heuristic. It should not be interpreted as a calibrated fraud probability or as a causal sustainability model.</p>`;
  const canvas=document.getElementById("riskDistributionChart"); if(window.Chart&&canvas){ if(window.riskDistributionChart)window.riskDistributionChart.destroy(); window.riskDistributionChart=new Chart(canvas,{type:"doughnut",data:{labels:d.risk_distribution.map(x=>x.level),datasets:[{data:d.risk_distribution.map(x=>x.count)}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:"bottom"}}}}); }
 }catch(e){console.error(e);document.getElementById("riskNote").textContent="Could not load Risk Center.";}
}
loadRiskIntelligence();

async function loadAgentCenter(){
 const root=document.getElementById("agents"); if(!root)return;
 try{
  const d=await getJSON("/api/agent-center");
  setText("agentCount",d.agent_count); setText("agentOperational",d.operational_count); setText("agentRisk",d.signals.risk.toFixed(2)); setText("agentDelivery",d.signals.delivery.toFixed(2)+" d");
  const grid=document.getElementById("agentGrid");
  grid.innerHTML=d.agents.map(a=>`<div class="agent-card"><h3>${esc(a.name)}</h3><p><b>Domain:</b> ${esc(a.domain)}</p><p><b>Evidence:</b> ${esc(a.evidence)}</p><span class="agent-status">${esc(a.status)}</span></div>`).join("");
  const s=d.signals;
  document.getElementById("agentSignals").innerHTML=`<div class="risk-summary-item"><span>Average Customer Satisfaction</span><strong>${s.satisfaction}</strong></div><div class="risk-summary-item"><span>Average Sustainability</span><strong>${s.sustainability}</strong></div><div class="risk-summary-item"><span>Average Inventory Level</span><strong>${s.inventory}</strong></div><div class="risk-summary-item"><span>Average Delivery</span><strong>${s.delivery} days</strong></div>`;
  document.getElementById("agentNote").innerHTML=`<p>${esc(d.method_note)}</p><p><b>Coordinator role:</b> aggregate outputs from the specialized analytics layers into one order-level enterprise view. The coordinator is an orchestration layer in this dashboard, not a claim that every listed agent is a separately deployed autonomous process.</p>`;
 }catch(e){console.error(e);document.getElementById("agentNote").textContent="Could not load Agent Center.";}
}
async function analyzeAgentOrder(){
 const id=document.getElementById("agentOrderId").value.trim(); const out=document.getElementById("agentOrderResult");
 if(!id){out.textContent="Enter an Order ID.";return;} out.textContent="Running coordinator analysis...";
 try{const r=await fetch("/api/agent-center/order/"+encodeURIComponent(id)),d=await r.json(); if(!r.ok)throw Error(d.error||"Analysis failed");
 out.innerHTML=`<div><b>Order ${esc(d.order_id)}</b> · ${esc(d.category)} · Warehouse ${esc(d.warehouse)}</div><div class="result-grid"><div><small>Risk</small><strong>${d.risk_score} · ${esc(d.risk_level)}</strong></div><div><small>Delivery model</small><strong>${esc(d.delivery_prediction)}</strong></div><div><small>Customer cluster</small><strong>${d.customer_cluster}</strong></div><div><small>Inventory</small><strong>${d.inventory_level}</strong></div><div><small>Demand index</small><strong>${d.demand_index}</strong></div><div><small>Sustainability</small><strong>${d.sustainability}</strong></div></div><div><b>Agent chain:</b> ${d.agent_chain.map(esc).join(" → ")}</div><ul class="agent-actions">${d.actions.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>`;
 }catch(e){out.textContent=e.message;}
}
loadAgentCenter();

async function loadDemandIntelligence(){
 const root=document.getElementById("demand"); if(!root)return;
 try{
  const d=await getJSON("/api/demand-intelligence");
  setText("demandR2", d.metrics.r2.toFixed(3));
  setText("demandMAE", d.metrics.mae.toFixed(4));
  setText("demandRMSE", d.metrics.rmse.toFixed(4));
  setText("demandFeatureCount", d.features.length);
  const labels={Order_Quantity:"Order Quantity",Inventory_Level:"Inventory Level",Supplier_Reliability:"Supplier Reliability",Supplier_Lead_Time:"Supplier Lead Time",Warehouse_Utilization:"Warehouse Utilization",Delivery_Time:"Delivery Time",Shipping_Distance_km:"Shipping Distance",Logistics_Cost:"Logistics Cost",Product_Price:"Product Price",Discount_Percentage:"Discount Percentage",Order_Value:"Order Value",Customer_Satisfaction:"Customer Satisfaction",Return_Probability:"Return Probability",Carbon_Emission_kg:"Carbon Emission",Sustainability_Score:"Sustainability Score"};
  document.getElementById("demandFeatures").innerHTML=d.feature_importance.map(x=>`<div class="feature-row"><div class="feature-label"><span>${esc(labels[x.feature]||x.feature)}</span><strong>${x.percentage.toFixed(2)}%</strong></div><div class="feature-bar"><span style="width:${Math.min(x.percentage,100)}%"></span></div></div>`).join("");
  document.getElementById("demandNote").innerHTML=`<p>${esc(d.method_note)}</p><p><b>Training records:</b> ${d.metrics.train_records} · <b>Test records:</b> ${d.metrics.test_records} · <b>Target:</b> ${esc(d.target)}</p>`;
  const defaults={Order_Quantity:3,Inventory_Level:700,Supplier_Reliability:0.8,Supplier_Lead_Time:5,Warehouse_Utilization:50,Delivery_Time:4,Shipping_Distance_km:500,Logistics_Cost:500,Product_Price:500,Discount_Percentage:10,Order_Value:1500,Customer_Satisfaction:4,Return_Probability:0.15,Carbon_Emission_kg:13,Sustainability_Score:70};
  const container=document.getElementById("demandForm");
  const labels2=labels;
  container.innerHTML=d.features.map(f=>`<label>${esc(labels2[f])}<input id="demand_${f}" type="number" step="any" value="${defaults[f] ?? 0}"></label>`).join("");
 }catch(e){console.error(e);document.getElementById("demandNote").textContent="Could not load Demand Intelligence.";}
}
async function predictDemand(){
 const out=document.getElementById("demandPrediction"); out.textContent="Estimating demand...";
 const ids=["Order_Quantity","Inventory_Level","Supplier_Reliability","Supplier_Lead_Time","Warehouse_Utilization","Delivery_Time","Shipping_Distance_km","Logistics_Cost","Product_Price","Discount_Percentage","Order_Value","Customer_Satisfaction","Return_Probability","Carbon_Emission_kg","Sustainability_Score"];
 const p={}; ids.forEach(k=>p[k]=+document.getElementById("demand_"+k).value);
 try{const r=await fetch("/api/demand-intelligence/predict",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(p)}),d=await r.json();if(!r.ok)throw Error(d.error||"Prediction failed");out.innerHTML=`<div class="prediction-main">Estimated Demand Index: ${d.predicted_demand_index.toFixed(4)}</div><div class="demand-action-grid"><span><b>Inventory:</b> ${esc(d.actions.demand_action)}</span><span><b>Pricing:</b> ${esc(d.actions.pricing_signal)}</span><span><b>Sustainability:</b> ${esc(d.actions.sustainability_action)}</span><span><b>Inventory coverage:</b> ${d.actions.inventory_coverage}×</span></div>`;}catch(e){out.textContent=e.message;}
}
loadDemandIntelligence();

async function loadLogisticsIntelligence(){
 const root=document.getElementById("logistics"); if(!root)return;
 try{
  const d=await getJSON("/api/logistics-intelligence");
  setText("routeWarehouses",d.network.nodes.length-1); setText("routeEdges",d.network.edges); setText("routeDistance",d.summary.avg_distance.toFixed(2)+" km"); setText("routeCost","₹"+d.summary.avg_logistics_cost.toFixed(2));
  const rows=document.getElementById("routeTable");
  rows.innerHTML=d.routes.map(x=>`<tr><td><b>${esc(x.warehouse)}</b></td><td class="route-table-path">${x.route.map(esc).join(" → ")}</td><td>${x.hops}</td><td>${x.route_score}</td><td>${esc(x.traffic)}</td><td>${esc(x.weather)}</td><td>${x.avg_delivery_days} d</td></tr>`).join("");
  const select=document.getElementById("routeWarehouse");
  select.innerHTML=d.routes.map(x=>`<option value="${esc(x.warehouse)}">${esc(x.warehouse)}</option>`).join("");
  const render=()=>{const x=d.routes.find(r=>r.warehouse===select.value)||d.routes[0];document.getElementById("routeResult").innerHTML=`<div class="route-path">${x.route.map(esc).join(" → ")}</div><div class="route-meta"><span><b>Route score</b><br>${x.route_score}</span><span><b>Distance</b><br>${x.avg_distance_km} km</span><span><b>Delivery</b><br>${x.avg_delivery_days} days</span><span><b>Traffic</b><br>${esc(x.traffic)}</span><span><b>Weather</b><br>${esc(x.weather)}</span><span><b>Route pressure</b><br>${x.route_pressure}</span></div>`;};
  select.addEventListener("change",render); render();
  document.getElementById("routeNote").innerHTML=`<p>${esc(d.method_note)}</p><p><b>Network:</b> ${d.network.nodes.length-1} warehouses + ${esc(d.network.hub)} with ${d.network.edges} simulated edges.</p>`;
 }catch(e){console.error(e);document.getElementById("routeNote").textContent="Could not load Logistics Intelligence.";}
}
loadLogisticsIntelligence();


async function loadDataset(){
 const root=document.getElementById("dataset"); if(!root)return;
 try{
  const d=await getJSON("/api/dataset");
  setText("dsSource",d.source); setText("dsRows",d.rows.toLocaleString()); setText("dsCols",d.columns);
  const head=document.getElementById("datasetHead"), body=document.getElementById("datasetBody");
  head.innerHTML="<tr>"+d.fields.map(x=>`<th>${esc(x)}</th>`).join("")+"</tr>";
  body.innerHTML=d.preview.map(r=>"<tr>"+d.fields.map(k=>`<td>${esc(r[k])}</td>`).join("")+"</tr>").join("");
  document.getElementById("datasetFields").innerHTML=d.fields.map(x=>`<span>${esc(x)}</span>`).join("");
 }catch(e){console.error(e);setText("dsStatus","Error");}
}

function exportReport(name){ window.location.href=`/reports/${name}.pdf`; }
function exportAllReports(){ window.location.href="/reports/all.zip"; }

// Load Customer Intelligence on initial dashboard load as well as when the section is opened.
loadCustomerClusters();
