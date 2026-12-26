"""
@Author  :86729
@Time    :2026/12/23
@Desc    :
"""
from io import BytesIO
from typing import Any

from fastapi import UploadFile
from pypdf import PdfReader
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.models.models import KnowledgeChunk, AgentTrace, AgentToolCall
from atguigu.infrastructure.db import session_factory


class AdminService:

    def __init__(self,session:AsyncSession):
        self._session = session


    async def upload_knowledge(self,file:UploadFile)->list[dict[str, Any]]:
        """
               职责：根据上传的pdf文件，切分块数，并且返回切分后的块数，存储到数据库的表中
               :param file:
               :return:
               """
        # 1. 获取文件的字节数组
        bytes = await file.read()
        # 2. 利用pdf读取器获取pdf文件的内容
        pdf_reader =PdfReader(BytesIO(bytes))

        # 3. 提取PDF所有页的内容
        content = "\n".join([page.extract_text() for page in pdf_reader.pages])
        chunk = KnowledgeChunk(
            file_name=file.filename,
            content=content,
        )

        self._session.add(chunk)
        await self._session.commit()
        return 1


    async def search_knowledge(self)->list[dict[str, Any]]:
        """
                   职责：查询上传文档的块信息
                   :return:
                   """
        stmt = select(KnowledgeChunk).order_by(KnowledgeChunk.created_at.desc())

        chunks = list((await self._session.scalars(stmt)).all())

        return [
            {
                "id": chunk.id,
                "file_name": chunk.file_name,
                "content": chunk.content,
                "created_at": chunk.created_at
            }
            for chunk in chunks

        ]

    async def get_metrics(self):
        return {
            "agent_runs": await self._metric(metric=func.count(AgentTrace.id)),
            "average_latency_ms":await self._metric(metric=func.avg(AgentTrace.latency_ms)),
            "input_tokens":await self._metric(metric=func.sum(AgentTrace.input_tokens)),
            "output_tokens":await self._metric(metric=func.sum(AgentTrace.output_tokens)),
        }
    async def _metric(self,metric)->int:
        return await self._session.scalar(select(metric))

    async def get_runs(self)->list[dict[str, Any]]:
        """
               职责： 查询最近允许的Agent轨迹
               :return:
               """
        stmt = select(AgentTrace).order_by(AgentTrace.created_at.desc()).limit(20)
        agent_traces =list(( await self._session.scalars(stmt)).all())

        return [ {
                "id": trace.id,
                "conversation_id": trace.conversation_id,
                "state": (trace.result or {}).get('reply_type') or trace.status,# 先以回复类型为准，在以status为准
                "model_name": trace.model_name,
                "latency_ms": trace.latency_ms,
                "input_tokens": trace.input_tokens,
                "output_tokens": trace.output_tokens
                }
            for trace in agent_traces]

    async def get_run(self, trace_id)->dict[str, Any]:
        agent_trace = await self._session.get(AgentTrace, trace_id)

        stmt = select(AgentToolCall).where(AgentToolCall.trace_id == trace_id).order_by(AgentToolCall.created_at)

        agent_tool_calls =list((await self._session.scalars(stmt)).all())

        return {
            "run":{
                "id":agent_trace.id,
                "state": (agent_trace.result or {}).get('reply') or agent_trace.status,
                "input_tokens": agent_trace.input_tokens,
                "output_tokens": agent_trace.output_tokens,
                "prompt_version": agent_trace.prompt_version,
                "outcome": agent_trace.result

            },
            "tool_calls":
                [{
                    "tool_call_id":tool_call.tool_call_id,
                    "tool_name":tool_call.tool_name,
                    "arguments":tool_call.arguments,
                    "latency_ms":tool_call.latency_ms,

                }
                    for tool_call in agent_tool_calls]
        }

async def search_kb():
    """
        :return:
        """
    async with session_factory() as session:
        chunks = list((await session.scalars(select(KnowledgeChunk).order_by(KnowledgeChunk.created_at))).all())
        return {
            "success": True,
            "code":"OK",
            "message": "查询知识文档成功",
            "data":[
                {
                    "file_name": chunk.file_name,
                    "content": chunk.content,
                }for chunk in chunks
            ]
        }