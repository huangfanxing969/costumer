"""
@Author  :86729
@Time    :2026/12/9
@Desc    :创建和管理FastApi实例对象
"""
import asyncio

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from atguigu.app.routers import hello, chat, admin, realtime
from atguigu.common.settings import get_settings
from atguigu.workers.ai import AIWorker
from atguigu.workers.realtime import RealtimeWorker


async def lifespan(_:FastAPI):
    # print("资源初始化动作")  # web应用启动之后
    # 先启动两个Worker
    asyncio.create_task(AIWorker().start())
    asyncio.create_task(RealtimeWorker().start())

    yield  # 必须要，让fastapi处理路由请求

    # print("资源释放动作")  # web应用关闭之前执行

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hello.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(realtime.router)