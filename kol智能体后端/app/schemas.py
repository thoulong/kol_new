from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ModelConfig(BaseModel):
    provider: Literal["deepseek", "doubao"] = Field(default="deepseek", description="模型供应商")
    api_key: SecretStr | None = Field(default=None, description="本次请求使用的 API Key，不落盘保存")
    model: str | None = Field(default=None, description="模型名；豆包可填写火山方舟模型名或 endpoint id")
    base_url: str | None = Field(default=None, description="OpenAI 兼容接口 base URL，不包含 /chat/completions")
    temperature: float | None = Field(default=None, ge=0, le=2, description="模型温度")
    timeout_seconds: float | None = Field(default=None, gt=0, description="模型调用超时时间")


class StoryboardRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    video_script: str = Field(..., min_length=1, description="短视频口播文案")
    model_options: ModelConfig | None = Field(default=None, alias="model_config", description="可选模型配置")


class VoiceTagsRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    script_with_dialogue: str = Field(..., min_length=1, description="分镜脚本（含口播文案）")
    model_options: ModelConfig | None = Field(default=None, alias="model_config", description="可选模型配置")
