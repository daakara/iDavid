import asyncio
from typing import Any, List

from backend.agents.base_worker import BaseWorker
from backend.core.config import settings
from backend.core.logging import get_logger
from backend.models.agent_context import AgentRunContext, WorkerInput, WorkerOutput

logger = get_logger(__name__)

class OrchestratorAgent:
    """
    Expert panel orchestrator. Fans out to workers, merges results.
    Refactored to be a generic worker runner.
    """

    async def run_parallel(
        self,
        workers: List[BaseWorker],
        inputs: List[Any],
        context: AgentRunContext
    ) -> List[WorkerOutput]:
        """
        Runs a list of workers in parallel with a concurrency limit.
        """
        semaphore = asyncio.Semaphore(settings.agent_concurrency_limit)

        async def run_with_semaphore(worker: BaseWorker, worker_input: Any):
            async with semaphore:
                try:
                    return await worker.run(WorkerInput(context=context, params=worker_input))
                except Exception as e:
                    logger.error(f"Worker {worker.__class__.__name__} failed: {e}")
                    return WorkerOutput(error=str(e))

        tasks = [run_with_semaphore(w, i) for w, i in zip(workers, inputs)]
        return await asyncio.gather(*tasks)
