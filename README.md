# Рекомендация блюд

Учебный проект под жизненный цикл модели. Главной задачей является рекомендация блюд новому гостю без истории заказов.

## Что где лежит

- `app/model.py` - оба рекомендателя и генерация синтетики
- `app/main.py` - FastAPI (`/recommend`, `/health`, `/version`)
- `pipeline/steps.py` - prepare → evaluate → validate → publish
- `dags/dish_recsys_dag.py` - Airflow DAG
- `eval/eval_set.csv` - 12 проверочных случаев
- MLflow, Docker, GitHub Actions

## Что нужно

Python 3.10+. GPU не требуется.

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Команды

### Полный цикл

```bash
python -c "from pipeline.steps import prepare, evaluate, validate, publish; prepare(); evaluate('baseline'); evaluate('candidate'); validate(0.5); publish()"
```

### Сервис

```bash
uvicorn app.main:app --reload
```

Документация: http://127.0.0.1:8000/docs

### Docker

```bash
docker build -t dish-recsys:v1 .
docker run -p 8000:8000 dish-recsys:v1
```

### Тесты

```bash
pytest tests/ -q
```

## Пример запроса

```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"guests": 2, "daypart": "dinner", "is_weekend": 1}'
```

## Откат

Переключи `MODEL_TYPE=baseline` или возьми `artifacts/release_model.joblib`.

## Ограничения

Масштаб учебный, поскольку маленькое меню, синтетические данные, метрика hit_rate. Для ВКР в последствии можно будет нарастить до SHAP и NDCG.

## С дополнительной информацией можно ознакомиться в project_passport.md
