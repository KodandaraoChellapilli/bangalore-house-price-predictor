from __future__ import annotations

import numpy as np
import pandas as pd


def kalman_filter_1d(observations: np.ndarray, process_var: float = 1e-4, measurement_var: float = 0.05):
    n = len(observations)
    x_hat = np.zeros(n)
    p = np.zeros(n)
    x_hat[0] = observations[0]
    p[0] = 1.0

    for k in range(1, n):
        # Predict
        x_pred = x_hat[k - 1]
        p_pred = p[k - 1] + process_var
        # Update
        gain = p_pred / (p_pred + measurement_var)
        x_hat[k] = x_pred + gain * (observations[k] - x_pred)
        p[k] = (1 - gain) * p_pred
    return x_hat


def run_state_space_experiment(series: pd.Series):
    values = series.astype(float).values
    smoothed = kalman_filter_1d(values)
    mse = float(np.mean((values - smoothed) ** 2))
    print("Kalman smoothing MSE:", mse)
    return {"mse": mse}


if __name__ == "__main__":
    demo = pd.Series([100, 102, 98, 105, 107, 106, 110, 109], dtype=float)
    run_state_space_experiment(demo)
