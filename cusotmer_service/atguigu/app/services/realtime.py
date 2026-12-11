"""
@Author  :86729
@Time    :2026/12/11
@Desc    :
"""
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.models.models import RealtimeEvent, Message, Conversation


class RealtimeService:

    def __init__(self,session:AsyncSession):
        self._session = session
    def add_event(self,
                  conversation:Conversation,
                  message:Message,
                  *,
                  notify_user:bool = False,
                  notify_staff:bool = False,
                  ):

        # 职责： 通用实时事件通知方法，调用方可以在任何需要给两个端展示数据的时候调用

        #1确定目标通道
        target_channel = []
        if notify_user:
            target_channel.append(conversation.user_id)
        if notify_staff:
            target_channel.append("staff")

        #2通道数据
        channel_data = {
            "conversation_mode":conversation.mode,
            "role":message.role,
            "content":message.content,
        }

        #3，插入
        for channel in target_channel:
            self._session.add(RealtimeEvent(
                target=channel,
                data=channel_data,
            ))


