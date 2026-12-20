"""
@Author  :86729
@Time    :2026/12/19
@Desc    :
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from atguigu.agent.agent import create_ai_agent

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.agent =create_ai_agent()
    yield

    app  = FastAPI(lifespan=lifespan)