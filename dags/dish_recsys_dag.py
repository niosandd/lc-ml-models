"""Airflow DAG для dish recommendation pipeline.

Запускает последовательные шаги: prepare → evaluate (baseline и candidate) → validate → publish.
Расписание ручное (schedule_interval=None).
"""

from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

from pipeline.steps import prepare, evaluate, validate, publish


with DAG(
    dag_id="dish_recsys_pipeline",
    default_args={"owner": "student", "retries": 1},
    description="Контекстная рекомендация блюд: prepare → evaluate → validate → publish",
    schedule_interval=None,
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["ml", "recsys", "lifecycle"],
) as dag:
    """DAG жизненного цикла модели рекомендаций.

    Attributes:
        dag_id: идентификатор DAG.
        default_args: базовые параметры задач (owner, retries).
        schedule_interval: None — только ручной запуск.
        start_date: дата начала истории запусков.
        catchup: False — не догонять пропущенные интервалы.
        tags: метки для фильтрации в UI.
    """

    t_prepare = PythonOperator(
        task_id="prepare",
        python_callable=prepare,
    )
    """Шаг prepare: генерация синтетики и обучение кандидата."""

    t_eval_base = PythonOperator(
        task_id="evaluate_baseline",
        python_callable=evaluate,
        op_kwargs={"model_type": "baseline"},
    )
    """Шаг evaluate_baseline: оценка правила на eval-наборе."""

    t_eval_cand = PythonOperator(
        task_id="evaluate_candidate",
        python_callable=evaluate,
        op_kwargs={"model_type": "candidate"},
    )
    """Шаг evaluate_candidate: оценка обученной модели на том же наборе."""

    t_validate = PythonOperator(
        task_id="validate",
        python_callable=validate,
        op_kwargs={"threshold": 0.5},
    )
    """Шаг validate: quality gate по hit_rate >= 0.5."""

    t_publish = PythonOperator(
        task_id="publish",
        python_callable=publish,
    )
    """Шаг publish: копирование модели в release_model.joblib."""

    # Зависимости: prepare должен завершиться до обеих оценок,
    # обе оценки — до validate, validate — до publish.
    t_prepare >> [t_eval_base, t_eval_cand] >> t_validate >> t_publish