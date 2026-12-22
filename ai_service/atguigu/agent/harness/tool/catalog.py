"""
@Author  :86729
@Time    :2026/12/21
@Desc    :管理工具
"""
from enum import StrEnum

from langchain.tools import BaseTool

from atguigu.agent.harness.tool.definition import search_products, get_product, list_orders, get_order, get_logistics, \
    list_after_sales, search_knowledge, load_skill


class ToolCategory(StrEnum):

    "工具分类"
    BUISINESS = "BUISINESS"
    KNOWLEDGE = "KNOWLEDGE"
    GUIDANCE = "GUIDANCE"  # 工具引导(引导类工具)

class ToolCatalog:
    """
      职责：静态管理
      """
    def __init__(self,tools:list[tuple[ToolCategory,BaseTool]]):
        self.tools = [tool for _,tool in tools]
        self.name_to_category = {tool.name:category for category,tool in tools}# 工具名和工具类别


    def get_agent_tools(self):
        """
               职责：将所有的工具（三类工具对象）返回给Agent
               :return:
               """
        return self.tools

    def get_tool_category(self, tool_name: str) -> ToolCategory:
        """
        职责： 根据工具名字获取工具类别
        :param tool_name:
        :return:
        """
        return self.name_to_category[tool_name]

TOOL_CATALOG = ToolCatalog(
    tools=[(ToolCategory.BUISINESS, search_products),
           (ToolCategory.BUISINESS, get_product),
           (ToolCategory.BUISINESS, list_orders),
           (ToolCategory.BUISINESS, get_order),
           (ToolCategory.BUISINESS, get_logistics),
           (ToolCategory.BUISINESS, list_after_sales),
           (ToolCategory.KNOWLEDGE, search_knowledge),
           (ToolCategory.GUIDANCE, load_skill)
           ]
)