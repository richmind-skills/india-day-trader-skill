# Colab notebooks (`REQ-STORE-03`)

Notebooks here are copied or synced to `G:\My Drive\india-trader\colab\` so heavy walk-forward and calibration runs can run in Google Colab without loading your laptop while reusing the exact repository evaluation code (`india_core/eval_framework.py`).

## Files

- `walkforward_evaluation.ipynb`: mounts Google Drive when running on Colab (`google.colab.drive`), reads archived snapshots, executes chronological/walk-forward evaluation, computes standard metrics and baselines, and writes reproducibility metadata (`build_reproducibility_record`).

## Reproducibility check

Because the notebook imports and invokes `india_core.eval_framework` directly with identical inputs, seed (`INDIA_EVAL_SEED`), and `data_version`, Colab and local execution produce identical results.
