"""Тесты quality gate для pipeline рекомендаций."""

import pytest

from pipeline.steps import prepare, evaluate, validate


def test_quality_gate_passes():
    """Проверяет, что validate проходит при пороге 0.4.

    Returns:
        None. Падает, если passed != True.
    """
    prepare()
    evaluate("candidate")
    result = validate(threshold=0.4)
    assert result["passed"] is True


def test_quality_gate_fails():
    """Проверяет, что validate поднимает RuntimeError при пороге выше 1.0.

    Returns:
        None. Падает, если исключение не выброшено.
    """
    prepare()
    evaluate("candidate")
    with pytest.raises(RuntimeError):
        validate(threshold=1.1)