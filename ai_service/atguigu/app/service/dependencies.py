"""
@Author  :86729
@Time    :2026/12/18
@Desc    :
"""
from typing import Annotated

from fastapi import Header, Depends, HTTPException,status

from atguigu.app.schemas import CurrentUser
from atguigu.app.service.auth import get_authorized_user
from atguigu.common.settings import get_settings


def required_user_role(
        authorization:Annotated[str | None,Header()] =None)->CurrentUser:
    return get_authorized_user(authorization,"user")


UserInfoRoleDep =Annotated[CurrentUser,Depends(required_user_role)]


def required_internal_service(token:Annotated[str | None,
    Header(alias="X-Internal-Service-Token")] =None):
    """只允许 Customer Service 调用内部接口"""
    if token != get_settings().internal_service_token:
        raise   HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无效的内部访问令牌")

