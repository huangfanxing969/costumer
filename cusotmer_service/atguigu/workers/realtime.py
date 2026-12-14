"""
@Author  :86729
@Time    :2026/12/14
@Desc    :
"""
import asyncio
import json
import logging

from redis import RedisError

from atguigu.app.services.realtime import RealtimeService
from atguigu.infrastructure.db import session_factory
from atguigu.infrastructure.redis_client import redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealtimeWorker:
    def __init__(self):
        self._session_factory =session_factory
        self._redis_client =redis_client

    async def start(self):
        logger.info("RealtimeWorker started")
        while True:
            claimed_event = await self._claimed_process_event()

            if not claimed_event:
                await asyncio.sleep(1)

    async def _claimed_process_event(self)->bool:
        async with self._session_factory() as session:
            #实例化实时事件服务
            realtime_service = RealtimeService(session)
            #获取实时事件
            event = await realtime_service.claim_event()

            if event is None:
                return  False
            # 3. 发布(发布通道以及发布的事件数据)
            target_channel =event.target
            target_channel_data =event.data
            try:
                await self._redis_client.publish(target_channel,json.dumps( target_channel_data,ensure_ascii=False))
            except RedisError as e:
                logger.error(f"发布者发布事件到redis通道失败: {e}")
                return False
            #4标记事件已发布
            await realtime_service.mark_event(event)
            #5返回true
            return True

async def main():
    worker = RealtimeWorker()
    await worker.start()

if __name__ == '__main__':
    asyncio.run(main())
