class PromptingError(Exception):
    pass


class LLMConnectionError(PromptingError):
    pass


class LLMResponseError(PromptingError):
    pass


class RulesNotFoundError(PromptingError):
    pass
