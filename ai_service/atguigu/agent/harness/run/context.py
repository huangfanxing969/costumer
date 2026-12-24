"""
@Author  :86729
@Time    :2026/12/19
@Desc    :上下文模块
"""
import json
from dataclasses import dataclass
from typing import Any, NotRequired

from langchain.agents import AgentState
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage

from atguigu.agent.harness.rule.skill import SkillCode, SKILL_CATALOG
from atguigu.app.schemas import AgentRunPayload
from atguigu.common.settings import get_settings


@dataclass(slots=True, frozen=True)
class RequestContext:
    access_token: str
    trace_id: str

class AgentRunState(AgentState):
    skill_code:NotRequired[str]

def _format_message(message:dict[str, Any]) -> str:
    """
        职责：获取每一条消息的内容
        :param history_message:
        :return:
        """
    #1获取消息内容类型
    message_type = message['type']

    #2判断类型
    if message_type == 'text':
        return message['content'].get('text')

    return "该消息内容是一个对象：\n"+ json.dumps(message['content'],ensure_ascii=False)



def _build_history_messages(history_messages:list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
       职责：裁剪历史消息
       三级策略裁剪：
       一级：根据条数
       二级：消息内容字符数
       三级：根据消息角色(历史消息的开始第一条一定要是用户角色消息)
       :param history_messages:
       :return:
       """
    settings =get_settings()
    # 1. 根据条数裁剪,留最近的30条
    condidate_history = history_messages[-settings.history_message_limit:]
    # 2. 根据消息内容的长度裁剪，(最大允许消息内容的长度【字符数】12000)
    total_usage = 0
    messages :list[dict[str, Any]] = []
    for history_message in reversed(condidate_history):
        #a 计算每一条消的内容长度
        message_content = _format_message(history_message)
        message_content_len = len(message_content)

        #b 超过容量阈值
        if message_content_len +total_usage > settings.history_character_budget:
            break

        # c) 没有超过容量阈值
        messages.append(history_message)
        total_usage += message_content_len

        messages.reverse()

        #3 根据消息角色裁剪(生成器对象)
        user_message_index = next((index for index,message in enumerate(messages) if message['role'] == "USER"),None)

        #4 返回
    return messages[user_message_index:] if user_message_index is not None else messages


def _build_turn_messages(current_messages:list[dict[str,Any]])->str:
    """
        职责：构建当前轮次的消息内容
        当前轮次消息可能是1条 or 多条
        xxxx
        yyyy

        "1. xxxx
         2. yyyy
        "
        :param current_messages:
        :return:
        """
    messages_contents = [_format_message(message) for message in current_messages]

    if len(messages_contents) == 1:
        return messages_contents[0]
    item = "\n".join(f"{index}.{content}" for index,content in enumerate(messages_contents))

    return "当前轮次包含多条消息，请你作为一个整体理解：\n"+ item

def build_message_context(payload:AgentRunPayload,skill_code:SkillCode |None)->list[BaseMessage]:
    """
       职责: 根据用户的载荷消息内容，标准为LangChain的消息对象列表
       :param payload:
       :return:
       """
    final_messages: list[BaseMessage] = []
    # 1.  获取领域码对应的指导
    if skill_code is None:
        skill_definition = SKILL_CATALOG.get_skill_definition(skill_code)
        skill_guidance ="\n".join( [f"{index}.{guidance}"for index ,guidance in enumerate(skill_definition.guidance,start=1)]
                                   )
        final_messages.append(
            SystemMessage(content=f"已加载技能 {skill_code}，请遵循以下指引：\n{skill_guidance}")
        )
    #1 ,当前轮次对应的历史消息
    history_messages:list[dict[str, Any]] = _build_history_messages(payload.history_messages)

    final_messages.extend( [
        HumanMessage(content = _format_message(history_message))
        if history_message['role'] =="USER"
        else
        AIMessage(content = _format_message(history_message))
        for history_message in history_messages
    ])
    #2 当前轮次的消息
    message_content=_build_turn_messages(payload.current_messages)
    final_messages.append(HumanMessage(content =message_content))

    return final_messages