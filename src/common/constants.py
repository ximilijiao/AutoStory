from enum import Enum

DEFAULT_LANG = "zh-CN"  # en-US zh-CN


class Tag(str, Enum):
    VISIBLE = "visible"
    HIDDEN = "hidden"