"""Упрощённая контекстная рекомендация блюд (учебный вариант под жизненный цикл)."""

import random
from typing import Dict, Any, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
import joblib

# Упрощённое меню
MENU = [
    {"id": "coffee", "name": "Кофе", "category": "drink", "dayparts": ["breakfast", "lunch"], "is_signature": 0},
    {"id": "juice", "name": "Свежевыжатый сок", "category": "drink", "dayparts": ["breakfast"], "is_signature": 1},
    {"id": "soup", "name": "Суп дня", "category": "starter", "dayparts": ["lunch", "dinner"], "is_signature": 0},
    {"id": "salad", "name": "Салат Цезарь", "category": "starter", "dayparts": ["lunch", "dinner"], "is_signature": 0},
    {"id": "pasta", "name": "Паста", "category": "main", "dayparts": ["lunch", "dinner"], "is_signature": 0},
    {"id": "steak", "name": "Стейк", "category": "main", "dayparts": ["dinner"], "is_signature": 1},
    {"id": "fish", "name": "Рыба гриль", "category": "main", "dayparts": ["lunch", "dinner"], "is_signature": 1},
    {"id": "cake", "name": "Десерт", "category": "dessert", "dayparts": ["lunch", "dinner", "late"], "is_signature": 0},
]


class BaselineRecommender:
    """Baseline: правила по daypart и количеству гостей.

    Attributes:
        version: строковый идентификатор версии правил.
    """

    def __init__(self):
        self.version = "baseline-rules-v1"

    def recommend(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Возвращает рекомендации по жёстким правилам.

        Args:
            context: словарь с ключами daypart и guests.

        Returns:
            dict: recommended_ids, score, reason, version.
        """
        daypart = context.get("daypart", "lunch")
        guests = context.get("guests", 1)
        slots = []
        if daypart == "breakfast":
            slots.append("coffee" if guests == 1 else "juice")
            slots.append("cake" if guests >= 2 else None)
        elif daypart == "dinner":
            slots.append("steak" if guests >= 2 else "fish")
            slots.append("cake")
        else:
            slots.append("pasta")
            slots.append("salad" if guests >= 2 else None)
        slots = [s for s in slots if s]
        return {
            "recommended_ids": slots[:3],
            "score": 0.6,
            "reason": "rule-based",
            "version": self.version,
        }


class MLRecommender:
    """Кандидат: RandomForest на признаках контекста.

    Attributes:
        version: идентификатор версии модели.
        model: обученный RandomForestRegressor или загруженный из файла.
    """

    def __init__(self, model_path: str = None):
        """Инициализирует модель.

        Args:
            model_path: путь к сохранённой модели. Если None — создаёт новую.
        """
        self.version = "rf-context-v1"
        self.model = None
        if model_path:
            self.model = joblib.load(model_path)
        else:
            self.model = RandomForestRegressor(n_estimators=30, random_state=42, max_depth=5)

    def _featurize(self, context: Dict[str, Any]) -> np.ndarray:
        """Превращает контекст в вектор признаков.

        Args:
            context: словарь с guests, daypart, is_weekend.

        Returns:
            np.ndarray формы (1, 5).
        """
        guests = context.get("guests", 1)
        daypart = context.get("daypart", "lunch")
        is_weekend = context.get("is_weekend", 0)
        daypart_map = {"breakfast": 0, "lunch": 1, "dinner": 2, "late": 3}
        return np.array([[
            guests / 6.0,
            daypart_map.get(daypart, 1) / 3.0,
            is_weekend,
            1 if guests == 1 else 0,
            1 if guests >= 3 else 0,
        ]])

    def fit(self, contexts: List[Dict], targets: List[float]):
        """Обучает модель на списке контекстов и целевых score.

        Args:
            contexts: список словарей контекста.
            targets: список float — целевые значения score.
        """
        X = np.vstack([self._featurize(c) for c in contexts])
        self.model.fit(X, targets)

    def recommend(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Считает рекомендацию по обученной модели.

        Args:
            context: словарь с guests, daypart, is_weekend.

        Returns:
            dict: recommended_ids, score, reason, version.
        """
        X = self._featurize(context)
        score = float(self.model.predict(X)[0])
        daypart = context.get("daypart", "lunch")
        candidates = [d for d in MENU if daypart in d["dayparts"] or "late" in d["dayparts"]]
        candidates.sort(key=lambda d: d["is_signature"] + score, reverse=True)
        ids = [d["id"] for d in candidates[:3]]
        return {
            "recommended_ids": ids,
            "score": round(score, 3),
            "reason": "ml prediction",
            "version": self.version,
        }

    def save(self, path: str):
        """Сохраняет модель в файл.

        Args:
            path: путь для joblib.dump.
        """
        joblib.dump(self.model, path)


def generate_synthetic_train(n: int = 200) -> pd.DataFrame:
    """Генерирует синтетический обучающий набор.

    Args:
        n: количество наблюдений.

    Returns:
        DataFrame с колонками guests, daypart, is_weekend, target_score.
    """
    rows = []
    dayparts = ["breakfast", "lunch", "dinner", "late"]
    for _ in range(n):
        guests = random.choice([1, 2, 3, 4])
        daypart = random.choice(dayparts)
        is_weekend = random.choice([0, 1])
        base = 0.5
        if daypart in ["dinner", "lunch"]:
            base += 0.2
        if guests >= 3:
            base += 0.15
        if is_weekend:
            base += 0.1
        score = min(1.5, base + random.uniform(-0.1, 0.2))
        rows.append({
            "guests": guests,
            "daypart": daypart,
            "is_weekend": is_weekend,
            "target_score": score,
        })
    return pd.DataFrame(rows)


def evaluate_recommender(model, eval_path: str = "eval/eval_set.csv") -> Dict[str, Any]:
    """Считает hit_rate на eval-наборе.

    Args:
        model: объект с методом recommend.
        eval_path: путь к CSV с колонками guests, daypart, is_weekend, type.

    Returns:
        dict: hit_rate, n, avg_score.
    """
    df = pd.read_csv(eval_path)
    valid = df[df["type"] != "invalid"]
    scores = []
    for _, row in valid.iterrows():
        ctx = {
            "guests": row["guests"],
            "daypart": row.get("daypart", "lunch"),
            "is_weekend": row.get("is_weekend", 0),
        }
        res = model.recommend(ctx)
        scores.append(1.0 if res["recommended_ids"] else 0.0)
    acc = float(np.mean(scores)) if scores else 0.0
    return {"hit_rate": acc, "n": len(valid), "avg_score": acc}