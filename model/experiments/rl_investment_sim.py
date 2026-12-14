from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass
class MarketState:
    price_growth: float
    rental_yield: float
    interest_rate: float


class PropertyInvestmentEnv:
    def __init__(self, seed: int = 42):
        self.seed = seed
        random.seed(seed)
        self.state = self._sample_state()

    def _sample_state(self) -> MarketState:
        return MarketState(
            price_growth=random.uniform(-0.03, 0.15),
            rental_yield=random.uniform(0.02, 0.07),
            interest_rate=random.uniform(0.06, 0.12),
        )

    def step(self, action: int):
        # action: 0 hold cash, 1 buy property
        s = self.state
        if action == 1:
            reward = (s.price_growth + s.rental_yield) - s.interest_rate
        else:
            reward = 0.03  # notional risk-free return
        self.state = self._sample_state()
        return self.state, reward


def q_learning_demo(episodes: int = 500, alpha: float = 0.1, gamma: float = 0.95, epsilon: float = 0.1):
    env = PropertyInvestmentEnv()
    q = {"buy": 0.0, "hold": 0.0}
    for _ in range(episodes):
        action = random.choice([0, 1]) if random.random() < epsilon else (1 if q["buy"] > q["hold"] else 0)
        _, reward = env.step(action)
        key = "buy" if action == 1 else "hold"
        q[key] = q[key] + alpha * (reward + gamma * max(q["buy"], q["hold"]) - q[key])
    print("RL simulation Q-values:", q)
    return q


if __name__ == "__main__":
    q_learning_demo()
