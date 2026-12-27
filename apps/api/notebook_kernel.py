"""Deterministic simulated notebook kernel — **no code is executed**.

Ported from the Huntstrong Notebook reference: a cell's source is matched against a
fixed rule table and answered with a canned output (`text` | `table` | `bars` |
`metrics`) plus the variables it would have defined. There is no eval, no subprocess
and no interpreter here — the label "simulated" travels with every result so a
notebook can never be mistaken for real execution.
"""

SIMULATED = "simulated kernel — no code is executed"


def _has(s, *needles):
    return any(n in s for n in needles)


def run_cell(source, score=0.8124):
    """Return {"output": {...}, "vars": [...], "simulated": True} for one cell."""
    s = (source or "").lower()
    vars_ = []
    if ("df =" in s) or _has(s, "read_csv", "read_parquet"):
        vars_.append({"name": "df", "type": "DataFrame", "value": "(891, 12)"})
    if "x_train" in s:
        vars_ += [{"name": "X_train", "type": "DataFrame", "value": "(712, 9)"},
                  {"name": "y_train", "type": "Series", "value": "(712,)"},
                  {"name": "X_val", "type": "DataFrame", "value": "(179, 9)"}]
    if "model" in s and _has(s, "fit", "xgb", "lgbm", "tabnet"):
        vars_.append({"name": "model", "type": "XGBClassifier", "value": "n_estimators=600"})
    if "preds" in s:
        vars_.append({"name": "preds", "type": "ndarray", "value": "(179,) float64"})
    if "random_state" in s:
        vars_.append({"name": "RANDOM_STATE", "type": "int", "value": "42"})
    if "pipeline" in s:
        name = "vision" if "vision" in s else ("asr" if "asr" in s else "clf")
        vars_.append({"name": name, "type": "Pipeline", "value": "ready"})

    def out(o):
        return {"output": o, "vars": vars_, "simulated": True}

    if _has(s, "roc_auc_score", "accuracy_score", "cross_val_score"):
        auc = min(0.968, score + 0.006)
        return out({"kind": "metrics", "title": "Validation results", "items": [
            {"label": "ROC AUC", "value": "%.4f" % auc},
            {"label": "Accuracy", "value": "%.4f" % (auc - 0.052)},
            {"label": "Log loss", "value": "%.4f" % (0.62 - auc / 3)},
            {"label": "Val rows", "value": "179"}],
            "loss": [0.69, 0.61, 0.55, 0.50, 0.46, 0.43, 0.41, 0.40],
            "note": "Score posted to the sprint board — your row moved up."})
    if _has(s, ".fit(", "train_test_split"):
        return out({"kind": "metrics", "title": "Training — 600 trees, early stopping off", "items": [
            {"label": "Train AUC", "value": "0.9721"},
            {"label": "Val AUC", "value": "%.4f" % min(0.962, score + 0.004)},
            {"label": "Best iteration", "value": "487"},
            {"label": "Elapsed", "value": "6.8s"}],
            "loss": [0.69, 0.58, 0.49, 0.43, 0.39, 0.36, 0.34, 0.33, 0.325],
            "note": "Feature importance: Sex_male 0.41 · Fare 0.18 · Age 0.14 · Pclass_3 0.11"})
    if "describe()" in s:
        return out({"kind": "table", "caption": "df.describe() — numeric columns",
                    "columns": ["", "Survived", "Pclass", "Age", "Fare"],
                    "rows": [["count", "891.00", "891.00", "714.00", "891.00"],
                             ["mean", "0.38", "2.31", "29.70", "32.20"],
                             ["std", "0.49", "0.84", "14.53", "49.69"],
                             ["min", "0.00", "1.00", "0.42", "0.00"],
                             ["50%", "0.00", "3.00", "28.00", "14.45"],
                             ["max", "1.00", "3.00", "80.00", "512.33"]]})
    if "value_counts" in s:
        netflix = ("netflix" in s) or ("'type'" in s)
        return out({"kind": "bars", "title": "Titles by type" if netflix else "Value counts",
                    "labels": ["Movie", "TV Show"] if netflix else ["3rd class", "1st class", "2nd class"],
                    "values": [6131, 2676] if netflix else [491, 216, 184]})
    if _has(s, "plt.", ".plot(", "hist", "bar("):
        by_class = ("pclass" in s) or ("class" in s)
        return out({"kind": "bars", "title": "Survival rate by passenger class" if by_class else "Distribution",
                    "labels": ["1st", "2nd", "3rd"] if by_class else ["0–10", "10–20", "20–30", "30–40", "40–50", "50+"],
                    "values": [0.63, 0.47, 0.24] if by_class else [64, 102, 220, 167, 89, 72],
                    "unit": "" if by_class else " rows"})
    if ".head()" in s:
        return out({"kind": "table", "caption": "df.head()",
                    "columns": ["PassengerId", "Survived", "Pclass", "Name", "Sex", "Age", "Fare"],
                    "rows": [["1", "0", "3", "Braund, Mr. Owen Harris", "male", "22.0", "7.25"],
                             ["2", "1", "1", "Cumings, Mrs. John Bradley", "female", "38.0", "71.28"],
                             ["3", "1", "3", "Heikkinen, Miss. Laina", "female", "26.0", "7.92"],
                             ["4", "1", "1", "Futrelle, Mrs. Jacques Heath", "female", "35.0", "53.10"],
                             ["5", "0", "3", "Allen, Mr. William Henry", "male", "35.0", "8.05"]]})
    if _has(s, "read_csv", "read_parquet", "datasets.", "pipeline"):
        shape = ("(1460, 81)" if "house" in s else "(7043, 21)" if "churn" in s
                 else "(9400000, 11)" if "crypto" in s else "(38200000, 19)" if "taxi" in s else "(891, 12)")
        text = ("Pipeline loaded — weights cached on runtime disk.\nDevice: cuda:0" if "pipeline" in s
                else "%s\nLoaded in 0.84s · memory 212 MB" % shape)
        return out({"kind": "text", "text": text})
    import re
    prints = [m.group(1).strip() for m in re.finditer(r"print\(([^)]*)\)", source or "")]
    if prints:
        lines = []
        for p in prints:
            q = re.fullmatch(r"""['"](.*)['"]""", p)
            if q:
                lines.append(q.group(1))
            elif "shape" in p:
                lines.append("(891, 12)")
            elif "scores" in p:
                lines.append("[0.851 0.839 0.862 0.844 0.857]  mean 0.8506")
            else:
                lines.append(p.replace("'", "").replace('"', ""))
        return out({"kind": "text", "text": "\n".join(lines)})
    if "import" in s:
        return out({"kind": "text", "text": "✓ imports ready"})
    if not (source or "").strip():
        return out({"kind": "text", "text": ""})
    return out({"kind": "text", "text": "Done in 0.42s"})


RUNTIMES = [
    {"id": "cpu", "label": "CPU", "detail": "4 vCPU · 16 GB RAM"},
    {"id": "t4", "label": "GPU T4", "detail": "16 GB VRAM · 29 GB RAM"},
    {"id": "a100", "label": "GPU A100", "detail": "40 GB VRAM · 83 GB RAM"},
    {"id": "tpu", "label": "TPU v2-8", "detail": "8 cores · 64 GB HBM"},
]

DATASETS = [
    {"id": "titanic", "name": "Titanic — Machine Learning from Disaster", "owner": "kaggle",
     "size": "60 KB", "rows": "891 rows", "cols": "12 cols"},
    {"id": "house", "name": "House Prices — Advanced Regression", "owner": "kaggle",
     "size": "450 KB", "rows": "1,460 rows", "cols": "81 cols"},
    {"id": "netflix", "name": "Netflix Movies and TV Shows", "owner": "shivamb",
     "size": "2.9 MB", "rows": "8,807 rows", "cols": "12 cols"},
    {"id": "churn", "name": "Telco Customer Churn", "owner": "blastchar",
     "size": "955 KB", "rows": "7,043 rows", "cols": "21 cols"},
]

MODELS = [
    {"id": "xgb", "name": "xgboost / xgboost", "task": "Tabular · gradient boosting"},
    {"id": "bert", "name": "google / bert-base-uncased", "task": "Text · masked LM"},
    {"id": "resnet", "name": "microsoft / resnet-50", "task": "Vision · classification"},
    {"id": "lgbm", "name": "microsoft / lightgbm", "task": "Tabular · gradient boosting"},
]
