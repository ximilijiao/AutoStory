import json
from typing import Dict, List, Optional, Tuple, Union
from langchain_core.messages import BaseMessage, ToolMessage, AIMessage
from langchain_core.tools.base import BaseTool
from abc import ABC, abstractmethod

from src.common.constants import Tag
from src.llms.llm import get_llm
from src.utils.prompt_template import apply_prompt_template
from src.logger import logger
from pydantic import BaseModel, Field

logger = logger.getChild(__name__)


class AgentNode(ABC):
    """
    Base class for agent nodes.

    Args:
        name (str): Node name.
        tags (List[str], optional): Tags must be either "visible" or "hidden".
        tools (List[BaseTool], optional): Tools bound to the node.
    """

    def __init__(self, name: str, tools: List[BaseTool] = [], params: Optional[Dict] = {}, tags: List[Tag] = []):
        self.name = name.lower()
        self.tags = [tag.value for tag in tags] if tags else [Tag.HIDDEN.value]
        self.tools = tools
        self.params = params

    @abstractmethod
    def execute(self, messages: List[BaseMessage], tools: List[str] = []) -> Union[BaseMessage, Dict, Tuple]:
        pass

    def _get_llm(self):
        """获取对应类型的LLM"""
        return get_llm(tags=self.tags)

    def _apply_prompt_template(self, params: Optional[Dict] = {}):
        """应用提示模板"""
        # 目录为 self.name "_" 前的字符
        print("*****{}".format(self.name))
        return apply_prompt_template(f"{self.name}", params)

    def _create_execution_chain(self, params: Optional[Dict] = {}):
        """创建执行链的通用方法"""
        system_prompts = self._apply_prompt_template(params)
        llm = self._get_llm()
        if self.tools:
            llm = llm.bind_tools(self.tools)
        return system_prompts | llm

    def p(self, phase: str, content: str = ""):
        """通用的日志记录方法"""
        logger.info(f"{self.name} {phase} {content}")


from langchain_core.output_parsers import JsonOutputParser


class GeneralAgent(AgentNode):
    def __init__(self, name, params: Optional[Dict] = {}, tools: Optional[List[BaseTool]] = None,
                 tags: List[Tag] = [], ):
        super().__init__(name, params=params, tools=tools, tags=tags)

    def execute(self, messages: List[BaseMessage]) -> BaseMessage:
        self.p("start")
        execution_chain = self._create_execution_chain(self.params)
        response = execution_chain.invoke(messages)
        self.p("result", response.content)
        self.p("end")
        return response


class GeneralJsonAgent(AgentNode):
    def __init__(self, name, params: Optional[Dict] = {}, tools: Optional[List[BaseTool]] = None):
        super().__init__(name, params=params, tools=tools)

    def execute(self, messages: List[BaseMessage]) -> BaseMessage:
        self.p("start")
        execution_chain = self._create_execution_chain(self.params) | JsonOutputParser()
        response = execution_chain.invoke(messages)
        self.p("result", response)
        self.p("end")
        return response
