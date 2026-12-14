#!/usr/bin/env bash
set -euo pipefail

python model/data_engineering.py
python model/train_model.py --random-seed 42 --cv-folds 5 --test-size 0.2
python model/explainability.py
