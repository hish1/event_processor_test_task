import logging

from app.api.send_queue.service import QueueService
from app.database import async_session_maker

logger = logging.getLogger(__name__)

SENDER_BATCH_SIZE = 50


async def run_sender_worker() -> None:
    """
    Воркер запускается каждые 30 сек и переотправляет 50 записей с sent_status=False.
    AdVantage идемпотентен на своей стороне, дедупликацию не делаем.
    Если ответ не 200 = данные не отправленны, попробуем снова.
    Если ответ 200 = данные отправленны, ставим sent_status=True.
    """

    async with async_session_maker() as session:
        pending = await QueueService.get_pending(batch_size=SENDER_BATCH_SIZE, session=session)

        for row in pending:
            payload = {
                "clid": row.clid,
                "payout": row.payout,
                "click_spend": row.click_spend,
                "click_ts": row.click_ts,
                "payment_ts": row.payment_ts,
                "payout_currency": "USD",
                "click_spend_currency": "USD",
            }

            success = await QueueService.send_to_advantage(payload)

            if success:
                row.sent_status = True
            else:
                logger.info(f"Ошибка при отправке очереди {row.id}")

        await session.commit()
