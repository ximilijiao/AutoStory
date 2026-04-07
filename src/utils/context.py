import contextvars

cv_conversation_id = contextvars.ContextVar("conversationId", default=None)
