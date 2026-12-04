"""Evaluate the trained model on a folder of labelled images.

    python training/evaluate_model.py --data path/to/test_set

The folder needs one sub-folder per category, e.g. test_set/Plastic/*.jpg
(this is what eco_sort_test_set.zip from the notebook contains).
"""
import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             confusion_matrix, precision_recall_fscore_support)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.prediction import (InvalidImageError, ModelUnavailableError, classifier,  # noqa: E402
                                    open_validated_image)


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the ECO_SORT_AI model.")
    parser.add_argument("--data", required=True, type=Path, help="folder with one sub-folder per category")
    parser.add_argument("--out", type=Path, default=Path("training/evaluation_results"))
    args = parser.parse_args()
    if not args.data.is_dir():
        print(f"Folder not found: {args.data}")
        return 1
    try:
        classifier.ensure_loaded()
    except ModelUnavailableError as exc:
        print(exc)
        return 1
    names = classifier.status()["classes"]

    y_true, y_pred, skipped = [], [], 0
    for folder in sorted(p for p in args.data.iterdir() if p.is_dir()):
        if folder.name not in names:
            print(f"Skipping '{folder.name}': not a class of this model.")
            continue
        for image_path in sorted(folder.iterdir()):
            if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            try:
                image, _ = open_validated_image(image_path.read_bytes())
            except InvalidImageError:
                skipped += 1
                continue
            y_true.append(names.index(folder.name))
            y_pred.append(names.index(classifier.predict(image)["category"]))
    if not y_true:
        print("No usable images found.")
        return 1

    ids = np.arange(len(names))
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=ids, average="macro", zero_division=0)
    print(f"\nImages: {len(y_true)} (skipped {skipped})")
    print(f"Accuracy: {accuracy_score(y_true, y_pred):.4f}")
    print(f"Macro precision: {precision:.4f}  recall: {recall:.4f}  F1: {f1:.4f}\n")
    options = dict(labels=ids, target_names=names, zero_division=0)
    print(classification_report(y_true, y_pred, digits=3, **options))

    args.out.mkdir(parents=True, exist_ok=True)
    report = classification_report(y_true, y_pred, output_dict=True, **options)
    pd.DataFrame(report).T.to_csv(args.out / "classification_report.csv")
    figure, axis = plt.subplots(figsize=(9, 8))
    ConfusionMatrixDisplay(confusion_matrix(y_true, y_pred, labels=ids), display_labels=names).plot(
        ax=axis, cmap="Greens", xticks_rotation=45, colorbar=False)
    figure.tight_layout()
    figure.savefig(args.out / "confusion_matrix.png", dpi=150)
    print(f"Saved results to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
