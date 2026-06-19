"""
Unit-тесты для run_matcher_worker.

Что тестируем:
- payment без click → в queue не попадает
- payment + click → запись в queue создаётся с правильными полями
- несколько payments, часть без кликов → создаются только смэтченные
- ошибка при create_object → логируется, остальные payments обрабатываются

БД не поднимаем — мокаем сервисный слой.
"""

import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def make_payment(clid: str, payout: float = 10.0) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        clid=clid,
        payout=payout,
        ts=datetime(2024, 1, 1, 10, 0, 0),
    )


def make_click(clid: str, click_spend: float = 1.5) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        clid=clid,
        click_spend=click_spend,
        ts=datetime(2024, 1, 1, 9, 0, 0),
    )


@pytest.fixture
def mock_session():
    """Мок сессии БД — воркер открывает его через async_session_maker."""
    session = AsyncMock()
    return session


@pytest.fixture
def mock_session_maker(mock_session):
    """Мок async_session_maker как async context manager."""
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)
    maker = MagicMock(return_value=cm)
    return maker


@pytest.mark.asyncio
async def test_payment_without_click_skipped(mock_session_maker):
    """Payment есть, click не найден → в queue ничего не создаётся."""
    payment = make_payment("clid-001")

    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=[payment]),
        ),
        patch("app.workers.matcher.ClicksService.get_by_clids", AsyncMock(return_value=[])),
        patch("app.workers.matcher.QueueService.create_object", AsyncMock()) as mock_create,
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    mock_create.assert_not_called()


@pytest.mark.asyncio
async def test_matched_pair_creates_queue_entry(mock_session_maker):
    """Payment + click с одним clid → запись в queue с правильными полями."""
    payment = make_payment("clid-001", payout=20.0)
    click = make_click("clid-001", click_spend=2.5)

    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=[payment]),
        ),
        patch("app.workers.matcher.ClicksService.get_by_clids", AsyncMock(return_value=[click])),
        patch("app.workers.matcher.QueueService.create_object", AsyncMock()) as mock_create,
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    mock_create.assert_called_once()

    created_data = mock_create.call_args[0][0]  
    assert created_data["clid"] == "clid-001"
    assert created_data["payout"] == 20.0
    assert created_data["click_spend"] == 2.5
    assert created_data["click_ts"] == click.ts
    assert created_data["payment_ts"] == payment.ts
    assert created_data["click_id"] == click.id
    assert created_data["payment_id"] == payment.id


@pytest.mark.asyncio
async def test_partial_match_creates_only_matched(mock_session_maker):
    """
    Три payments, click есть только для двух →
    create_object вызывается ровно дважды.
    """
    p1 = make_payment("clid-001")
    p2 = make_payment("clid-002")
    p3 = make_payment("clid-003")

    c1 = make_click("clid-001")
    c3 = make_click("clid-003")

    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=[p1, p2, p3]),
        ),
        patch("app.workers.matcher.ClicksService.get_by_clids", AsyncMock(return_value=[c1, c3])),
        patch("app.workers.matcher.QueueService.create_object", AsyncMock()) as mock_create,
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    assert mock_create.call_count == 2

    created_clids = [call[0][0]["clid"] for call in mock_create.call_args_list]
    assert "clid-001" in created_clids
    assert "clid-003" in created_clids
    assert "clid-002" not in created_clids


@pytest.mark.asyncio
async def test_create_object_error_is_logged_and_continues(mock_session_maker):
    """
    Ошибка при create_object для одного payment →
    логируется, остальные payments продолжают обрабатываться.
    """
    p1 = make_payment("clid-fail")
    p2 = make_payment("clid-ok")

    c1 = make_click("clid-fail")
    c2 = make_click("clid-ok")

    create_calls = []

    async def create_side_effect(data, session):
        create_calls.append(data["clid"])
        if data["clid"] == "clid-fail":
            raise Exception("DB error")

    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=[p1, p2]),
        ),
        patch("app.workers.matcher.ClicksService.get_by_clids", AsyncMock(return_value=[c1, c2])),
        patch("app.workers.matcher.QueueService.create_object", side_effect=create_side_effect),
        patch("app.workers.matcher.logger") as mock_logger,
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    # Оба payments были обработаны
    assert "clid-fail" in create_calls
    assert "clid-ok" in create_calls

    # Ошибка залогирована
    mock_logger.exception.assert_called_once()


@pytest.mark.asyncio
async def test_empty_payments_does_nothing(mock_session_maker):
    """Нет payments без очереди → сервисы не вызываются лишний раз."""
    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=[]),
        ),
        patch("app.workers.matcher.ClicksService.get_by_clids", AsyncMock()) as mock_get_clicks,
        patch("app.workers.matcher.QueueService.create_object", AsyncMock()) as mock_create,
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    mock_get_clicks.assert_called_once()  # вызвался с пустым списком clids
    mock_create.assert_not_called()


@pytest.mark.asyncio
async def test_get_by_clids_called_with_correct_clids(mock_session_maker):
    """Воркер передаёт в get_by_clids именно clid'ы из payments."""
    payments = [make_payment("aaa"), make_payment("bbb"), make_payment("ccc")]

    with (
        patch("app.workers.matcher.async_session_maker", mock_session_maker),
        patch(
            "app.workers.matcher.PaymentsService.get_payments_without_queue",
            AsyncMock(return_value=payments),
        ),
        patch(
            "app.workers.matcher.ClicksService.get_by_clids", AsyncMock(return_value=[])
        ) as mock_get_clicks,
        patch("app.workers.matcher.QueueService.create_object", AsyncMock()),
    ):
        from app.workers.matcher import run_matcher_worker

        await run_matcher_worker()

    called_clids = mock_get_clicks.call_args[1]["clids"]
    assert set(called_clids) == {"aaa", "bbb", "ccc"}
