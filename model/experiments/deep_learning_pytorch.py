from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.compose import ColumnTransformer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from model.preprocessing import build_modeling_frame, validate_training_frame

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "bengaluru_house_prices.csv"


class MLPRegressor(nn.Module):
    def __init__(self, input_dim: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.15),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
        )

    def forward(self, x):
        return self.net(x)


def run_pytorch_experiment(epochs: int = 60, lr: float = 1e-3, seed: int = 42):
    torch.manual_seed(seed)
    np.random.seed(seed)

    raw = pd.read_csv(DATA_PATH)
    validated = validate_training_frame(raw)
    modeling = build_modeling_frame(validated)
    x = modeling.drop(columns=["price"])
    y = modeling["price"].astype(float).values.reshape(-1, 1)

    preprocessor = ColumnTransformer(
        [
            ("num", StandardScaler(), ["total_sqft", "bath", "bhk"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["location"]),
        ]
    )
    x_pre = preprocessor.fit_transform(x)
    x_pre = x_pre.toarray() if hasattr(x_pre, "toarray") else x_pre

    x_train, x_test, y_train, y_test = train_test_split(x_pre, y, test_size=0.2, random_state=seed)
    x_train_t = torch.tensor(x_train, dtype=torch.float32)
    y_train_t = torch.tensor(y_train, dtype=torch.float32)
    x_test_t = torch.tensor(x_test, dtype=torch.float32)

    model = MLPRegressor(input_dim=x_train.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        preds = model(x_train_t)
        loss = loss_fn(preds, y_train_t)
        loss.backward()
        optimizer.step()
        if epoch % 20 == 0:
            print(f"Epoch {epoch}: loss={loss.item():.4f}")

    model.eval()
    with torch.no_grad():
        y_pred = model(x_test_t).numpy().reshape(-1)
    y_true = y_test.reshape(-1)

    metrics = {
        "r2": float(r2_score(y_true, y_pred)),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
    }
    print("PyTorch experiment metrics:", metrics)
    return metrics


if __name__ == "__main__":
    run_pytorch_experiment()
