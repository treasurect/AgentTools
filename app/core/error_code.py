from enum import Enum


class ErrorCode(Enum):
    SUCCESS = (200, "success")
    BAD_REQUEST = (400, "请求参数错误")
    UNAUTHORIZED = (401, "未登录或登录已过期")
    FORBIDDEN = (403, "没有操作权限")
    NOT_FOUND = (404, "资源不存在")
    INTERNAL_ERROR = (500, "服务器内部错误")

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
