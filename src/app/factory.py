"""Builds the agent from its parts. Shared by the API and the CLI."""
from dialogue.orchestrator import Agent
from memory.store import MemoryStore
from nlu.extractor import Extractor
from nlu.llm_client import LLMClient
from tools.registry import ToolRegistry
from tools.selector import ToolSelector


def build_agent() -> Agent:
    llm = LLMClient()
    return Agent(MemoryStore(), Extractor(llm), ToolRegistry(), ToolSelector(llm))
