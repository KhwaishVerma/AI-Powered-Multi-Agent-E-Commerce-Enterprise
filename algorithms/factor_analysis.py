from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.stats import chi2

FEATURES = [
    'Order_Quantity','Inventory_Level','Supplier_Reliability','Supplier_Lead_Time',
    'Warehouse_Utilization','Delivery_Time','Shipping_Distance_km','Logistics_Cost',
    'Customer_Demand_Index','Product_Price','Discount_Percentage','Order_Value',
    'Customer_Satisfaction','Return_Probability','Carbon_Emission_kg','Sustainability_Score'
]


def _varimax(Phi, gamma=1.0, q=50, tol=1e-7):
    p, k = Phi.shape
    R = np.eye(k)
    d = 0
    for _ in range(q):
        d_old = d
        Lambda = Phi @ R
        u, s, vh = np.linalg.svd(
            Phi.T @ (Lambda**3 - (gamma / p) * Lambda @ np.diag(np.diag(Lambda.T @ Lambda)))
        )
        R = u @ vh
        d = s.sum()
        if d_old and d / d_old < 1 + tol:
            break
    return Phi @ R


def _paf(R, n_factors=2, max_iter=100, tol=1e-5):
    invR = np.linalg.pinv(R)
    smc = 1 - 1 / np.clip(np.diag(invR), 1e-8, None)
    communalities = np.clip(smc, 0.05, 0.95)
    for _ in range(max_iter):
        reduced = R.copy()
        np.fill_diagonal(reduced, communalities)
        vals, vecs = np.linalg.eigh(reduced)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        vals_k = np.clip(vals[:n_factors], 0, None)
        loadings = vecs[:, :n_factors] * np.sqrt(vals_k)
        new_h2 = np.sum(loadings**2, axis=1)
        if np.max(np.abs(new_h2 - communalities)) < tol:
            communalities = new_h2
            break
        communalities = 0.5 * communalities + 0.5 * new_h2
    reduced = R.copy(); np.fill_diagonal(reduced, communalities)
    vals, vecs = np.linalg.eigh(reduced)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    vals_k = np.clip(vals[:n_factors], 0, None)
    loadings = vecs[:, :n_factors] * np.sqrt(vals_k)
    return loadings, communalities, vals


def _kmo(R):
    invR = np.linalg.pinv(R)
    partial = np.zeros_like(R)
    for i in range(R.shape[0]):
        for j in range(R.shape[1]):
            if i != j:
                partial[i,j] = -invR[i,j] / np.sqrt(max(invR[i,i]*invR[j,j], 1e-12))
    r2 = np.sum(R[np.triu_indices_from(R, 1)]**2)
    p2 = np.sum(partial[np.triu_indices_from(partial, 1)]**2)
    return float(r2 / (r2 + p2)) if (r2 + p2) else 0.0


def _bartlett(R, n):
    p = R.shape[0]
    sign, logdet = np.linalg.slogdet(R)
    if sign <= 0:
        logdet = np.log(np.linalg.det(R + np.eye(p)*1e-8))
    chi_square = -(n - 1 - (2*p + 5)/6) * logdet
    df = p*(p-1)//2
    p_value = chi2.sf(chi_square, df)
    return float(chi_square), int(df), float(p_value)


def run_factor_analysis(df, output_dir=None, n_factors=2):
    out = Path(output_dir) if output_dir else Path(__file__).resolve().parents[1]
    image_dir = out / 'static' / 'images'
    image_dir.mkdir(parents=True, exist_ok=True)

    x = df[FEATURES].apply(pd.to_numeric, errors='coerce').replace([np.inf,-np.inf], np.nan)
    x = x.fillna(x.median(numeric_only=True))
    std = x.std(ddof=0).replace(0, 1)
    z = (x - x.mean()) / std
    R = np.corrcoef(z.to_numpy(), rowvar=False)
    R = np.nan_to_num(R, nan=0.0)
    R = (R + R.T) / 2
    np.fill_diagonal(R, 1.0)

    loadings_raw, communalities, eigenvalues = _paf(R, n_factors=n_factors)
    loadings = _varimax(loadings_raw)
    # Keep a stable sign convention for display.
    for j in range(loadings.shape[1]):
        idx = int(np.argmax(np.abs(loadings[:,j])))
        if loadings[idx,j] < 0:
            loadings[:,j] *= -1

    scores = z.to_numpy() @ np.linalg.pinv(R) @ loadings @ np.linalg.pinv(loadings.T @ np.linalg.pinv(R) @ loadings)
    ss = np.sum(loadings**2, axis=0)
    variance_pct = ss / len(FEATURES) * 100
    cumulative = np.cumsum(variance_pct)
    chi_square, bartlett_df, bartlett_p = _bartlett(R, len(x))
    kmo = _kmo(R)

    # Correlation matrix
    fig, ax = plt.subplots(figsize=(12, 9))
    im = ax.imshow(R, aspect='auto', cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(FEATURES))); ax.set_yticks(range(len(FEATURES)))
    ax.set_xticklabels(FEATURES, rotation=75, ha='right', fontsize=7)
    ax.set_yticklabels(FEATURES, fontsize=7)
    ax.set_title('Correlation Matrix — Factor Analysis Inputs')
    fig.colorbar(im, ax=ax, fraction=.03, pad=.03, label='Correlation')
    fig.tight_layout(); fig.savefig(image_dir/'factor_correlation_heatmap.png', dpi=180, bbox_inches='tight'); plt.close(fig)

    # Scree plot
    fig, ax = plt.subplots(figsize=(8, 4.5))
    n_show = min(10, len(eigenvalues))
    ax.plot(range(1,n_show+1), eigenvalues[:n_show], marker='o')
    ax.axhline(1, linestyle='--', linewidth=1)
    ax.axvline(n_factors, linestyle=':', linewidth=1)
    ax.set_xlabel('Factor / Component Number'); ax.set_ylabel('Eigenvalue')
    ax.set_title('Scree Plot')
    ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(image_dir/'factor_scree_plot.png', dpi=180, bbox_inches='tight'); plt.close(fig)

    # Loading plot
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.axhline(0, linewidth=.8); ax.axvline(0, linewidth=.8)
    ax.scatter(loadings[:,0], loadings[:,1])
    for i, name in enumerate(FEATURES):
        ax.annotate(name, (loadings[i,0], loadings[i,1]), fontsize=7, xytext=(4,4), textcoords='offset points')
    ax.set_xlabel('Factor 1 Loading'); ax.set_ylabel('Factor 2 Loading'); ax.set_title('Rotated Factor Loadings')
    ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(image_dir/'factor_loading_plot.png', dpi=180, bbox_inches='tight'); plt.close(fig)

    # Save artifacts
    pd.DataFrame(R, index=FEATURES, columns=FEATURES).to_csv(out/'factor_correlation_matrix.csv')
    pd.DataFrame({'Variable':FEATURES, 'Communality':communalities}).to_csv(out/'factor_communalities.csv', index=False)
    load_df = pd.DataFrame(loadings, index=FEATURES, columns=[f'Factor_{i+1}' for i in range(n_factors)])
    load_df.to_csv(out/'factor_loadings.csv')
    score_df = pd.DataFrame(scores, columns=[f'Factor_{i+1}_Score' for i in range(n_factors)])
    score_df.to_csv(out/'factor_scores.csv', index=False)
    pd.DataFrame({'Component':range(1,len(eigenvalues)+1), 'Eigenvalue':eigenvalues}).to_csv(out/'factor_eigenvalues.csv', index=False)

    load_records = []
    for name, row in load_df.iterrows():
        load_records.append({'variable':name, **{f'factor_{i+1}':round(float(v),4) for i,v in enumerate(row.values)}, 'communality':round(float(communalities[FEATURES.index(name)]),4)})
    return {
        'variables': FEATURES,
        'n_records': int(len(x)),
        'n_factors': n_factors,
        'kmo': round(kmo,4),
        'bartlett': {'chi_square':round(chi_square,2), 'df':bartlett_df, 'p_value':bartlett_p},
        'variance': [{'factor':i+1,'variance_percent':round(float(variance_pct[i]),2),'cumulative_percent':round(float(cumulative[i]),2)} for i in range(n_factors)],
        'communalities': [{'variable':FEATURES[i], 'value':round(float(communalities[i]),4)} for i in range(len(FEATURES))],
        'loadings': load_records,
        'eigenvalues': [round(float(v),4) for v in eigenvalues[:10]],
        'images': {
            'correlation':'/static/images/factor_correlation_heatmap.png',
            'scree':'/static/images/factor_scree_plot.png',
            'loadings':'/static/images/factor_loading_plot.png'
        }
    }
