"""
@Author  :86729
@Time    :2026/12/18
@Desc    :
"""
from typing import Annotated

from fastapi import Header, Depends, HTTPException,status,Request
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.agent.harness.run.execute import  AgentExecutor
from atguigu.app.schemas import CurrentUser
from atguigu.app.service.admin import AdminService
from atguigu.app.service.auth import get_authorized_user
from atguigu.common.settings import get_settings
from atguigu.infrastructure.db import get_async_session

SessionDep =Annotated[AsyncSession,Depends(get_async_session)]

def required_user_role(
        authorization:Annotated[str | None,Header()] =None)->CurrentUser:
    return get_authorized_user(authorization,"user")

def required_admin_role(
        authorization:Annotated[str | None,Header()] =None)->CurrentUser:
    return get_authorized_user(authorization,"admin")


AdminInfoRoleDep =Annotated[CurrentUser,Depends(required_admin_role)]

UserInfoRoleDep =Annotated[CurrentUser,Depends(required_user_role)]


def required_internal_service(token:Annotated[str | None,
    Header(alias="X-Internal-Service-Token")] =None):
    """只允许 Customer Service 调用内部接口"""
    if token != get_settings().internal_service_token:
        raise   HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无效的内部访问令牌")

def get_executor(session:SessionDep,request:Request)->AgentExecutor:

    return AgentExecutor(session,agent=request.app.state.agent)

AgentExecutorDep = Annotated[AgentExecutor,Depends(get_executor)]

def get_admin_service(session:SessionDep)->AgentExecutor:

    return AdminService(session=session)
AdminServiceDep = Annotated[AdminService,Depends(get_admin_service)]