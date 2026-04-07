from dataclasses import dataclass
from typing import Annotated, TypedDict

from langchain_openai import ChatOpenAI
# from sqlmodel import select
from src.config import CONF
# from src.db.database import get_db_session
# from src.db.models import LLM
from src.common.constants import Tag
from src.logger import logger

logger = logger.getChild(__name__)

# Cache for LLM instances
_llm_cache: dict[str, ChatOpenAI] = {}

DEFAULT_LLM_MODEL = "deepseek-v3-250324"  # deepseek-v3-1-250821"
DEFAULT_TAG = [Tag.VISIBLE.value]


@dataclass
class LLM_CONF:
    base_url: str
    api_key: str
    model: str
    tags: list[Tag]
    disable_streaming: bool


def get_llm_conf(llm_model: str = DEFAULT_LLM_MODEL, tags: list[Tag] = DEFAULT_TAG) -> LLM_CONF:
    llms = CONF.get("llm", [])
    llm_conf = next(
        (l for l in llms if l.get("model") == llm_model), None)

    # if CONF.get("agent", {}).get("use_db", False):
    #     with get_db_session() as session:
    #         db_llms = session.exec(select(LLM)).all()
    #         db_llm = next(
    #             (l for l in db_llms if l.model == llm_model), None)
    #         if db_llm:
    #             llm_conf = {
    #                 "base_url": db_llm.base_url,
    #                 "model": db_llm.model,
    #                 "api_key": db_llm.api_key
    #             }

    if not llm_conf:
        logger.error(f"No LLM configuration found for type: {llm_model}")
        raise ValueError(f"No LLM configuration found for type: {llm_model}")

    # 验证必要字段
    required_fields = ["model", "api_key", "base_url"]
    for field in required_fields:
        if not llm_conf.get(field):
            logger.error(
                f"Required field '{field}' is missing or None in LLM configuration for type: {llm_model}")
            raise ValueError(
                f"Required field '{field}' is missing for LLM type: {llm_model}")

    llm_conf = LLM_CONF(
        base_url=llm_conf.get("base_url"),
        model=llm_conf.get("model"),
        api_key=llm_conf.get("api_key"),
        tags=tags,
        disable_streaming="visible" not in tags
    )

    logger.info(f"Creating llm: {llm_conf}")

    return llm_conf


def _create_llm(llm_model: str = DEFAULT_LLM_MODEL, tags: list[Tag] = DEFAULT_TAG) -> ChatOpenAI:
    llm_conf = get_llm_conf(llm_model, tags)
    return ChatOpenAI(**llm_conf.__dict__,max_tokens = 4096, temperature=0.7)


def get_llm(
    llm_model: str = DEFAULT_LLM_MODEL,
    tags: list[Tag] = DEFAULT_TAG,
) -> ChatOpenAI:
    llm_key = llm_model + "_".join(sorted(tags)).strip()
    if llm_key in _llm_cache:
        return _llm_cache[llm_key]
    llm = _create_llm(llm_model, tags)
    _llm_cache[llm_key] = llm
    return llm


def get_llm_with_conf(llm_conf: dict = {}, tags: list[Tag] = DEFAULT_TAG) -> ChatOpenAI:
    try:
        if not llm_conf:
            return None
        _llm_conf = LLM_CONF(
            base_url=llm_conf.get("base_url"),
            model=llm_conf.get("model"),
            api_key=llm_conf.get("api_key", "no_key"),
            tags=tags,
            disable_streaming="visible" not in tags
        )
        return ChatOpenAI(**_llm_conf.__dict__)
    except Exception as e:
        logger.error(e)
        return None
llm = get_llm()
class AgentRouterFormatter(TypedDict):
    solve_agent_name: Annotated[str, ..., "The name of the agent that best solves users’ problems."]

novel_llm = get_llm("qwen3-max")
llm_with_json = llm.with_structured_output(AgentRouterFormatter, method="json_schema")
if __name__ == "__main__":
    llm = get_llm()
    print(llm_with_json.invoke("Hello"))
