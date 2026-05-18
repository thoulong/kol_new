import asyncio
from collections.abc import Callable
from typing import Any, TypeVar

from app.adapters.factory import create_llm_adapter
from app.adapters.openai_compatible import LlmProviderError
from app.schemas import ModelConfig
from app.services.exceptions import WorkflowBusyError, WorkflowProviderError
from app.settings import settings


T = TypeVar("T")


class WorkflowService:
    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_workflows)
        self.max_concurrent_workflows = settings.max_concurrent_workflows
        self.queue_timeout_seconds = settings.queue_timeout_seconds

    async def create_storyboard(self, video_script: str, model_config: ModelConfig | None = None) -> dict[str, Any]:
        return await self._run_with_limit(self._create_storyboard_sync, video_script, model_config)

    async def create_voice_tags(self, script_with_dialogue: str, model_config: ModelConfig | None = None) -> str:
        return await self._run_with_limit(self._create_voice_tags_sync, script_with_dialogue, model_config)

    async def _run_with_limit(self, func: Callable[..., T], *args: Any) -> T:
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=self.queue_timeout_seconds)
        except TimeoutError as exc:
            raise WorkflowBusyError("workflow service is busy") from exc

        try:
            return await asyncio.to_thread(func, *args)
        finally:
            self._semaphore.release()

    def _create_storyboard_sync(self, video_script: str, model_config: ModelConfig | None = None) -> dict[str, Any]:
        try:
            return create_llm_adapter(model_config).generate_storyboard(video_script)
        except (LlmProviderError, ValueError) as exc:
            raise WorkflowProviderError(str(exc)) from exc

    def _create_voice_tags_sync(self, script_with_dialogue: str, model_config: ModelConfig | None = None) -> str:
        try:
            return create_llm_adapter(model_config).generate_voice_tags(script_with_dialogue)
        except (LlmProviderError, ValueError) as exc:
            raise WorkflowProviderError(str(exc)) from exc
