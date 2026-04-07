from typing import List, Optional, Union, Any
from pydantic import BaseModel, Field


class ContentItem(BaseModel):
    type: str = Field(...,
                      description="The type of content (text, image, etc.)")
    text: Optional[str] = Field(
        None, description="The text content if type is 'text'")
    image_url: Optional[str] = Field(
        None, description="The image URL if type is 'image'"
    )


class ChatMessage(BaseModel):
    role: str = Field(
        ..., description="The role of the message sender (user or assistant)"
    )
    content: Union[str, List[ContentItem]] = Field(
        ...,
        description="The content of the message, either a string or a list of content items",
    )


class Checkpoint(BaseModel):
    id: Optional[str] = Field(
        None, description="The checkpoint id"
    )
    node: Optional[str] = Field(
        None, description="The node name"
    )
    count: Optional[int] = Field(
        -1, description="The count of the checkpoint, -1 means the last checkpoint"
    )


class ChatRequest(BaseModel):
    messages: Optional[List[ChatMessage]] = Field(
        [], description="History of messages between the user and the assistant"
    )
    debug: Optional[bool] = Field(
        False, description="Whether to enable debug logging")
    conversationId: Optional[str] = Field(
        "", description="conversation id"
    )
    interrupt: Optional[Any] = Field(
        None, description="Interrupt feedback from the user on the plan"
    )
    params: Optional[dict] = Field(
        {}, description="params"
    )
    agent: Optional[str] = Field(
        "first_principles", description="agent"
    )
    context: Optional[dict] = Field(
        None, description="some environment variables include jwtToken ,cluster_id and userId"
    )
    checkpoint: Optional[Checkpoint] = Field(
        None, description="checkpoint"
    )
