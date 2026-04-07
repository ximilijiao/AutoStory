import asyncio
import json
import os
import re
import time
from uuid import uuid4
from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from typing import List, cast, Dict, Optional, Any
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from langchain_core.messages import ToolMessage, BaseMessage, RemoveMessage, HumanMessage
from langgraph.types import Command
from langgraph.checkpoint.base import copy_checkpoint
from src.graph.builder import build_graph_with_memory
from src.server.chat_request import ChatMessage, ChatRequest, Checkpoint
from src.utils.k8s_client import _start_k8s_client_refresh
from src.utils.utils import repair_json_output, update_params, is_valid_json
from src.logger import logger
from src.middleware import contextual_middleware

logger = logger.getChild(__name__)


# 全局变量
AGENTS = {}
CLUSTER_ID = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: 初始化所有 agents
    global AGENTS
    AGENTS = {
        "general_agents":  build_graph_with_memory(),
    }
    print("✅ All agents initialized.")

    _start_k8s_client_refresh()
    print("✅ Started periodic K8s client refresh task.")

    yield
    # Shutdown: 清理资源
    print("🛑 Shutting down agents...")
    AGENTS.clear()


app = FastAPI(
    title="SAGFlow API",
    description="API for SAGFlow",
    version="1.0.0",
    lifespan=lifespan
)


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(contextual_middleware)


class StreamBuilder:
    """
    流数据构建器，用于生成 SSE 格式的事件数据
    """

    # 定义需要特殊处理的中断角色列表
    INTERRUPT_NODES = {
        "executor_general_quantum",
        "executor_general_job",
        "executor_general_app",
        "executor_general_platform",
        "download_vasp",
        "validator_queue",
        "executor_general_platform_keyword"
    }

    def __init__(self, conversationId: str):
        self.conversationId = conversationId
        self.first_layer = {
            "conversationId": conversationId,
            "clusterId": CLUSTER_ID.get(conversationId, None),
            "created": int(time.time()),
            "model": "model",
            "object": "chat.completion.chunk",
            "usage": None,
            "node": None,
        }

    def update_node(self, node: str):
        """
        更新事件中的节点信息
        """
        self.first_layer["node"] = node

    def build_choices_layer(self, content: str, node: str = None):
        """
        构建 choices 数据结构
        """
        return {
            "choices": [
                {
                    "delta": {
                        "content": content,
                        "role": node,
                        "tool_calls": None,
                    },
                    "finish_reason": None,
                    "index": 0,
                    "logprobs": None,
                }
            ]
        }

    def build_interrupt_layer(self, content: dict):
        """
        构建中断事件
        """
        event_data = self.first_layer.copy()
        event_data.update({"interrupt": content})
        return self.make_event("interrupt", event_data)

    def build_message_chunk_layer(
        self, message_chunk: BaseMessage, node: Optional[str] = None
    ):
        """
        构建消息块事件
        """
        # 将消息处理为 interrupt
        if node in self.INTERRUPT_NODES and is_valid_json(message_chunk.content):
            logger.info("general interrupt render")
            content = json.loads(message_chunk.content)
            if content.get("event") in ["general"]:
                return self.build_interrupt_layer(json.loads(message_chunk.content))

        # 添加完成原因和模型信息
        event_data = self.first_layer.copy()
        choices = self.build_choices_layer(
            content=message_chunk.content,
            node=node or getattr(message_chunk, "name", ""),
        )
        choices["choices"][0]["finish_reason"] = message_chunk.response_metadata.get(
            "finish_reason"
        )
        event_data.update(choices)
        event_data["model"] = message_chunk.response_metadata.get(
            "model_name", "model")
        return self.make_event("message_chunk", event_data)

    def make_event(self, event_type: str, data: Dict[str, Any]):
        """
        生成 SSE 格式的事件数据

        Args:
            event_type: 事件类型
            data: 事件数据

        Returns:
            格式化的 SSE 事件字符串
        """
        # 移除空的 content 字段以减少传输数据
        if "content" in data and not data["content"]:
            data.pop("content")
        return sse_msg(json.dumps(data, ensure_ascii=False), event_type)


# ========================
# 接口定义
# ========================
@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    logger.info("Received chat stream request")
    try:
        return StreamingResponse(
            astream_workflow_generator(
                request.model_dump()["messages"],
                request.agent,
                request.conversationId,
                request.interrupt,
                request.params,
                request.context,
                request.checkpoint
            ),
            media_type="text/event-stream",
        )
    except Exception as e:
        logger.error(f"Stream API error: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)},
        )


async def aget_state_history(agent: str, thread_id: str, node: Optional[str] = None):
    """
    获取状态历史记录
    """
    config = {"configurable": {"thread_id": thread_id}}
    content = []
    try:
        states = AGENTS.get(agent).aget_state_history(config)

        async for state in states:
            checkpoint_id = state.config.get(
                "configurable").get("checkpoint_id")

            if not checkpoint_id:
                continue

            metadata_node = list(state.metadata.get("writes").keys())[
                0] if state.metadata.get("writes") else "__start__"

            if node and metadata_node != node:
                continue

            content.append(
                {
                    "node": metadata_node,
                    "next": state.next,
                    "thread_id": state.config.get("configurable").get("thread_id"),
                    "checkpoint_id": state.config.get("configurable").get("checkpoint_id"),
                    "values": state.values,
                    "config": state.config,
                    "metadata": state.metadata,
                    "created_at": state.created_at,
                    # "parent_config": state.parent_config,
                    # "tasks": state.tasks,
                    # "interrupts": state.interrupts,
                }
            )
    except Exception as e:
        logger.error(f"get state_history: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": f"No agent: {agent}. {e}"}
        )
    return {"content": content}


@app.get("/api/state_history")
async def state_history(request: Request):
    """
    GET /api/get_state_history?thread_id=12345&agent=first_principles&node=planner
    """
    params = request.query_params
    thread_id = params.get("thread_id")
    node = params.get("node")
    if not thread_id:
        err = {"error": "Missing thread_id in query parameters"}
        return JSONResponse(status_code=400, content=err)

    agent = params.get("agent", "first_principles")

    return await aget_state_history(agent=agent, thread_id=thread_id, node=node)


@app.get("/api/is_active")
async def is_active(request: Request):
    """
    GET /api/is_active?conversationId=12345
    """
    params = request.query_params
    conversationId = params.get("conversationId")
    if not conversationId:
        logger.error(
            f"is_active: Missing conversationId in query parameters")
        return False
    return await get_key(conversationId)


@app.post("/api/is_batch_active")
async def is_batch_active(request: Request):
    """
    post /api/is_batch_active
    """
    body = await request.json()
    conversationIds = body.get("conversationIds", [])
    response = {}
    if not conversationIds:
        logger.error(
            f"is_batch_active: Missing conversationId in query parameters")
        return response
    try:
        for conversationId in conversationIds:
            response[conversationId] = await get_key(conversationId)
    except Exception as e:
        logger.error(f"is_batch_active: {e}")
    return response


@app.get("/api/probe")
def get_probe():
    version = os.getenv("version", "unknown")
    return JSONResponse(status_code=200, content={"version": version, "status": "ok"})


# ========================
# 异步流式数据生成器
# ========================
async def astream_workflow_generator(
    messages: List[ChatMessage],
    agent_str: str,
    conversationId: str,
    interrupt: str,
    params: dict,
    context: dict,
    checkpoint: Optional[Checkpoint] = None,
):
    """
    异步流式工作流生成器

    Args:
        messages: 聊天消息列表
        agent_str: 代理名称
        conversationId: 会话ID
        interrupt: 中断信息
        params: 参数
        context: 上下文信息

    Yields:
        SSE 格式的事件数据
    """
    # ========================
    # 参数预处理
    # ========================
    # get conversationId
    if not conversationId:
        conversationId = str(uuid4())

    # get agent
    agent = AGENTS.get(agent_str)
    if not agent:
        logger.error(f"No agent found: {agent_str}")
        yield sse_msg(f"No agent found: {agent_str}", "error")
        return

    # combine params and context
    if not context:
        logger.error(f"No context found")
        yield sse_msg(f"No context found", "error")
        return
    params = update_params(params, context)
    params = update_params(params, {"conversationId": conversationId})

    # get clusterId
    if interrupt and isinstance(interrupt, dict):
        try:
            clusterId = interrupt.get(
                "content", None).get("clusterId", None)
            CLUSTER_ID[conversationId] = clusterId
            logger.info(
                f"conversationId: {conversationId}, clusterId: {clusterId}")
        except (AttributeError, KeyError, TypeError) as e:
            logger.warning(f"Failed to extract clusterId from interrupt: {e}")

    # ========================
    # checkpoint 预处理
    # ========================
    input = {"messages": messages, "params": params}
    config = {"configurable": {"thread_id": conversationId}}
    if checkpoint:
        if not checkpoint.node and not checkpoint.id:
            yield sse_msg("Either node or checkpoint_id must be provided", "error")
            return
        input = None   
        checkpoint_id = checkpoint.id
        if not checkpoint_id:
            state_result = await aget_state_history(agent=agent_str, thread_id=conversationId, node=checkpoint.node)
            count = int(checkpoint.count) or -1
            checkpoint_id = state_result["content"][count]["checkpoint_id"]
        config = {"configurable": {"thread_id": conversationId, "checkpoint_id": checkpoint_id, "checkpoint_ns": ""}}
        # 更新checkpoint数据
        if messages or params:
            node = checkpoint.node
            tuple_data = await agent.checkpointer.aget_tuple(config)
            checkpoint_data = copy_checkpoint(tuple_data.checkpoint)
            writes = {node: {}}
            new_versions = {}
            for data, channel in [(messages, "messages"), (params, "params")]:
                if data:
                    checkpoint_data["channel_values"][channel] = data
                    writes[node][channel] = data
                    old_version = checkpoint_data["channel_versions"][channel]
                    new_version = str(int(old_version) + 1) if old_version.isdigit() else f"{old_version}.1"
                    checkpoint_data["channel_versions"][channel] = new_version
                    new_versions[channel] = new_version
            
            metadata = tuple_data.metadata
            metadata.update({"writes": writes, "source": "update", "step": metadata["step"] + 1})
            config = await agent.checkpointer.aput(config, checkpoint_data, metadata, new_versions)
            
        logger.info(f"Start time travel, node:{checkpoint.node}, count:{checkpoint.count}, checkpoint_id:{checkpoint_id}")  

    stream_mode = ["messages", "updates", "custom"]
    logger.info(f"Start chat streaming: {input, config, stream_mode}")

    if interrupt:
        logger.info(f"Interrupt: {interrupt}")
        input = Command(resume=interrupt)

    # 创建流构建器
    builder = StreamBuilder(conversationId=conversationId)
    async for _, _, event_data in agent.astream(
        input,
        config=config,
        stream_mode=stream_mode,
        subgraphs=True,
    ):
        # TODO remove me, keep for debug
        # print(f"event_data\n{event_data}")

        # 处理字典类型的事件数据（如中断）
        if isinstance(event_data, dict):
            if "__interrupt__" in event_data:
                yield handle_interrupt(builder, event_data)
            continue
        # 处理消息类型的事件数据
        message_chunk, message_metadata = cast(
            tuple[BaseMessage, dict], event_data)
        node = message_metadata.get("langgraph_node")
        builder.update_node(node)

        # ========================
        # 显示和隐藏消息
        # 1.有 visible 消息显示。
        # 2.默认 langgraph 模型消息不显示。
        # 3.默认 AIMessage 消息显示。
        # ========================
        if getattr(message_chunk, "tags", None):
            message_metadata["tags"] = [
                tag if isinstance(tag, str) else tag.value for tag in message_chunk.tags
            ]

        if isinstance(message_metadata.get("tags"), list) and (
            not message_metadata.get("tags")
            or "visible" not in message_metadata.get("tags")
        ):
            continue

        # 模拟流式响应
        if getattr(message_chunk, "delay", None):
            if float(message_chunk.delay) > 0:
                await asyncio.sleep(message_chunk.delay)

        # 处理并生成消息
        processed_event = handle_message_chunk(builder, message_chunk, node)
        if processed_event:
            yield processed_event


# ========================
# 主要业务逻辑
# ========================
def handle_interrupt(builder: StreamBuilder, event_data):
    """
    处理中断事件

    Args:
        builder: 流构建器实例
        event_data: 中断事件数据

    Returns:
        格式化的 SSE 中断事件
    """
    value = event_data["__interrupt__"][0].value
    data = {
        "event": value.get("event"),
        "describe": value.get("describe"),
        "componentType": value.get("componentType"),
        "component": value.get("component"),
    }
    content = {}
    content.update(data)
    return builder.build_interrupt_layer(content=content)


def handle_message_chunk(builder: StreamBuilder, message_chunk, node):
    """
    处理不同类型的消息块

    Args:
        builder: 流构建器实例
        message_chunk: 消息块
        node: 消息节点

    Returns:
        格式化的 SSE 消息事件，如果需要忽略则返回 None
    """
    # 处理需要忽略的消息类型
    if isinstance(message_chunk, (RemoveMessage, ToolMessage)) or is_tool_call_message(message_chunk):
        return None
    else:
        # 如果有错误，格式化错误信息
        error_str = message_chunk.additional_kwargs.get("error", "")
        if "message" in error_str:
            match = re.search(r"\{.*\}", error_str)
            if match:
                data = match.group(0)
                err_msg = (
                    json.loads(repair_json_output(data))
                    .get("error", {})
                    .get("message", "")
                )
                message_chunk.content = err_msg
                logger.error(f"Error in message chunk: {err_msg}")

        # 构建并返回消息块
        return builder.build_message_chunk_layer(message_chunk, node=node)


def is_tool_call_message(msg: BaseMessage) -> bool:
    """
    判断消息是否为工具调用消息
    """
    return (
        (hasattr(msg, "tool_calls") and msg.tool_calls) or
        (hasattr(msg, "tool_call_chunks") and msg.tool_call_chunks)
    )


def sse_msg(message: str, event_type: Optional[str] = "message_chunk") -> str:
    """
    生成 SSE 格式的消息

    Args:
        message: 消息内容
        event_type: 事件类型，默认为 "message_chunk"

    Returns:
        格式化的 SSE 消息字符串
    """
    return f"event: {event_type}\ndata: {message}\n\n"