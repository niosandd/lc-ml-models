"""Шаги pipeline для рекомендательной системы блюд.

Последовательность: prepare → evaluate → validate → publish.
Все артефакты пишутся в каталог artifacts/.
"""

import os
import json
import shutil

from app.model import (
    BaselineRecommender,
    MLRecommender,
    generate_synthetic_train,
    evaluate_recommender,
)

ARTIFACTS = "artifacts"
os.makedirs(ARTIFACTS, exist_ok=True)


def prepare():
    """Генерирует синтетику, обучает кандидата и сохраняет модель.

    Returns:
        dict: train_size — количество наблюдений в обучающем наборе.
    """
    print("=== PREPARE ===")
    df = generate_synthetic_train(200)
    df.to_csv(f"{ARTIFACTS}/synthetic_train.csv", index=False)
    contexts = df.to_dict(orient="records")
    targets = df["target_score"].tolist()
    model = MLRecommender()
    model.fit(contexts, targets)
    model.save(f"{ARTIFACTS}/model.joblib")
    print(f"Модель сохранена, train size={len(df)}")
    return {"train_size": len(df)}


def evaluate(model_type: str = "candidate"):
    """Считает метрики на eval-наборе и сохраняет их в JSON.

    Args:
        model_type: "baseline" или "candidate".

    Returns:
        dict: hit_rate, n, avg_score.
    """
    print(f"=== EVALUATE {model_type} ===")
    if model_type == "baseline":
        model = BaselineRecommender()
    else:
        model = MLRecommender(f"{ARTIFACTS}/model.joblib")
    metrics = evaluate_recommender(model)
    with open(f"{ARTIFACTS}/metrics_{model_type}.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(metrics)
    return metrics


def validate(threshold: float = 0.6):
    """Quality gate: проверяет hit_rate кандидата против порога.

    Args:
        threshold: минимально допустимый hit_rate.

    Returns:
        dict: hit_rate, threshold, passed.

    Raises:
        RuntimeError: если hit_rate ниже порога.
    """
    print("=== VALIDATE ===")
    with open(f"{ARTIFACTS}/metrics_candidate.json") as f:
        metrics = json.load(f)
    hit = metrics["hit_rate"]
    passed = hit >= threshold
    result = {"hit_rate": hit, "threshold": threshold, "passed": passed}
    with open(f"{ARTIFACTS}/validation.json", "w") as f:
        json.dump(result, f, indent=2)
    if not passed:
        raise RuntimeError(f"Quality gate failed: hit_rate {hit:.2f} < {threshold}")
    print(f"PASSED: {hit:.2f} >= {threshold}")
    return result


def publish():
    """Копирует модель в release_model.joblib.

    Returns:
        dict: published=True.
    """
    print("=== PUBLISH ===")
    shutil.copy(f"{ARTIFACTS}/model.joblib", f"{ARTIFACTS}/release_model.joblib")
    print("Published release_model.joblib")
    return {"published": True}


if __name__ == "__main__":
    """Полный последовательный прогон pipeline."""
    prepare()
    evaluate("baseline")
    evaluate("candidate")
    validate()
    publish()