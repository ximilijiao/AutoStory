import importlib
import pkgutil
import re
import textwrap
import json
import json_repair
import os
from collections import defaultdict
from typing import Any, Callable, Dict, Optional, Tuple
from langchain_core.messages import BaseMessage
import yaml
import textwrap
from src.logger import logger

logger = logger.getChild(__name__)


def remove_all_whitespace(text: str) -> str:
    """
    移除字符串中的所有空白字符（包括空格、换行、制表符等）

    Args:
        text: 要处理的文本

    Returns:
        处理后的无空白字符文本
    """
    return re.sub(r'\s+', '', text)


def remove_think(text: str):
    """
    Remove <think>...</think> blocks and any stray </think> tags.

    Args:
        content (str): Content that may contain <think> tags or stray </think>.

    Returns:
        str: Cleaned content.
    """
    return re.sub(r'.*?</think>', '', text, flags=re.DOTALL).strip()


def repair_json_output(content: str) -> str:
    """
    Repair and normalize JSON output.

    Args:
        content (str): String content that may contain JSON

    Returns:
        str: Repaired JSON string, or original content if not JSON
    """

    content = str(content).strip()

    json_pattern = r"```json\s*({.*?})\s*```"

    match = re.search(json_pattern, content, re.DOTALL)

    if match:
        content = match.group(1)

    if content.startswith(("{", "[")) or "```json" in content or "```ts" in content:
        try:
            # If content is wrapped in ```json code block, extract the JSON part
            if content.startswith("```json"):
                content = content.removeprefix("```json")

            if content.startswith("```ts"):
                content = content.removeprefix("```ts")

            if content.endswith("```"):
                content = content.removesuffix("```")

            # Try to repair and parse JSON
            repaired_content = json_repair.loads(content)
            return json.dumps(repaired_content, ensure_ascii=False)
        except Exception as e:
            logger.error(f"JSON repair failed: {e}")
    return content


def get_task_and_executor(state) -> Tuple[str, str]:
    """
    get task and executor.

    Args:
        state: State

    Returns:

        Tuple[str, str]: tuple: (current_task, current_executor, task_type)。
    """
    task = ""
    executor = "reporter"
    task_type = "relax"

    if len(state.get("tasks")) > 0:
        task = state.get("tasks")[0]["task"]
        executor = state.get("tasks")[0]["executor"]
        task_type = state.get("tasks")[0]["task_type"]

    return task, executor, task_type


def pop_task(state) -> Tuple[list, list]:
    """
    pop task and executor from state["tasks"].

    Args:
        state: State
    """
    if len(state.get("tasks")) > 0:
        return (state.get("tasks").pop(0), state.get("tasks"))
    return ([], [])


def clean_message_content(content: str) -> str:
    """Clean the message content."""
    content = re.sub(
        r"\\+", " ", content)  # Replace multiple backslashes with a single one
    # Replace multiple whitespaces with a single one
    content = re.sub(r"\s+", " ", content)
    return content.strip()


def get_agent_name(file_name) -> str:
    return os.path.basename(file_name).replace(".py", "")


def collect_tools_from_modules(module_paths):
    from langchain_core.tools import BaseTool
    import importlib
    import inspect

    tools = []
    for path in module_paths:
        module = importlib.import_module(path)
        for _, obj in inspect.getmembers(module):
            if isinstance(obj, BaseTool):
                tools.append(obj)
    return tools


def categorize_executors(data: Dict[str, str]) -> list[dict[Any, Any]] | list[dict]:
    """
    Categorizes executor capabilities into VASP-related, QE-related, and general.

    Parameters:
        data (Dict[str, str]): A dictionary of executor keys and descriptions.

    Returns:
        Tuple containing:
            - vasp_dict (Dict[str, str]): Executors related to VASP.
            - qe_dict (Dict[str, str]): Executors related to QE.
            - general_dict (Dict[str, str]): All other executors.
    """
    if not data:
        return [{}, {}, {}, {}, {} ]
    dispatch = defaultdict(dict)

    for key, value in data.items():
        if key.startswith("executor_vasp"):
            dispatch['vasp'][key] = value
        elif key.startswith("executor_qe"):
            dispatch['qe'][key] = value
        elif key.startswith("executor_orca"):
            dispatch['orca'][key] = value
        elif key.startswith("executor_gaussian"):
            dispatch['gaussian'][key] = value
        else:
            dispatch['other'][key] = value

    return [dispatch['vasp'], dispatch['qe'], dispatch['orca'], dispatch['gaussian'], dispatch['other']]


def update_params(params: dict, update_dict: dict) -> dict:
    if params is None:
        params = {}
    params.update(update_dict)
    return params


def replace_env_vars(value: str) -> str:
    """Replace environment variables in string values."""
    if not isinstance(value, str):
        return value
    if value.startswith("$"):
        env_var = value[1:]
        return os.getenv(env_var, value)
    return value


def process_dict(config: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively process dictionary to replace environment variables."""
    result = {}
    for key, value in config.items():
        if isinstance(value, dict):
            result[key] = process_dict(value)
        elif isinstance(value, str):
            result[key] = replace_env_vars(value)
        else:
            result[key] = value
    return result


_config_cache: Dict[str, Dict[str, Any]] = {}


def load_yaml_config(file_path: str) -> Dict[str, Any]:
    """Load and process YAML configuration file."""
    # 如果文件不存在，返回{}
    if not os.path.exists(file_path):
        return {}

    # 检查缓存中是否已存在配置
    if file_path in _config_cache:
        return _config_cache[file_path]

    # 如果缓存中不存在，则加载并处理配置
    with open(file_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    processed_config = process_dict(config)

    # 将处理后的配置存入缓存
    _config_cache[file_path] = processed_config
    return processed_config


def get_project_base_directory():
    return os.path.abspath(
        os.path.join(
            os.path.dirname(os.path.realpath(__file__)),
            os.pardir,
            os.pardir,
        )
    )


def get_config_value(config, *keys):
    for key in keys:
        config = config.get(key)
        if config is None:
            return None
    return config


def plan_format(tasks: list[dict]) -> str:
    """
        计划样式函数
    """
    md_lines = []
    for t in tasks:
        if not md_lines:
            md_lines.append(f"**{t['task']}**") # 一级
        else:
            md_lines.append(f"\n**{t['task']}**")
        for sub in t.get("sub_task", []):
            md_lines.append(f" - {sub.strip()}")  # 二级， 1.1. 等
    return "\n".join(md_lines)



def is_valid_json(json_string) -> bool:
    try:
        data = json.loads(json_string)
        if isinstance(data, dict):
            return True
    except ValueError:
        return False
    return False


def delete_messages(state, N):
    # TODO : 优化多条HUMAN+AI的情况？
    messages = state["messages"]
    if len(messages) > 2*N+1:
        state = update_params(state, {"messages": messages[-(2*N+1):]})
    return state


def get_node_name(s: str):
    return s.replace("_node", "")


def is_agent_node(name: str):
    # 判断是否为有效的 node
    return name.endswith("_node")


def execlude_module(module, modules) -> bool:
    for m in modules:
        if module.startswith(m):
            return True
    return False

def load_nodes(package: str = "", exclude_modules: Optional[list] = None) -> Dict[str, str]:
    """
    从指定包中加载节点函数，提取其 docstring 中 'Describe: xxx' 的内容
    支持多行，直到遇到空行或 docstring 结束
    返回 { 节点名: describe字符串 }
    """
    _DescribeDict = {}

    if not package:
        return _DescribeDict

    try:
        # 获取当前模块对象
        package_module = importlib.import_module(package)
        package_path = package_module.__path__
    except ImportError as e:
        logger.error(f"无法导入包 {package}: {e}")
        return _DescribeDict

    prefix = f"{package}."
    for _, module_name, _ in pkgutil.walk_packages(package_path, prefix=prefix):
        if not execlude_module(module_name.replace(prefix, ""), exclude_modules or []):
            try:
                module = importlib.import_module(module_name)
                for attr_name in dir(module):
                    if is_agent_node(attr_name):  # 只处理 *_node 的函数
                        func = getattr(module, attr_name)
                        if not callable(func):
                            continue
                        doc = func.__doc__
                        if not doc:
                            continue

                        # 捕获 Describe 段落（多行）
                        match = re.search(r"Describe\s*:(.*)", doc, re.DOTALL)
                        if match:
                            describe_block = match.group(1)

                            # 按行处理，直到遇到空行
                            lines = []
                            for line in describe_block.splitlines():
                                if line.strip() == "":
                                    break
                                lines.append(line)

                            if lines:
                                cleaned = textwrap.dedent("\n".join(lines)).strip()
                                _DescribeDict[get_node_name(attr_name)] = cleaned

            except ImportError as e:
                logger.error(f"加载模块 {module_name} 失败: {e}")
            except Exception as e:
                logger.exception(f"处理模块 {module_name} 时发生未知错误: {e}")

    return _DescribeDict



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


def get_plan_tasks_from_rms(reporter_messages: dict)->list:
    # 从reporter_messages中获取计划
    if not reporter_messages:
        return []
    return  [{ 'task': t['task'], 'status': t['status'], 'sub_task': t['sub_task']} for t in reporter_messages['tasks']]
