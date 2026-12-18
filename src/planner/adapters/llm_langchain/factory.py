"""Builds the configured LangChain chat model (docs/wiki/09 § Providers)."""

from collections.abc import Iterable, Mapping
from functools import cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from planner.adapters.llm_langchain.scripted import ScriptedChatModel
from planner.application.ports import LlmNotConfigured
from planner.application.settings import Provider, ResolvedSettings, mask_key

_LANGCHAIN_PROVIDER = {
    Provider.ANTHROPIC: "anthropic",
    Provider.OPENAI: "openai",
    Provider.GOOGLE: "google_genai",
    Provider.XAI: "xai",
}


def build_chat_model(settings: ResolvedSettings, env: Mapping[str, str]) -> BaseChatModel:
    fake = env.get("PLANNER_FAKE_LLM")
    if fake:
        return _scripted(fake)
    provider, model = settings.provider.value, settings.model.value
    if provider is None or not model:
        raise LlmNotConfigured("choose an LLM provider and a model in settings")
    key = settings.api_keys[provider].value
    if provider is Provider.LOCAL:
        return ChatOpenAI(
            model=model, base_url=settings.base_url.value, api_key=key or "not-needed"
        )
    if not key:
        raise LlmNotConfigured(f"no API key configured for {provider.value}")
    return init_chat_model(model, model_provider=_LANGCHAIN_PROVIDER[provider], api_key=key)


@cache
def _scripted(path: str) -> ScriptedChatModel:
    """One model per script for the whole process, so a script spans several requests (e2e)."""
    return ScriptedChatModel.from_file(path)


def scrub(text: str, keys: Iterable[str | None]) -> str:
    """Replace every known API key in `text` with its masked form (N13)."""
    for key in keys:
        if key:
            text = text.replace(key, mask_key(key) or "…")
    return text
