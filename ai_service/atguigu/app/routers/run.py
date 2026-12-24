"""
@Author  :86729
@Time    :2026/12/18
@Desc    :接入agent运行推理
"""
from typing import Annotated, Any

from fastapi import APIRouter, Depends


from atguigu.app.dependencies import UserInfoRoleDep, required_internal_service, AgentExecutorDep
from atguigu.app.schemas import AgentRunPayload

router = APIRouter(prefix="/internal/v1",tags=["ai service 运行 路由"])


@router.post("/agent/runs")
async def start_run_endpoint(
        payload:AgentRunPayload,
        _:Annotated[None,Depends(required_internal_service)],
        user_info_role:UserInfoRoleDep,
        agent_executor:AgentExecutorDep
     )->dict[str,Any]:

    """
    FastAPI 自动完成反序列
    1. 从请求体中获取json格式字符串
    2. 将json格式字符串转换成指定的数据模型对象
    2.1 字段缺失、字段类型的校验（还可以给我们自动转换）
    :param payload:
    :return:
    """
    return await agent_executor.run_execute(payload,user_info_role.access_token)