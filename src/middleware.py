from fastapi import Request
from src.utils.context import cv_conversation_id


async def contextual_middleware(request: Request, call_next):
    body = {}
    if request.method == "POST":
        body = await request.json()
    conversationId = body.get("conversationId", "N/A")
    # 设置上下文
    token = cv_conversation_id.set(conversationId)
    try:
        request.state.body = body
        response = await call_next(request)
    finally:
        # 清理上下文
        cv_conversation_id.reset(token)

    return response
