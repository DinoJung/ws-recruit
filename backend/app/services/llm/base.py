import logging
from abc import ABC, abstractmethod

from pydantic import BaseModel

logger = logging.getLogger(__name__)

class PipelineError(Exception):
    def __init__(self, stage: str, message: str, cause: Exception | None = None) -> None:
        self.stage = stage
        self.cause = cause
        super().__init__(f"[{stage}] {message}")


class BasePipelineStage[TInput: BaseModel, TOutput: BaseModel](ABC):
    def __init__(self, stage_name: str) -> None:
        self.stage_name = stage_name
        self.logger = logging.getLogger(f"{__name__}.{stage_name}")

    async def execute(self, input_data: TInput) -> TOutput:
        self.logger.info("Starting stage: %s", self.stage_name)
        try:
            result = await self._run(input_data)
            self.logger.info("Completed stage: %s", self.stage_name)
            return result
        except PipelineError:
            raise
        except Exception as error:
            self.logger.error("Stage %s failed: %s", self.stage_name, error)
            raise PipelineError(
                stage=self.stage_name,
                message=str(error),
                cause=error,
            ) from error

    @abstractmethod
    async def _run(self, input_data: TInput) -> TOutput:
        ...

    def _build_system_prompt(self, base_prompt: str, forbidden_phrases: list[str]) -> str:
        if not forbidden_phrases:
            return base_prompt

        phrases_str = "\n".join(f"- {phrase}" for phrase in forbidden_phrases)
        return (
            f"{base_prompt}\n\n"
            f"[절대 사용 금지 표현]\n{phrases_str}\n"
            "위 표현들은 어떤 경우에도 사용하지 마세요."
        )
