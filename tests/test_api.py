"""Тесты API сервиса рекомендаций блюд."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    """Проверяет, что /health отвечает 200 и содержит status=ok.

    Returns:
        None. Падает, если статус не 200 или status != "ok".
    """
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_version():
    """Проверяет, что /version возвращает model_version.

    Returns:
        None. Падает, если статус не 200 или нет ключа model_version.
    """
    r = client.get("/version")
    assert r.status_code == 200
    assert "model_version" in r.json()


def test_recommend_success():
    """Проверяет успешный запрос /recommend с валидным контекстом.

    Returns:
        None. Падает, если статус не 200 или нет recommended_ids / request_id / version.
    """
    r = client.post(
        "/recommend",
        json={"guests": 2, "daypart": "lunch", "is_weekend": 0},
    )
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data["recommended_ids"], list)
    assert "request_id" in data
    assert "version" in data


def test_recommend_invalid_guests():
    """Проверяет отказ на guests=0 (вне диапазона 1–12).

    Returns:
        None. Ожидает 422.
    """
    r = client.post("/recommend", json={"guests": 0, "daypart": "lunch"})
    assert r.status_code == 422


def test_recommend_invalid_daypart():
    """Проверяет отказ на неизвестный daypart.

    Returns:
        None. Ожидает 422.
    """
    r = client.post("/recommend", json={"guests": 1, "daypart": "midnight"})
    assert r.status_code == 422