
import json
from dataclasses import dataclass
from typing import Any, NotRequired

from langchain.agents import AgentState
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage

from atguigu.agent.harness.rule.skill import SkillCode, SKILL_CATALOG
from atguigu.app.schemas import AgentRunPayload
from atguigu.common.settings import get_settings

context_code = r"""
上下文构建与历史消息裁剪。
裁剪原则：
1. 以 USER 消息作为一轮对话的起点，整轮保留，不拆开 USER/AI 消息。
2. 从最近轮次向前选择，只保留连续的最近历史。
3. 使用 Token 近似预算，而不是字符预算。
4. 单轮历史超过剩余预算时停止向前选择，不截断该轮，避免破坏语义。
5. 当前轮消息始终单独加入，不参与历史预算。
"""



@dataclass(slots=True, frozen=True)
class RequestContext:
    access_token: str
    trace_id: str


class AgentRunState(AgentState):
    skill_code: NotRequired[str]


def _format_message(message: dict[str, Any]) -> str:
    """将一条业务消息的 content 转成可供 LLM 阅读的文本。"""
    message_type = message.get("type", "text")
    content = message.get("content") or {}

    if message_type == "text":
        text = content.get("text", "")
        return str(text) if text is not None else ""

    return "该消息内容是一个对象：\n" + json.dumps(
        content, ensure_ascii=False, default=str
    )


def _estimate_tokens(text: str) -> int:
    """
    对中英文混合文本做轻量 Token 估算。

    这是预算估算，不等同于具体模型 tokenizer 的精确计数。
    中文/日文等 CJK 字符按约 1 token 计；其余字符按约 4 字符/token 计，
    并为 JSON 标点、格式开销增加少量余量。
    """
    if not text:
        return 0

    cjk_count = 0
    other_count = 0
    for char in text:
        code = ord(char)
        if (
            0x4E00 <= code <= 0x9FFF
            or 0x3400 <= code <= 0x4DBF
            or 0x3040 <= code <= 0x30FF
            or 0xAC00 <= code <= 0xD7AF
        ):
            cjk_count += 1
        else:
            other_count += 1

    estimated = cjk_count + (other_count + 3) // 4
    # 预留少量 token 给消息边界、角色标记及序列化误差。
    return estimated + max(1, estimated // 20)


def _split_history_turns(
    history_messages: list[dict[str, Any]],
) -> list[list[dict[str, Any]]]:
    """
    按 USER 消息切分对话轮次。

    一轮从 USER 开始，到下一条 USER 之前结束。
    如果历史开头存在没有对应 USER 的孤立 AI 消息，则丢弃该段，
    避免把不完整的旧轮次注入上下文。
    """
    turns: list[list[dict[str, Any]]] = []
    current_turn: list[dict[str, Any]] = []

    for message in history_messages:
        role = str(message.get("role", "")).upper()

        if role == "USER":
            if current_turn:
                turns.append(current_turn)
            current_turn = [message]
        elif current_turn:
            # 当前项目历史消息主要是 USER/AI。
            # 非 USER 消息仍归入当前轮，避免误拆工具或其他消息类型。
            current_turn.append(message)

    if current_turn:
        turns.append(current_turn)

    return turns


def _turn_token_count(turn: list[dict[str, Any]]) -> int:
    """估算一整个对话轮次的 Token 消耗。"""
    return sum(_estimate_tokens(_format_message(message)) for message in turn)


def _build_history_messages(
    history_messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    按完整轮次和 Token 预算裁剪历史消息。

    history_message_limit 仍作为消息数量的上限保护；
    history_token_budget 是历史消息的主要预算约束。
    """
    if not history_messages:
        return []

    settings = get_settings()
    message_limit = max(1, settings.history_message_limit)
    token_budget = max(1, settings.history_token_budget)

    turns = _split_history_turns(history_messages)

    selected_turns_reversed: list[list[dict[str, Any]]] = []
    used_tokens = 0
    used_messages = 0

    # 从最近一轮向前选择，保证最终留下的是连续的最近历史。
    for turn in reversed(turns):
        turn_tokens = _turn_token_count(turn)
        turn_messages = len(turn)

        # 不拆轮次：最新历史轮次若本身过大，也不把它切成半轮。
        if used_tokens + turn_tokens > token_budget:
            break

        if used_messages + turn_messages > message_limit:
            break

        selected_turns_reversed.append(turn)
        used_tokens += turn_tokens
        used_messages += turn_messages

    selected_messages: list[dict[str, Any]] = []
    for turn in reversed(selected_turns_reversed):
        selected_messages.extend(turn)

    return selected_messages


def _build_turn_messages(current_messages: list[dict[str, Any]]) -> str:
    """把当前轮次的多条消息合并成一个完整的用户输入。"""
    messages_contents = [_format_message(message) for message in current_messages]

    if len(messages_contents) == 1:
        return messages_contents[0]

    item = "\n".join(
        f"{index}. {content}"
        for index, content in enumerate(messages_contents, start=1)
    )
    return "当前轮次包含多条消息，请你作为一个整体理解：\n" + item


def build_message_context(
    payload: AgentRunPayload,
    skill_code: SkillCode | None,
) -> list[BaseMessage]:
    """
    根据请求载荷构建 LangChain 消息列表。

    历史消息受 history_token_budget 约束；
    当前轮消息不参与历史预算，始终保留。
    """
    final_messages: list[BaseMessage] = []

    # 1. 注入当前领域技能指导。
    if skill_code is not None:
        skill_definition = SKILL_CATALOG.get_skill_definition(skill_code)
        skill_guidance = "\n".join(
            f"{index}. {guidance}"
            for index, guidance in enumerate(skill_definition.guidance, start=1)
        )
        final_messages.append(
            SystemMessage(
                content=f"已加载技能 {skill_code}，请遵循以下指引：\n{skill_guidance}"
            )
        )

    # 2. 注入裁剪后的历史消息。
    history_messages = _build_history_messages(payload.history_messages)

    for history_message in history_messages:
        content = _format_message(history_message)
        role = str(history_message.get("role", "")).upper()

        if role == "USER":
            final_messages.append(HumanMessage(content=content))
        else:
            final_messages.append(AIMessage(content=content))

    # 3. 当前轮次始终保留，不因历史预算不足而丢弃。
    current_message_content = _build_turn_messages(payload.current_messages)
    final_messages.append(HumanMessage(content=current_message_content))

    return final_messages




