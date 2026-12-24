"""
@Author  :86729
@Time    :2026/12/25
@Desc    :
"""
import uvicorn

from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings


async def start_async_uvicorn():
    """
    用异步方式启动uvicorn即可
    :return:
    """
    # 1. 从uvicorn获取Server对象
    server = uvicorn.Server(config=uvicorn.Config(
        app="atguigu.app.app:app",
        host=get_settings().api_host,
        port=get_settings().api_port,
        loop="none"  # 一定不会用默认的事件循环对象，用外部自定义的
    ))

    # 2. 异步方式启动 uvicorn
    await server.serve()


if __name__ == '__main__':
    import warnings

    # warnings.filterwarnings("ignore", message="Pydantic serializer warnings", category=UserWarning)
    run_async(start_async_uvicorn())
