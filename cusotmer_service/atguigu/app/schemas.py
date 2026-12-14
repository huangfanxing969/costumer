"""
@Author  :86729
@Time    :2026/12/10
@Desc    :  契约的数据模型
客户端 与 服务端 双方都遵循的数据模型 对外
BaseModel:
1,提供很多序列化和反序列化的方法
2，程序运行期间做校验，（类型转换，如果通过直接使用，不通过抛异常）
"""

from typing import Literal, Any
from pydantic import BaseModel


class CurrentUser(BaseModel):
    user_id:str
    role:Literal["user","staff","admin"]="user"

class ChatMessageRequest(BaseModel):

    message_id:str #业务去重要用的消息id，前端携带的，
    type:str       #消息类型， text or object
    content:dict[str,Any]    #消息内容，字典

class ReplyMessageRequest(BaseModel):
    text:str
