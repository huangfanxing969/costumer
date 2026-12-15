"""
@Author  :86729
@Time    :2026/12/10
@Desc    :
"""
import logging


import sys
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from atguigu.app.models.models import Base
from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

#1 创建引擎
engine =create_async_engine(url=get_settings().database_url, echo=False)

#2,创建session_factory
session_factory = async_sessionmaker(engine, expire_on_commit=False)

#3 获取session
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as session:
        try:
            yield session
        except Exception as exc:
            await session.rollback()
            logger.error(f"业务放出现了异常原因:{exc}")
            raise


#  4. 初始化表创建
async def init_db():
    async with engine.begin() as con: #连接对象
        await con.run_sync(Base.metadata.drop_all)
        await con.run_sync(Base.metadata.create_all)
        logger.info("customer-service服务表结构初始化")

if __name__ == '__main__':
    run_async(init_db())