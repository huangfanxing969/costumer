"""
@Author  :86729
@Time    :2026/12/9
@Desc    :创建和管理FastApi实例对象
"""
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from atguigu.app.routers import hello, chat, admin, realtime
from atguigu.common.settings import get_settings

app = FastAPI()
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