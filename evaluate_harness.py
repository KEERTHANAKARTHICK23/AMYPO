"""
Evaluation harness - benchmarks the scoring engine's agreement with
human-assigned scores. Mirrors the "scoring-agreement evaluation script"
AMYPO says it will provide; this local version lets you self-check before
submission, and doubles as the source of the "Evaluation report" submission
artifact (item 7 in Submission Requirements).

Usage:
  python evaluate_harness.py --benchmark data/benchmark_human_scores.json

The benchmark file format is a list of:
  {"submission_id": ..., "question_id": ..., "rubric_id": ...,
   "answer_text": ..., "human_score": <float>}

Outputs mean absolute error and Pearson correlation between model score and
human_score, per AMYPO's "Scoring Accuracy" judging criterion (45% weight).
"""

from __future__ import annotations

import argparse
import json
import statistics

from app.rubric_store import get_store
from app.scoring import score_answer


def load_benchmark(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def pearson_correlation(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2:
        return float("nan")
    mean_x, mean_y = statistics.mean(xs), statistics.mean(ys)
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    std_x = statistics.pstdev(xs)
    std_y = statistics.pstdev(ys)
    if std_x == 0 or std_y == 0:
        return float("nan")
    return cov / (len(xs) * std_x * std_y)


def run(benchmark_path: str):
    store = get_store()
    benchmark = load_benchmark(benchmark_path)

    model_scores, human_scores = [], []
    rows = []

    for item in benchmark:
        rubric = store.get(item["rubric_id"])
        model_score, max_score, _ = score_answer(item["answer_text"], rubric)
        human_score = item["human_score"]

        model_scores.append(model_score)
        human_scores.append(human_score)
        rows.append(
            {
                "submission_id": item["submission_id"],
                "model_score": model_score,
                "human_score": human_score,
                "abs_error": round(abs(model_score - human_score), 2),
                "max_score": max_score,
            }
        )

    mae = statistics.mean(r["abs_error"] for r in rows) if rows else float("nan")
    corr = pearson_correlation(model_scores, human_scores)

    print(f"{'submission_id':<15}{'model':>8}{'human':>8}{'abs_err':>10}")
    for r in rows:
        print(f"{r['submission_id']:<15}{r['model_score']:>8}{r['human_score']:>8}{r['abs_error']:>10}")

    print()
    print(f"n = {len(rows)}")
    print(f"Mean Absolute Error: {mae:.3f}")
    print(f"Pearson correlation with human scores: {corr:.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--benchmark",
        default="data/benchmark_human_scores.json",
        help="Path to a JSON file of human-graded submissions",
    )
    args = parser.parse_args()
    run(args.benchmark)
