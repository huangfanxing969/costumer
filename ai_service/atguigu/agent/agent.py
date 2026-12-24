"""
@Author  :86729
@Time    :2026/12/19
@Desc    :
"""
from langchain.agents import create_agent
from langchain.agents.middleware import ModelFallbackMiddleware

from atguigu.agent.harness.middleware.scope import SkillScopeMiddleware
from atguigu.agent.harness.run.context import RequestContext, AgentRunState
from atguigu.agent.harness.tool.catalog import TOOL_CATALOG
from atguigu.agent.llm.adapter import get_main_llm_model_client, get_fallback_llm_model_client
from atguigu.agent.llm.output import AgentOutput
from atguigu.agent.llm.prompt import get_system_prompt


def create_ai_agent():
    """
        agent 入口函数
        :return:
        """
    return create_agent(# type: ignore
        model=get_main_llm_model_client(),
        tools=TOOL_CATALOG.get_agent_tools(),
        system_prompt=get_system_prompt(),
        name = "智能体客服",

        middleware=[
            SkillScopeMiddleware(),
            ModelFallbackMiddleware(get_fallback_llm_model_client())
        ],
        context_schema=RequestContext,
        state_schema=AgentRunState,
        response_format=AgentOutput,
    )