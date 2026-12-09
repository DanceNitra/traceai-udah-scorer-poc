"""
score_4curve.py

Purpose: Pre-registered statistical comparison of U/D/A/H joint features vs. H alone.
Method: 
  - Leave-One-Out Cross-Validation (LOOCV) for AUC estimation.
  - Paired bootstrap for the difference in AUCs.
  - No subjective thresholds. Pure statistical evaluation.
  
Note: This script is an independent analytical tool. It does not modify or 
impact the core zero-dependency `udah-scorer` package. It requires pandas, 
numpy, and scikit-learn.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
import json
import hashlib

# ==========================================
# 0. Frozen Parameters (Locked before data arrival)
# ==========================================
FROZEN_CONFIG = {
    "combiner_model": "LogisticRegression(solver='lbfgs', max_iter=1000)",
    "cv_method": "LeaveOneOut",
    "bootstrap_iterations": 10000,
    "confidence_interval": 0.95,
    "primary_metric": "AUC_4curve - AUC_H",
    "improvement_threshold": 0.05,
    # 升级后的 4 曲线特征：包含均值、A为零的比例、以及 D 的方向变化次数
    "feature_set_4curve": ["U_mean", "D_mean", "A_mean", "H_mean", "A_zero_ratio", "D_dir_changes"],
    # 单 H 特征：仅用 H 均值作为 Baseline
    "feature_set_H": ["H_mean"]
}

def load_data(filepath):
    """Loads CSV data with features and a 'label' column (1=Loop, 0=Normal)."""
    df = pd.read_csv(filepath)
    df = df.dropna()
    return df

def loocv_auc(X, y, model):
    """
    Leave-One-Out Cross-Validation for AUC.
    No sample is scored by a model that saw it during training.
    Scaler is fitted on the fly inside the loop to prevent data leakage.
    """
    n_samples = len(y)
    y_true = []
    y_scores = []
    
    for i in range(n_samples):
        X_train = np.delete(X, i, axis=0)
        y_train = np.delete(y, i, axis=0)
        X_test = X[i:i+1]
        y_test = y[i:i+1]
        
        if len(np.unique(y_train)) < 2:
            continue # Skip if training set has only one class
            
        # Fit scaler ONLY on the training fold
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        model.fit(X_train_scaled, y_train)
        prob = model.predict_proba(X_test_scaled)[0, 1]
        
        y_true.append(y_test[0])
        y_scores.append(prob)
    
    if len(y_scores) == 0:
        return 0.5 # Fallback if all folds skipped
        
    return roc_auc_score(y_true, y_scores)

def paired_bootstrap_delta(y, X_h, X_4c, n_iterations, model):
    """
    Paired Bootstrap test for the difference in AUCs.
    Computes the one-sided 95% lower bound.
    Scaler is fitted inside the bootstrap loop.
    """
    n_samples = len(y)
    deltas = []
    
    for _ in range(n_iterations):
        idx = np.random.choice(n_samples, n_samples, replace=True)
        y_boot = y[idx]
        
        if len(np.unique(y_boot)) < 2:
            continue
            
        X_h_boot = X_h[idx]
        X_4c_boot = X_4c[idx]
        
        # Scale H
        scaler_h = StandardScaler()
        X_h_boot_scaled = scaler_h.fit_transform(X_h_boot)
        model.fit(X_h_boot_scaled, y_boot)
        auc_h = roc_auc_score(y_boot, model.predict_proba(X_h_boot_scaled)[:, 1])
        
        # Scale 4C
        scaler_4c = StandardScaler()
        X_4c_boot_scaled = scaler_4c.fit_transform(X_4c_boot)
        model.fit(X_4c_boot_scaled, y_boot)
        auc_4c = roc_auc_score(y_boot, model.predict_proba(X_4c_boot_scaled)[:, 1])
        
        deltas.append(auc_4c - auc_h)
        
    if len(deltas) == 0:
        return 0.0, 0.0
        
    deltas = np.array(deltas)
    lower_bound = np.percentile(deltas, (1 - FROZEN_CONFIG["confidence_interval"]) * 100)
    mean_delta = np.mean(deltas)
    
    return mean_delta, lower_bound

def run_pipeline(data_filepath):
    print(f"Loading data from {data_filepath}...")
    df = load_data(data_filepath)
    
    y = df["label"].values
    X_h = df[FROZEN_CONFIG["feature_set_H"]].values
    X_4c = df[FROZEN_CONFIG["feature_set_4curve"]].values
    
    model = LogisticRegression(solver='lbfgs', max_iter=1000)
    
    print("Running Leave-One-Out Cross-Validation...")
    auc_h = loocv_auc(X_h, y, model)
    auc_4c = loocv_auc(X_4c, y, model)
    
    print("Running Paired Bootstrap (10,000 iterations)...")
    mean_delta, lower_bound = paired_bootstrap_delta(
        y, X_h, X_4c, FROZEN_CONFIG["bootstrap_iterations"], model
    )
    
    report = {
        "dataset_size": len(y),
        "AUC_H_alone": round(auc_h, 4),
        "AUC_4curve": round(auc_4c, 4),
        "delta_AUC": round(auc_4c - auc_h, 4),
        "bootstrap_mean_delta": round(mean_delta, 4),
        "bootstrap_95_lower_bound": round(lower_bound, 4),
        "is_improvement_significant": bool(lower_bound > 0),
        "meets_frozen_threshold": bool(lower_bound > FROZEN_CONFIG["improvement_threshold"]),
        "config_hash": hashlib.sha256(json.dumps(FROZEN_CONFIG, sort_keys=True).encode()).hexdigest()
    }
    
    print("\n=== FINAL STATISTICAL REPORT ===")
    print(json.dumps(report, indent=4))
    
    with open("4curve_validation_report.json", "w") as f:
        json.dump(report, f, indent=4)
        
    print("Report saved to 4curve_validation_report.json")

if __name__ == "__main__":
    # Example execution (uncomment and provide actual data path when available)
    # run_pipeline("loop_vs_normal_features.csv")
    pass