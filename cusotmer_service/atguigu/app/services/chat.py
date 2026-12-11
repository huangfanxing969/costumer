"""
@Author  :86729
@Time    :2026/12/10
@Desc    :有状态的组件 用类，
            无状态的，用方法
"""
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.models.enums import ConversationMode, TurnStatus
from atguigu.app.models.models import Message, Conversation, ConversationTurn, RealtimeEvent
from atguigu.app.schemas import ChatMessageRequest
from atguigu.app.services.realtime import RealtimeService
from atguigu.common.settings import  get_settings
from atguigu.common.utils import get_utcnow, get_uid


class ChatService:

    def __init__(self, session: AsyncSession):
        self._session = session
        self._settings = get_settings()
        self.realtime_service = RealtimeService(session)
    async def process_chat(self,
                     user_id:str,
                     payload:ChatMessageRequest
                     ) -> dict[str,Any]:
        """
        处理对话聊天 逻辑（写入数据到对应的表中，无需返回值）
        查库（session）
        :return:
        """
        #1，消息去重
        #a）定义sql语句
        stmt = select(Message).where(Message.message_id == payload.message_id)
        #b) 执行sql语句
        message = await self._session.scalar(stmt)

        #c)判断数据库message是否存在该条消息

        if message:
            return

        #2 获取有效会话

        conversation = await self._get_create_conversation(user_id)

        #3，存储用户角色的消息，
        #a）构建Message数据模型对象
        message = Message(message_id=payload.message_id,
                          conversation_id=conversation.id,
                          role="USER",
                          message_type=payload.type,
                          content=payload.content,)

        #b)添加
        self._session.add(message)

        #c)当前会话有效时间更新
        conversation.last_active_at = get_utcnow()

        #4 ，根据会话模式分流，
        if conversation.mode == ConversationMode.AI:
            # a) 像轮次表中插入轮次状态是初始COLLECTING轮次的记录
            await self._create_turn()
        else:
            # QUEUED/HUMAN
            # b) 交给人工客服 （像realtime_events插入一条事件）
            self.realtime_service.add_event(conversation, message,notify_staff=True)
        #5 统一提交
        await self._session.commit()



    async def _get_create_conversation(self,user_id: str) ->Conversation:

        #职责：返回当前用户有效的会话（校验会话是否有效，如果有效可以直接返回，
        # 如果无效，关闭然后再创建有效会话，最后返回）
        #1 查询当前用户有效会话 ，定义sql语句.
        stmt = select(Conversation).where(Conversation.user_id == user_id,
                                             Conversation.mode != ConversationMode.CLOSED)

        #,执行
        conversation = await self._session.scalar(stmt)

        #2 判断是否查询到了
        if conversation:
            time_out =timedelta(self._settings.conversation_idle_timeout_minutes)
            # 2.1) 会话模式AI 且当前会话已经过期了
            if conversation.mode == ConversationMode.AI and get_utcnow() - conversation.last_active_at >= time_out:
                # a) 将该会话修改为关闭模式
                conversation.mode = ConversationMode.CLOSED


            else:
                return conversation
        # 2.2) 会话模式不是AI （而是QUEUED或者HUMAN）或者是AI 模式但是当前仍然没有过期，有效

        conversation = Conversation(id=get_uid("conv"), user_id=user_id, mode=ConversationMode.AI)

        return conversation


    async def _create_turn(self,conversation: Conversation) -> ConversationTurn:
        #创建会话轮次（复用或者创建）
        #1查询初始状态的轮次
        stmt = select(ConversationTurn).where(ConversationTurn.conversation_id == conversation.id,
                                              ConversationTurn.status == TurnStatus.COLLECTING)
        #执行
        turn = await self._session.scalar(stmt)

        #2
        if turn is None:
            turn = ConversationTurn(conversation_id=conversation.id,
                                    status=TurnStatus.COLLECTING,
                                    collect_until=get_utcnow()+timedelta(milliseconds=self._settings.message_merge_delay_ms))

        return turn