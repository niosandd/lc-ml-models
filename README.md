# Первое Впечатление
Контекстная рекомендация блюд для первичного посещения заведения.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-Educational-green)
![Status](https://img.shields.io/badge/Status-Ready-brightgreen)
## Установка
```bash
python -m venv .venv
source .venv/bin/activate       
pip install -r requirements.txt
```
## Полный цикл pipeline

```bash
python -c "
from pipeline.steps import prepare, evaluate, validate, publish
prepare()
evaluate('baseline')
evaluate('candidate')
validate(0.5)
publish()
"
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

## Тесты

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

```bash
# Переключение на baseline
export MODEL_TYPE=baseline
uvicorn app.main:app --reload

# Или использование предыдущего релиза
cp artifacts/release_model.joblib artifacts/model.joblib
```


Подробности — в [project_passport.md](project_passport.md).
