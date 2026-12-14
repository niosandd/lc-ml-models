# Паспорт проекта: Первое Впечатление

Контекстная рекомендация блюд для первичного посещения.

## Задача и пользователь

Главной задачей является рекомендация блюд новому гостю без истории заказов.  
На входе guests, daypart, is_weekend.  
На выходе список recommended_ids и score.

Пользователем является официант или система заведения.

На основе небольшой модели на scikit-learn.  
Версия v1.0. Связано с темой ВКР «Разработка рекомендательной системы подбора блюд для первичного посещения заведения гостем».

## Версии

- Данные являются синтетическими (`generate_synthetic_train`), eval_set.csv v1 (p.s. есть настоящие данные с Серфкофе и Кофемании, но для учебного проекта сформировал генеративные данные похожие на те, что имею)
- Baseline: baseline-rules-v1.
- Кандидат: rf-context-v1 (RandomForestRegressor на 5 признаках контекста).
- Python 3.11, зависимости в requirements.txt.

## Метрика и порог

Главная метрика является hit_rate (доля случаев, где модель вернула хотя бы один рекомендуемый id).  
Порог выпуска: 0.5. На синтетике обычно выше, для учебной задачи достаточно.  
Baseline и кандидат сравниваются на одном и том же eval-наборе.

## Два разобранных случая

1. t08 «компания 6 человек вечером», где edge. Baseline может недодать sharing-блюда. Кандидат лучше реагирует на guests >= 3.
2. t10 «что-нибудь лёгкое утром», где vague. Модель смотрит только на daypart=breakfast и guests=1. Текстовый запрос пока не разбирается (это уже для ВКР).

## MLflow, pipeline, Airflow

Experiment: `dish_recsys`.

- Baseline run ID: `7df6a745a5234b3da9fd4c207c50c0f8`
- Candidate run ID: `1deedaab3abc43e78b95e80097e13d8e` (выбранный выпуск)
- Параметры кандидата: type=random_forest, n_estimators=30
- Метрики: hit_rate (см. artifacts/metrics_*.json)
- Артефакт модели: artifacts/model.joblib, связан с candidate run

Шаги pipeline: prepare → evaluate (baseline + candidate) → validate → publish.  
DAG: `dish_recsys_pipeline`.

Успешный запуск: quality gate проходит при пороге 0.5, создаётся artifacts/validation.json с passed=true.  
Заблокированный запуск: при пороге 1.1 validate поднимает RuntimeError, publish не выполняется.  
Повторный запуск создаёт новые файлы, старые артефакты не портит.

Скриншоты run’ов: artifacts/mlflow_baseline_overview.png, artifacts/mlflow_candidate_overview.png, artifacts/mlflow_baseline_metrics.png, artifacts/mlflow_candidate_metrics.png

## API, Docker, тесты, CI

POST `/recommend`, GET `/health`, GET `/version`.  
Docker-тег: dish-recsys:v1.  
Тесты проверяют health, version, успешный запрос и невалидные guests/daypart.  
CI гоняет тесты и quality gate без внешних сервисов.

## Мониторинг, откат, безопасность

В логах: request_id, daypart, guests, processing_ms, version.  
Сигнал на разбор — падение hit_rate на новых размеченных примерах.  
Rollback: переключить MODEL_TYPE=baseline или взять предыдущий release.  
Inference обычно меньше 100 мс, guests ограничен 1 - 2.  
Валидация входа есть, персональных данных нет, .env в gitignore.
