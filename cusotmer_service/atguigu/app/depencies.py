"""
@Author  :86729
@Time    :2026/12/10
@Desc    :
"""
from typing import Annotated
from fastapi import Depends,Header

from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.schemas import CurrentUser
from atguigu.app.services.admin import AdminService
from atguigu.app.services.auth import authorized_user
from atguigu.app.services.chat import ChatService
from atguigu.infrastructure.db import get_async_session

AsyncSessionDep = Annotated[AsyncSession,Depends(get_async_session)]

def get_chat_service(
        session:AsyncSessionDep
):
    return ChatService(session)

ChatServiceDep=Annotated[ChatService,Depends(get_chat_service)]

def get_admin_service(
        session:AsyncSessionDep
):
    return AdminService(session)

AdminServiceDep=Annotated[AdminService,Depends(get_admin_service)]

def required_user_role(
        authorization:Annotated[str | None,Header()] =None
)->CurrentUser:

    return authorized_user(authorization,"user")

UserRoleDep = Annotated[CurrentUser, Depends(required_user_role)]


def required_staff_role(
        authorization:Annotated[str | None,Header()] =None
)->CurrentUser:

    return authorized_user(authorization,"staff")

StaffRoleDep = Annotated[CurrentUser, Depends(required_staff_role)]


def required_admin_role(
        authorization:Annotated[str | None,Header()] =None
)->CurrentUser:

    return authorized_user(authorization,"admin")

AdminRoleDep = Annotated[CurrentUser, Depends(required_admin_role)]