# metriq-harvest

Preflight schema, provenance, and calibration-drift QA toolkit for Unitary Foundation's Metriq ecosystem (metriq-gym and metriq-data).

## Quickstart Commands

    python -m unittest discover -s tests -v
    python -m metriq_harvest.cli examples/wit_valid_gym.json --baseline 0.994,0.995,0.997,0.996 --ref-value 0.85
    python -m metriq_harvest.cli examples/qv_drifted_incomplete.json --baseline 0.71,0.72,0.70,0.73

## 3-Month Roadmap

1. Month 1: Full metriq-gym and metriq-data contract adapters + batch CSV/JSON normalizer.
2. Month 2: Cached baseline sync from metriq-data dist series + z-score/IQR drift diagnostics.
3. Month 3: GitHub Action, pre-commit hook, docs, and PyPI release (pip install metriq-harvest).

## License
MIT License - Copyright (c) 2026 Alen Kurian
