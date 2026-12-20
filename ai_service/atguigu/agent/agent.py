"""
@Author  :86729
@Time    :2026/12/19
@Desc    :
"""
from langchain.agents import create_agent
from langchain.agents.middleware import ModelFallbackMiddleware

from atguigu.agent.harness.run.context import RequestContext
from atguigu.agent.llm.adapter import get_main_llm_model_client, get_fallback_llm_model_client


def create_ai_agent():
    """
        agent 入口函数
        :return:
        """
    return create_agent(
        model=get_main_llm_model_client(),
        tools=[],
        name = "智能体客服",
        middleware=[
            ModelFallbackMiddleware(get_fallback_llm_model_client())
        ],
        context_schema=RequestContext
    )