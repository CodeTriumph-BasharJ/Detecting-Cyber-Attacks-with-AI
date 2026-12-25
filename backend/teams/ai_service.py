"""
Shared Query_LLM lifecycle.

Chaos (or the first query) builds and caches the LLM + detector indexes once so
subsequent queries do not rebuild the vector stores every time.
"""

from __future__ import annotations

from llm_engine.app.llm_runner import Query_LLM


class AIService:
    def __init__(self):
        self.__llm: Query_LLM | None = None

    def initialize(self, bias_proxies: list | None = None) -> Query_LLM:
        """
        Build Query_LLM and load detector indexes (set_llm).

        Call after chaos pushes new logs so indexes refresh. Safe to call again
        to rebuild.
        """
        proxies = list(bias_proxies) if bias_proxies is not None else []
        self.__llm = Query_LLM(proxies)
        self.__llm.set_llm()
        return self.__llm

    def get_llm(self, bias_proxies: list | None = None) -> Query_LLM:
        """
        Return the cached LLM, initializing lazily if needed.

        Lazy init allows POST /api/query to work when logs already exist in
        Supabase even if chaos was not run in this process.
        """
        if self.__llm is None:
            return self.initialize(bias_proxies)
        return self.__llm

    def is_initialized(self) -> bool:
        return self.__llm is not None


ai_service = AIService()
