from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TutorAskRequest:
    sessionId: str
    message: str
    history: list = field(default_factory=list)
    preguntas: Optional[list] = None
    materia: Optional[str] = None


@dataclass
class FailedQuestion:
    question: str
    answers: list
    correctAnswer: list
    playerAnswer: str
    studentAnswer: Optional[str] = None


@dataclass
class StreamChunk:
    content: str
    thought: Optional[str] = None
    stats: Optional[dict] = None
    stop: bool = False


@dataclass
class LLMStats:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
