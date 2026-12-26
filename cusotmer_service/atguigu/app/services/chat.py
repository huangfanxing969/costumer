"""
@Author  :86729
@Time    :2026/12/10
@Desc    :有状态的组件 用类，
            无状态的，用方法
"""
from datetime import timedelta
from typing import Any


from sqlalchemy import select,func
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.models.enums import ConversationMode, TurnStatus, MessageRole
from atguigu.app.models.models import Message, Conversation, ConversationTurn, RealtimeEvent
from atguigu.app.schemas import ChatMessageRequest
from atguigu.app.services.admin import AdminService
from atguigu.app.services.realtime import RealtimeService
from atguigu.common.settings import  get_settings
from atguigu.common.utils import get_utcnow, get_uid


class ChatService:

    def __init__(self, session: AsyncSession):
        self._session = session
        self._settings = get_settings()
        self.realtime_service = RealtimeService(session)
        self.admin_service =AdminService(session)


    async def get_chat_history(self,user_id:str) -> dict[str,Any]:
        """
                职责：返回全量历史消息以及恢复当前的会话模式
                {
                 "conversation_id":str 当前用户活跃的会话ID
                 "conversation_mode": str 当前用户活跃会话的模式（恢复当前的会话模式）
                 "messages":[] 当前用户所有会话下的消息    (返回全量历史消息)
                }
                :return:
                """
        # 1. 查询当前用户的全量历史消息（有效会话下的消息、关闭会话下的消息）
        stmt = select(Message).join(Conversation,Message.conversation_id == Conversation.id).where(
            Conversation.user_id == user_id).order_by(Message.id)

        #2，执行
        messages = (await self._session.scalars(stmt)).all()

        #3 使用之前获取当前活跃会话的方法
        conversation = await self._get_create_conversation(user_id)

        await self._session.commit()

        return {
            "conversation_id": conversation.id,
            "conversation_mode": conversation.mode,
            "messages": [{
                "conversation_id": message.conversation_id,
                "role":message.role,
                "content":message.content,
            }for message in messages],
        }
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
            await self._create_turn(conversation)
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
                                             Conversation.mode != ConversationMode.CLOSED
                                          ).with_for_update()

        #,执行
        conversation = await self._session.scalar(stmt)

        #2 判断是否查询到了
        if conversation:
            timeout =timedelta(minutes=self._settings.conversation_idle_timeout_minutes)
            # 2.1) 会话模式AI 且当前会话已经过期了
            if conversation.mode == ConversationMode.AI and get_utcnow() - conversation.last_active_at >= timeout:
                # a) 将该会话修改为关闭模式
                conversation.mode = ConversationMode.CLOSED


            else:
                return conversation
        # 2.2) 会话模式不是AI （而是QUEUED或者HUMAN）或者是AI 模式但是当前仍然没有过期，有效

        conversation = Conversation(id=get_uid("conv"), user_id=user_id, mode=ConversationMode.AI)

        self._session.add(conversation)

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

        self._session.add(turn)
        return turn


    async def claim_turn_build_payload(self)->tuple[ConversationTurn,dict[str,Any],str] | None:
        """
                职责：领取轮次,并且构建二阶段的载荷数据
                返回值：1. 领取到的轮次，2.构建二阶段调用ai-service需要的载荷数据 3. 返回user_id
                :return:
                """

        stmt =(
            select(ConversationTurn).where(
                ConversationTurn.status == TurnStatus.COLLECTING,
                ConversationTurn.collect_until <= get_utcnow(),#过期的
            ).order_by(ConversationTurn.created_at)
        )

        claimed_turn = await self._session.scalar(stmt)

        if claimed_turn is None:
            return None



        # 2. 查询会话
        stmt = (select(Conversation).where(claimed_turn.conversation_id == Conversation.id)).with_for_update()

        conversation = await self._session.scalar(stmt)

        # 3. 修改轮次的信息（轮次状态修改为Running
        claimed_turn.status = TurnStatus.RUNNING
        claimed_turn.attempts +=1
        claimed_turn.snapshot_message_id = await self._get_latest_user_message_id(str(conversation.id))
        # 作用1：为当前轮次固定消息充当边界条件 作用2：充当插话校验的条件

        # 3. 固定轮次的消息和历史消息（载荷数据）

        payload = await self._build_request_payload(claimed_turn,str(conversation.id))

        # 4. 提交(刷盘、释放锁)
        await self._session.commit()


        return  claimed_turn,payload,str(conversation.user_id)



    async def _get_latest_user_message_id(self,conversation_id: str) -> int:
        """
              职责：返回当前轮次对应会话下最新用户角色的消息ID
              :param conversation_id:
              :return:
              """
        stmt = select(func.max(Message.id)).where(
            Message.conversation_id == conversation_id,
                        Message.role == MessageRole.USER,)

        return await self._session.scalar(stmt)

    async def _build_request_payload(self,
                                     claimed_turn:ConversationTurn,
                                     conversation_id:str):

        """
                职责： 构建三部分数据
                {
                 "conversation_id": conversation_id,
                 "current_messages":[],
                 "history_messages":[]
                 }
                :return:
                """
        # 1. 构建当前轮次的消息
        # 1.1 定义当前轮消息上限的SQL语句
        stmt = select(func.max(Message.id)).where(
            Message.conversation_id == conversation_id,
            Message.role != MessageRole.USER,
            Message.id < claimed_turn.snapshot_message_id,
        )

        # 1.2 执行当前轮次上限SQL
        no_user_latest_message_id = await self._session.scalar(stmt) or 0

        # 1.3 定义当前轮次消息的SQL语句
        current_turn_message_stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.id > no_user_latest_message_id,
            Message.id <= claimed_turn.snapshot_message_id,
        ).order_by(Message.id)

        # 1.4 执行当前轮次消息的SQL语句
        current_turn_messages = (await self._session.scalars(current_turn_message_stmt)).all()

        # 2. 构建辅助当前任务推理的历史对话消息
        # 2.1 查询历史消息的SQL语句
        history_message_stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.id < current_turn_messages[0].id,

        ).order_by(Message.id.desc()).limit(100)

        if not current_turn_messages:
            return {
                "conversation_id": conversation_id,
                "current_messages": [],
                "history_messages": [],
            }


        history_messages = reversed((await self._session.scalars(history_message_stmt)).all())


        return {
            "conversation_id": conversation_id,
            "current_messages": [{
                "type": current_message.message_type,
                "content": current_message.content,
            } for current_message in current_turn_messages],
            "history_messages":[{
                "type":history_message.message_type,
                "role":history_message.role,
                "content":history_message.content,
            } for history_message in history_messages],

        }

    async def finish_turn(self,claimed_turn:ConversationTurn,
                          ai_result:dict[str,Any],
                          error:Exception |None) :
        """
               职责： 结算轮次
               维度一： 判断用户是否插话（是否有资格）
               维度二： 判断是否要重试、转人工兜底、正常落库
               """

        #查询会话
        conversation = await self._session.scalar(select(Conversation).where(
            Conversation.id ==claimed_turn.conversation_id ).with_for_update())

        if claimed_turn.snapshot_message_id != await self._get_latest_user_message_id(str(conversation.id)):
            claimed_turn.status = TurnStatus.SUPERSEDED

            await self._session.commit()

            return


        if error is not None:
            if claimed_turn.attempts >= get_settings().ai_worker_max_attempts:
                claimed_turn.status = TurnStatus.FAILED
                #转人工兜底
                #初始化工单表记录
                self.admin_service.create_handoff(conversation,summary="AI 服务多次调用异常，系统自动降级转接人工客服")

                # b) 修改会话的模式
                conversation.mode = ConversationMode.QUEUED

                # c) 保存消息&&实时事件
                await self._save_ai_reply(conversation,{"text": "当前智能助手正忙，已自动为您转接人工客服处理，请稍候"})

            else:
                #继续重试
                claimed_turn.status = TurnStatus.COLLECTING

                #顺延轮次重试时间
                claimed_turn.collect_until = get_utcnow()+timedelta(seconds=get_settings().ai_worker_retry_delay_seconds)


            await self._session.commit()

            return

        #正常落库
        #判断回复类型
        reply_type = ai_result["reply_type"]
        claimed_turn.status = TurnStatus.COMPLETED

        #回复类型转人工
        if reply_type == "REQUEST_HANDOFF":
            #初始化工单表记录
            self.admin_service.create_handoff(conversation,summary=ai_result["summary"])
            conversation.mode = ConversationMode.QUEUED
            #保存ai result 到 message表
            #保存事实事件到realtime_event表
        await self._save_ai_reply(conversation,ai_result)

        await self._session.commit()



    async def _save_ai_reply(self,conversation:Conversation,ai_result:dict[str,Any]):
        """
               职责： 分别像消息表以及事实事件表中插入记录
               1. 如果不是转接人工，只需要推送给用户端即可，让用户端可以看到AI 推理后结果
               2. 如果是转接人工，即需要通知用后端（让用户端看到转接提示），还需要通知客服端（让客服的前端 调用刷新工单列表的接口，让客服能够看到哪个用户创建了哪个工单）
               """
        # a) 保存ai_result到messages表
        message =Message(
            message_id=get_uid("msg"),
            conversation_id=conversation.id,
            role=MessageRole.AI,
            content=ai_result

        )

        self._session.add(message)

        # b) 更新会话的时间
        conversation.last_active_at =get_utcnow()
        # c) 保存实时推送事件到realtime_events
        self.realtime_service.add_event(
            conversation,message,
            notify_user=True,
            notify_staff=conversation.mode == ConversationMode.QUEUED

        )