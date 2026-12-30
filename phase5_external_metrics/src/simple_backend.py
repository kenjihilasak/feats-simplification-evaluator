"""SIMPLE Score with its per-example predictive uncertainty."""

import math
from importlib.metadata import version
from pathlib import Path
from typing import Any, Mapping, Sequence

from metric_backend import MetricPrediction


class SimpleBackend:
    def __init__(self, config: Mapping[str, Any], cache_root: Path):
        self.alias = str(config["alias"])
        self.batch_size = int(config["batch_size"])
        self.model_id = str(config["model_id"])
        self.revision = str(config["revision"])
        self.device = config.get("device")
        self.cache_root = cache_root
        self.scorer = None

    def prepare(self) -> None:
        from simple_score import SIMPLE

        self.scorer = SIMPLE.from_pretrained(
            self.model_id, revision=self.revision, cache_dir=self.cache_root,
            device=self.device, batch_size=self.batch_size,
        )

    def predict_batch(self, pairs: Sequence[tuple[str, str]]) -> list[MetricPrediction]:
        if self.scorer is None:
            raise RuntimeError("SIMPLE backend has not been prepared.")
        result = self.scorer.score(
            sources=[original for original, _ in pairs],
            candidates=[candidate for _, candidate in pairs],
        )
        if len(result.mu) != len(pairs) or len(result.sigma) != len(pairs):
            raise RuntimeError("SIMPLE returned misaligned scores or uncertainties.")
        predictions = []
        for mu, sigma in zip(result.mu, result.sigma):
            if not -1.0 <= mu <= 1.0 or not math.isfinite(sigma) or sigma <= 0:
                raise ValueError("Invalid SIMPLE score or uncertainty.")
            predictions.append(MetricPrediction(float(mu), {"sigma": float(sigma)}))
        return predictions

    def provenance(self) -> Mapping[str, Any]:
        return {
            "model_id": self.model_id,
            "revision": self.revision,
            "simple_score_version": version("simple-score"),
            "batch_size": self.batch_size,
        }

    def close(self) -> None:
        self.scorer = None
