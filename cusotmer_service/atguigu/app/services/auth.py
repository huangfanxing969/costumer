"""
@Author  :86729
@Time    :2026/12/10
@Desc    : 统一对customer-service所以路由接口都根据三种方式做校验，
技术 jwt ，不会操作数据库

"""
import jwt
from IPython.core import payload
from fastapi import HTTPException,status

from atguigu.app.schemas import CurrentUser
from atguigu.common.settings import  get_settings


def authorized_user(
        authorization:str,
        *inner_role
        )->CurrentUser:
    """
    根据用户携带的认证信息和接口内部要求的角色，做校验
    校验成功，返回认证后的用户信息
    失败，抛异常
    :param authorization:
    :param inner_role:
    :return:
    """
    #1,是否携带认证信息
    #1.1 没有抛401异常 未认证

    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Authorization Failed")
    #1.2携带，继续
    #2，判断认证信息的权限是否是接口要求的
    #2.1 不是 抛403异常 无权限
    access_token = authorization.split(" ",1)[1]
    #2.2 是  构建认证后的用户信息返回

    #解码
    current_user:CurrentUser = decode_access_token(access_token)

    #2.4获取用户的角色
    if current_user.role not in inner_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="无权限")
    return current_user

def decode_access_token(access_token:str)->CurrentUser:
    settings=get_settings()
    #字典格式
    payload = jwt.decode(jwt=access_token,key=settings.jwt_secret,algorithms=[settings.jwt_algorithm])

    return  CurrentUser.model_validate(payload)


def encode_access_token(uert_id:str)->str:
    """
      职责：生成用户的jwt身份信息
      """

    settings=get_settings()

    # 1. 载荷部分
    current_user = CurrentUser(user_id=uert_id)

    access_token = jwt.encode(current_user.model_dump(),key=settings.jwt_secret,algorithm=settings.jwt_algorithm)

    return access_token