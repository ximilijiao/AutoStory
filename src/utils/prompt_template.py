import os
from jinja2 import Environment, FileSystemLoader, select_autoescape
from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


env = Environment(
    loader=FileSystemLoader(
        os.path.abspath(os.path.join(
            os.path.dirname(__file__), os.pardir, "prompts")),
        encoding="utf-8"
    ),
    autoescape=select_autoescape(),
    trim_blocks=True,
    lstrip_blocks=True,
)


def apply_prompt_template(
        prompt_name: str,
        params: dict = {},
):
    try:
        vars = {
            "locale": "zh-CN",  # en-US zh-CN
            **params,
        }
        system_prompt = env.get_template(
            f"{prompt_name}.md").render(**vars)
        chat_prompt = ChatPromptTemplate.from_messages(
            [SystemMessage(content=system_prompt), MessagesPlaceholder(variable_name="messages")])
        return chat_prompt
    except Exception as e:
        raise ValueError(f"Error applying template {prompt_name}: {e}")