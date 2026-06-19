"""
Unit-тесты для run_sender_worker.

Что тестируем:
- нет pending записей → send_to_advantage не вызывается
- успешная отправка → sent_status становится True, сессия коммитится
- неуспешная отправка → sent_status остаётся False, логируется
- несколько записей, часть успешна → только успешные помечаются
- payload формируется с правильными полями и фиксированными валютами
- коммит вызывается один раз в конце, а не после каждой записи
"""

import uuid
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def make_queue_row(
    clid: str = "clid-001",
    payout: float = 10.0,
    click_spend: float = 1.5,
    sent_status: bool = False,
) -> SimpleNamespace:
    row = SimpleNamespace(
        id=uuid.uuid4(),
        clid=clid,
        payout=payout,
        click_spend=click_spend,
        click_ts=datetime(2024, 1, 1, 9, 0, 0),
        payment_ts=datetime(2024, 1, 1, 10, 0, 0),
        sent_status=sent_status,
    )
    return row


@pytest.fixture
def mock_session():
    session = AsyncMock()
    return session


@pytest.fixture
def mock_session_maker(mock_session):
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=mock_session)
    cm.__aexit__ = AsyncMock(return_value=False)
    return MagicMock(return_value=cm)


@pytest.mark.asyncio
async def test_no_pending_rows_does_nothing(mock_session_maker, mock_session):
    """Нет pending записей → send_to_advantage не вызывается, коммит всё равно происходит."""
    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=[])),
        patch("app.workers.sender.QueueService.send_to_advantage", AsyncMock()) as mock_send,
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    mock_send.assert_not_called()
    mock_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_successful_send_sets_sent_status_true(mock_session_maker):
    """Успешная отправка (200) → sent_status становится True."""
    row = make_queue_row("clid-001")

    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=[row])),
        patch("app.workers.sender.QueueService.send_to_advantage", AsyncMock(return_value=True)),
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    assert row.sent_status is True


@pytest.mark.asyncio
async def test_failed_send_leaves_sent_status_false(mock_session_maker):
    """Неуспешная отправка (non-200) → sent_status остаётся False, логируется."""
    row = make_queue_row("clid-001")

    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=[row])),
        patch("app.workers.sender.QueueService.send_to_advantage", AsyncMock(return_value=False)),
        patch("app.workers.sender.logger") as mock_logger,
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    assert row.sent_status is False
    mock_logger.info.assert_called_once()


@pytest.mark.asyncio
async def test_partial_success_only_marks_successful_rows(mock_session_maker):
    """
    Три записи: первая и третья успешны, вторая нет →
    только у первой и третьей sent_status=True.
    """
    r1 = make_queue_row("clid-001")
    r2 = make_queue_row("clid-002")
    r3 = make_queue_row("clid-003")

    results = [True, False, True]

    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=[r1, r2, r3])),
        patch("app.workers.sender.QueueService.send_to_advantage", AsyncMock(side_effect=results)),
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    assert r1.sent_status is True
    assert r2.sent_status is False
    assert r3.sent_status is True


@pytest.mark.asyncio
async def test_payload_fields_are_correct(mock_session_maker):
    """Payload передаётся в send_to_advantage с правильными полями."""
    click_ts = datetime(2024, 1, 1, 9, 0, 0)
    payment_ts = datetime(2024, 1, 1, 10, 0, 0)

    row = SimpleNamespace(
        id=uuid.uuid4(),
        clid="clid-xyz",
        payout=99.5,
        click_spend=3.75,
        click_ts=click_ts,
        payment_ts=payment_ts,
        sent_status=False,
    )

    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=[row])),
        patch(
            "app.workers.sender.QueueService.send_to_advantage", AsyncMock(return_value=True)
        ) as mock_send,
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    payload = mock_send.call_args[0][0]
    assert payload["clid"] == "clid-xyz"
    assert payload["payout"] == 99.5
    assert payload["click_spend"] == 3.75
    assert payload["click_ts"] == click_ts
    assert payload["payment_ts"] == payment_ts
    assert payload["payout_currency"] == "USD"
    assert payload["click_spend_currency"] == "USD"


@pytest.mark.asyncio
async def test_commit_called_once_not_per_row(mock_session_maker, mock_session):
    """
    Коммит вызывается один раз в конце батча,
    а не после каждой отправленной записи.
    """
    rows = [make_queue_row(f"clid-{i:03d}") for i in range(5)]

    with (
        patch("app.workers.sender.async_session_maker", mock_session_maker),
        patch("app.workers.sender.QueueService.get_pending", AsyncMock(return_value=rows)),
        patch("app.workers.sender.QueueService.send_to_advantage", AsyncMock(return_value=True)),
    ):
        from app.workers.sender import run_sender_worker

        await run_sender_worker()

    mock_session.commit.assert_called_once()
