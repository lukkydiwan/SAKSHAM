import argparse
import csv
import json
from statistics import mean

import joblib

from catalog import ROOT, snapshot
from profile_input import validate
from ranking import Ranker

DATA = ROOT / "evaluation/v1"
METHODS = ("legacy", "bm25", "embedding")


def metrics(order, judgments):
    if set(order) != set(judgments) or len(order) != len(judgments):
        raise ValueError("Candidate coverage differs or judgments are missing.")
    if any(label not in (0, 1, 2) for label in judgments.values()):
        raise ValueError("Unknown judgment.")
    relevant = {key for key, value in judgments.items() if value == 2}
    precision = len(relevant.intersection(order[:5])) / 5
    recall = len(relevant.intersection(order[:10])) / len(relevant) if relevant else None
    return precision, recall


def evaluate(split):
    rows = snapshot()
    ranker = Ranker(rows, joblib.load(ROOT / "model.joblib"))
    with (DATA / "judgments.csv").open() as file:
        labels = {(r["profile"], int(r["id"])): int(r["label"]) for r in csv.DictReader(file)}
    results = {m: [] for m in METHODS}
    print("profile | method | eligible | strong | P@5 | R@10 | top 5 IDs")
    for case in json.loads((DATA / "profiles.json").read_text()):
        if case["split"] != split:
            continue
        p = validate(case["profile"])
        for method in METHODS:
            order = [r["id"] for r, _ in ranker.rank(p, method)]
            judged = {i: labels[case["id"], i] for i in order}
            strong = sum(v == 2 for v in judged.values())
            precision, recall = metrics(order, judged)
            results[method].append((precision, recall))
            print(case["id"], method, len(order), strong, f"{precision:.3f}",
                  "excluded" if recall is None else f"{recall:.3f}", order[:5], sep=" | ")
    print("\nmethod | profiles | zero strong | mean P@5 | mean R@10")
    for method, values in results.items():
        recalls = [r for _, r in values if r is not None]
        avg_recall = f"{mean(recalls):.3f}" if recalls else "undefined"
        print(method, len(values), len(values)-len(recalls), f"{mean(p for p, _ in values):.3f}",
              avg_recall, sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    evaluate(parser.parse_args().split)
