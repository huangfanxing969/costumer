"""
@Author  :86729
@Time    :2026/12/10
@Desc    :
"""
from typing import Any

from fastapi import APIRouter
from starlette import status

from atguigu.app.depencies import get_chat_service, ChatServiceDep, AsyncSessionDep, UserRoleDep
from atguigu.app.schemas import ChatMessageRequest

router = APIRouter(prefix="/api/v1",tags=['对话聊天路由，加载历史对话'])
"""
机制，依赖注入 Depends ，位置在路由层的参数里面
Annotated[类型，元数据[值]]
路由层，接客户端发送的数据，调用逻辑处理，将处理结果返回客户端
"""

@router.post("/chat/messages",status_code=status.HTTP_204_NO_CONTENT)
async def chat_endpoint(
        # chat_service:ChatService = Depends(get_chat_service),
        # chat_service:Annotated[ChatService,Depends(get_chat_service)],
        chat_service:ChatServiceDep,
        user_role_info:UserRoleDep,
        payload:ChatMessageRequest

):
    #1 ，接受客户端数据

    #2调用service的组件进行逻辑处理
    processed_result = await chat_service.process_chat(user_role_info.user_id,payload)
    #3，返回给客户端需要的数据

@router.get("/chat/history")
async def get_chat_history_endpoint(chat_service:ChatServiceDep,
                               user_role_info:UserRoleDep)->dict[str,Any]:

    return await chat_service.get_chat_history(user_role_info.user_id)


