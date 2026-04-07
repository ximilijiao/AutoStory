import logging
import os
from src.utils.context import cv_conversation_id


class ContextuaFilter(logging.Filterer):
    def filter(self, record):
        record.conversationId = cv_conversation_id.get() or "N/A"
        return True


logger = logging.getLogger()

# Configure logging
formatter = logging.Formatter(
    "%(asctime)s %(name)s %(levelname)s %(conversationId)s: %(message)s",
)

# 控制台日志处理器
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
console_handler.addFilter(ContextuaFilter())

# 文件日志处理器
file_path = os.path.join(os.getenv("log_path", "/var/log"),
                         os.getenv("log_filename", "sag-flow.log"))
file_handler = logging.FileHandler(file_path)
file_handler.setFormatter(formatter)
file_handler.addFilter(ContextuaFilter())

# 清除现有处理器并添加新的处理器
logger.handlers.clear()
logger.addHandler(console_handler)
logger.addHandler(file_handler)

log_level = os.getenv("log_level", "INFO").upper()
logger.setLevel(getattr(logging, log_level, logging.INFO))
logger.propagate = False  # 防止传播到根日志器
