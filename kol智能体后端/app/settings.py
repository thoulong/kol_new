import os


class Settings:
    max_concurrent_workflows: int = int(os.getenv("KOL_MAX_CONCURRENT_WORKFLOWS", "100"))
    queue_timeout_seconds: float = float(os.getenv("KOL_QUEUE_TIMEOUT_SECONDS", "10"))
    default_provider: str = os.getenv("KOL_DEFAULT_PROVIDER", "deepseek")
    default_temperature: float = float(os.getenv("KOL_DEFAULT_TEMPERATURE", "0.2"))
    model_timeout_seconds: float = float(os.getenv("KOL_MODEL_TIMEOUT_SECONDS", "60"))

    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    deepseek_api_key: str | None = os.getenv("DEEPSEEK_API_KEY")

    doubao_base_url: str = os.getenv("DOUBAO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
    doubao_model: str = os.getenv("DOUBAO_MODEL", "doubao-seed-1-6-250615")
    doubao_api_key: str | None = os.getenv("DOUBAO_API_KEY")

    def api_key_for(self, provider: str) -> str | None:
        if provider == "deepseek":
            return self.deepseek_api_key
        if provider == "doubao":
            return self.doubao_api_key
        return None


settings = Settings()
