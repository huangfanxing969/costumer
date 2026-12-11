"""
@Author  :86729
@Time    :2026/12/9
@Desc    :uvicorn web服务的启动 人口
"""


import uvicorn

from atguigu.app.app import app
from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings


async def start_async_uvicorn():
    # 异步方式启动uvicorn
    #1，从uvicorn获取service 对象

    service = uvicorn.Server(config = uvicorn.Config(
        app=app,
        host=get_settings().api_host,
        port=get_settings().api_port,
        loop="none"
    ))

    #2，异步方式启动
    await service.serve()

if __name__ == '__main__':

    run_async(start_async_uvicorn())
    # uvicorn.run( app, host=get_settings().api_host, port=get_settings().api_port)
