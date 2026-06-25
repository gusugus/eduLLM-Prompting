from src.config.settings import get_settings
from src.services.llm import llamacpp_client, external_client
from src.services.llm import response_parser, external_parser

settings = get_settings()


def get_completion_response(prompt: str, options: dict = None):
    if settings.EXTERNAL_FLAG_LLM:
        return external_client.get_external_completion_response(prompt, options)
    return llamacpp_client.get_completion_response(prompt, options)


def get_chat_completion_response(messages: list, options: dict = None):
    if settings.EXTERNAL_FLAG_LLM:
        return external_client.get_external_chat_completion_response(messages, options)
    return llamacpp_client.get_chat_completion_response(messages, options)


def parse_line(raw_line: str):
    if settings.EXTERNAL_FLAG_LLM:
        return external_parser.parse_external_line(raw_line)
    return response_parser.parse_llamacpp_line(raw_line)
