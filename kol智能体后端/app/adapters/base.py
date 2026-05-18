from typing import Any, Protocol


class LlmAdapter(Protocol):
    def generate_storyboard(self, video_script: str) -> dict[str, Any]:
        ...

    def generate_voice_tags(self, script_with_dialogue: str) -> str:
        ...
