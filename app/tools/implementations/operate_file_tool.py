from pathlib import Path

from abc import ABC

from typing import Any, Literal

from pydantic import Field, BaseModel
from app.tools.base_tool import BaseTool
from app.tools.decorators import register_tool

# 限制文件操作范围
FILE_ROOT = Path("./data/files").resolve()


class OperateFileArgs(BaseModel):
    operation: Literal["read", "write", "append", "delete", "list"] = Field(..., description="Operation type")
    file_name: str = Field(default="", description="File name or relative path")
    content: str = Field(default="", description="Content to write or append")


@register_tool("operate_file_tool")
class OperateFileTool(BaseTool, ABC):
    @property
    def name(self) -> str:
        return "operate_file_tool"

    @property
    def description(self) -> str:
        return "Operate file tool"

    @property
    def args_schema(self) -> type[BaseModel]:
        return OperateFileArgs

    async def execute(self, **kwargs) -> Any:
        try:
            args = OperateFileArgs(**kwargs)

            operation = args.operation

            # 创建根目录
            FILE_ROOT.mkdir(parents=True, exist_ok=True)

            # list 操作允许查看根目录
            if operation == "list" and not args.file_name:
                target = FILE_ROOT
            else:
                target = (FILE_ROOT / args.file_name).resolve()

            # 防止路径穿越，禁止访问根目录以外的文件
            if target != FILE_ROOT and FILE_ROOT not in target.parents:
                return {"success": False, "message": "Invalid file path"}

            if operation == "list":
                if not target.exists():
                    return {"success": False, "message": "Directory not found"}

                if not target.is_dir():
                    return {"success": False, "message": "Not a directory"}

                return {
                    "success": True,
                    "files": [
                        {
                            "name": item.name,
                            "is_dir": item.is_dir()
                        }
                        for item in target.iterdir()
                    ]
                }

            if operation == "read":
                if not target.is_file():
                    return {"success": False, "message": "File not found"}

                return {
                    "success": True,
                    "content": target.read_text(encoding="utf-8")
                }

            if operation == "write":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(args.content, encoding="utf-8")

                return {"success": True, "message": "File written"}

            if operation == "append":
                target.parent.mkdir(parents=True, exist_ok=True)

                with target.open("a", encoding="utf-8") as f:
                    f.write(args.content)

                return {"success": True, "message": "Content appended"}

            if operation == "delete":
                if not target.is_file():
                    return {"success": False, "message": "File not found"}

                target.unlink()

                return {"success": True, "message": "File deleted"}

        except Exception as e:
            return {
                "success": False,
                "message": str(e)
            }
