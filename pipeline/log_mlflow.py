"""Логирование экспериментов baseline и candidate в MLflow."""

import mlflow

from app.model import (
    BaselineRecommender,
    MLRecommender,
    generate_synthetic_train,
    evaluate_recommender,
)

mlflow.set_experiment("dish_recsys")


def log_run(model, name: str, metrics: dict, params: dict):
    """Записывает один run в текущий experiment.

    Args:
        model: объект с атрибутом version.
        name: имя run'а (baseline или candidate).
        metrics: словарь с числовыми метриками (hit_rate, n и т.д.).
        params: словарь параметров модели или типа.
    """
    with mlflow.start_run(run_name=name):
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tag("model_version", model.version)
        mlflow.set_tag("eval_version", "v1")
        print(f"Logged: {name}")


if __name__ == "__main__":
    """Основной сценарий: логирует baseline и candidate."""

    # Baseline
    base = BaselineRecommender()
    m_base = evaluate_recommender(base)
    log_run(base, "baseline", m_base, {"type": "rules"})

    # Candidate
    df = generate_synthetic_train(200)
    contexts = df.to_dict(orient="records")
    targets = df["target_score"].tolist()
    cand = MLRecommender()
    cand.fit(contexts, targets)
    m_cand = evaluate_recommender(cand)
    log_run(cand, "candidate", m_cand, {"type": "random_forest", "n_estimators": 30})

    print("Done. Run: mlflow ui")