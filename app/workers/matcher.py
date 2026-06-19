import logging

from app.api.clicks.service import ClicksService
from app.api.payments.service import PaymentsService
from app.api.send_queue.service import QueueService
from app.database import async_session_maker

logger = logging.getLogger(__name__)

MATCHER_BATCH_SIZE = 100


async def run_matcher_worker() -> None:
    """
    Запись сохраняется в очередь только при наличии обоих событий для одного clid'а:
    клик (ADs Service) и покупка (Payment Service).
    За один раз проверяется 100 платежей.
    """

    async with async_session_maker() as session:
        payments = await PaymentsService.get_payments_without_queue(
            batch_size=MATCHER_BATCH_SIZE, 
            session=session
        )

        clids = [p.clid for p in payments]
        clicks = await ClicksService.get_by_clids(
            clids=clids,
            session=session,
        )
        clicks_by_clid = {c.clid: c for c in clicks}

        for payment in payments:
            click = clicks_by_clid.get(payment.clid)

            if not click:
                continue

            queue_data = {
                "clid": payment.clid,
                "payout": payment.payout,
                "click_spend": click.click_spend,
                "click_ts": click.ts,
                "payment_ts": payment.ts,
                "click_id": click.id,
                "payment_id": payment.id,
            }

            try:
                await QueueService.create_object(
                    queue_data,
                    session,
                )
            except Exception:
                logger.exception(f"Ошибка при добавлении в очередь платежа payment_id={payment.id}")
