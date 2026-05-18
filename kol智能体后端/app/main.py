from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.schemas import StoryboardRequest, VoiceTagsRequest
from app.services.exceptions import WorkflowBusyError, WorkflowProviderError
from app.services.workflow_service import WorkflowService

app = FastAPI(
    title="KOL 智能体后端",
    description="分镜大师与动作指导大师工作流 HTTP 服务",
    version="0.1.0",
)

workflow_service = WorkflowService()


@app.get("/health")
def health() -> dict[str, str | int | float]:
    return {
        "status": "ok",
        "max_concurrent_workflows": workflow_service.max_concurrent_workflows,
        "queue_timeout_seconds": workflow_service.queue_timeout_seconds,
    }


@app.get("/api/models")
def list_models() -> dict:
    return {
        "default_provider": "deepseek",
        "providers": {
            "deepseek": {
                "default_base_url": "https://api.deepseek.com",
                "default_model": "deepseek-chat",
                "api_key_sources": ["request.model_config.api_key", "DEEPSEEK_API_KEY"],
            },
            "doubao": {
                "default_base_url": "https://ark.cn-beijing.volces.com/api/v3",
                "default_model": "doubao-seed-1-6-250615",
                "api_key_sources": ["request.model_config.api_key", "DOUBAO_API_KEY"],
            },
        },
    }


@app.exception_handler(WorkflowBusyError)
async def workflow_busy_handler(_: Request, exc: WorkflowBusyError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(WorkflowProviderError)
async def workflow_provider_handler(_: Request, exc: WorkflowProviderError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.post("/api/workflows/storyboard")
async def create_storyboard(request: StoryboardRequest) -> dict:
    return await workflow_service.create_storyboard(request.video_script, request.model_options)


@app.post("/api/workflows/voice-tags")
async def create_voice_tags(request: VoiceTagsRequest) -> dict[str, str]:
    return {"voice_tagged_script": await workflow_service.create_voice_tags(request.script_with_dialogue, request.model_options)}
