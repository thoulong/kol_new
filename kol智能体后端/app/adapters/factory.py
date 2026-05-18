from app.adapters.base import LlmAdapter
from app.adapters.openai_compatible import OpenAiCompatibleAdapter
from app.schemas import ModelConfig
from app.settings import settings


def create_llm_adapter(model_config: ModelConfig | None) -> LlmAdapter:
    config = model_config or ModelConfig()
    provider = config.provider or settings.default_provider
    api_key = config.api_key.get_secret_value() if config.api_key else settings.api_key_for(provider)

    if not api_key:
        raise ValueError(f"{provider} api_key is required")

    if provider == "deepseek":
        return OpenAiCompatibleAdapter(
            api_key=api_key,
            base_url=config.base_url or settings.deepseek_base_url,
            model=config.model or settings.deepseek_model,
            temperature=config.temperature if config.temperature is not None else settings.default_temperature,
            timeout_seconds=config.timeout_seconds or settings.model_timeout_seconds,
        )

    if provider == "doubao":
        return OpenAiCompatibleAdapter(
            api_key=api_key,
            base_url=config.base_url or settings.doubao_base_url,
            model=config.model or settings.doubao_model,
            temperature=config.temperature if config.temperature is not None else settings.default_temperature,
            timeout_seconds=config.timeout_seconds or settings.model_timeout_seconds,
        )

    raise ValueError(f"unsupported provider: {provider}")
