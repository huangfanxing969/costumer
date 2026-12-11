"""
@Author  :86729
@Time    :2026/12/9
@Desc    :
"""
from fastapi import APIRouter
from sqlalchemy import text

from atguigu.infrastructure.db import session_factory

router = APIRouter(tags=["测试hello"])

@router.get("/hello")
async def hello_test():
    return "hello world"


@router.get("/get_db")
async def get_db():
    # 查询数据库
    async with session_factory() as session:
        result = await session.execute(text("select 1"))
        print(result.scalar())

    return {"message": "数据库连接成功"}