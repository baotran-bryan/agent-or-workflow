from .agent_loop import AgentLoopDesign
from .base import Design
from .single_llm import SingleLLMDesign
from .workflow import WorkflowDesign

DESIGNS: dict[str, type[Design]] = {
    "single_llm": SingleLLMDesign,
    "workflow": WorkflowDesign,
    "agent_loop": AgentLoopDesign,
}

__all__ = ["Design", "DESIGNS", "SingleLLMDesign", "WorkflowDesign", "AgentLoopDesign"]
