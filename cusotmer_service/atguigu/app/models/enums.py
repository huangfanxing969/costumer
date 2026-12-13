"""
@Author  :86729
@Time    :2026/12/11
@Desc    :
"""
from enum import StrEnum


class MessageRole(StrEnum):
    #消息角色枚举值
    USER = "USER"
    AI = "AI"
    HUMAN = "HUMAN"


class ConversationMode(StrEnum):
    #会话模式枚举值
    AI = "AI"
    HUMAN = "HUMAN"
    QUEUED = "QUEUED"
    CLOSED = "CLOSED"

class TurnStatus(StrEnum):
    #会话轮次状态枚举值
    COLLECTING = "COLLECTING"
    RUNNING = "RUNNING"
    SUPERSEDED = "SUPERSEDED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
class HandoffStatus(StrEnum):
    WAITING = "WAITING"
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"
