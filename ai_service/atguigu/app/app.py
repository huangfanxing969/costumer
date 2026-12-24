"""
@Author  :86729
@Time    :2026/12/19
@Desc    :
"""

import logging

from atguigu.agent.agent import create_ai_agent

logging.basicConfig(level=logging.INFO)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atguigu.app.routers import run, admin

logger = logging.getLogger(__name__)


async def lifespan(app: FastAPI):
    logger.info("开始准备初始化Agent")
    app.state.agent = create_ai_agent()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(run.router)
app.include_router(admin.router)
