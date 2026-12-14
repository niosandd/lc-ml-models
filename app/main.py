"""Сервис рекомендаций блюд по контексту гостя."""

import os
import uuid
import time
import logging
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, validator

from app.model import BaselineRecommender, MLRecommender

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Dish Recommendation MVP", version="1.0.0")

MODEL_TYPE = os.getenv("MODEL_TYPE", "candidate")
MODEL_PATH = os.getenv("MODEL_PATH", "artifacts/model.joblib")

if MODEL_TYPE == "baseline":
    model = BaselineRecommender()
else:
    try:
        model = MLRecommender(MODEL_PATH)
    except Exception as e:
        logger.warning(f"Не загрузилась модель, беру baseline: {e}")
        model = BaselineRecommender()


class RecRequest(BaseModel):
    """Входной запрос на рекомендацию.

    Attributes:
        guests: количество гостей, от 1 до 12.
        daypart: время суток — breakfast, lunch, dinner или late.
        is_weekend: 1 если выходной, иначе 0.
        text: необязательный свободный текст запроса (пока не используется).
    """

    guests: int = 1
    daypart: str = "lunch"
    is_weekend: int = 0
    text: Optional[str] = None

    @validator("guests")
    def guests_ok(cls, v):
        """Проверяет, что гостей от 1 до 12.

        Args:
            v: значение guests.

        Returns:
            v, если проходит проверку.

        Raises:
            ValueError: если значение вне диапазона.
        """
        if v < 1 or v > 12:
            raise ValueError("guests must be 1-12")
        return v

    @validator("daypart")
    def daypart_ok(cls, v):
        """Проверяет допустимое значение daypart.

        Args:
            v: строка daypart.

        Returns:
            v, если значение из списка.

        Raises:
            ValueError: если daypart неизвестен.
        """
        if v not in ["breakfast", "lunch", "dinner", "late"]:
            raise ValueError("invalid daypart")
        return v


class RecResponse(BaseModel):
    """Ответ с рекомендациями.

    Attributes:
        recommended_ids: список id блюд.
        score: оценка релевантности (float).
        reason: краткое пояснение, откуда взялась рекомендация.
        version: версия модели, которая посчитала ответ.
        request_id: короткий идентификатор запроса.
        processing_ms: время обработки в миллисекундах.
    """

    recommended_ids: list
    score: float
    reason: str
    version: str
    request_id: str
    processing_ms: int


@app.get("/health")
def health():
    """Проверка живости сервиса.

    Returns:
        dict: status и текущая версия модели.
    """
    return {"status": "ok", "version": model.version}


@app.get("/version")
def version():
    """Версии сервиса и загруженной модели.

    Returns:
        dict: service, model_version и model_type.
    """
    return {
        "service": "1.0.0",
        "model_version": model.version,
        "model_type": MODEL_TYPE,
    }


@app.post("/recommend", response_model=RecResponse)
def recommend(req: RecRequest):
    """Считает рекомендацию по контексту.

    Args:
        req: объект RecRequest с guests, daypart и is_weekend.

    Returns:
        RecResponse: recommended_ids, score, reason, version, request_id, processing_ms.

    Raises:
        HTTPException: 500 при внутренней ошибке модели.
    """
    start = time.time()
    request_id = str(uuid.uuid4())[:8]
    try:
        ctx = {
            "guests": req.guests,
            "daypart": req.daypart,
            "is_weekend": req.is_weekend,
        }
        result = model.recommend(ctx)
        ms = int((time.time() - start) * 1000)
        logger.info(
            f"id={request_id} daypart={req.daypart} guests={req.guests} ms={ms}"
        )
        return RecResponse(
            recommended_ids=result["recommended_ids"],
            score=result["score"],
            reason=result["reason"],
            version=result["version"],
            request_id=request_id,
            processing_ms=ms,
        )
    except Exception as e:
        logger.error(f"id={request_id} error={e}")
        raise HTTPException(status_code=500, detail="internal error")