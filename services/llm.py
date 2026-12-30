from __future__ import annotations

from groq import APIError, RateLimitError
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from config import Settings


def create_chat_model(settings: Settings) -> ChatGroq:
    if not settings.groq_api_key:
        raise RuntimeError(
            "Add your Groq API key to the GROQ_API_KEY setting in .env to use AI features."
        )
    return ChatGroq(
        model=settings.groq_model,
        temperature=0.2,
        api_key=settings.groq_api_key,
    )


def invoke_text(
    model: ChatGroq, system_prompt: str, user_prompt: str
) -> str:
    return invoke_messages(
        model,
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ],
    )


def invoke_messages(
    model: ChatGroq, messages: list[BaseMessage]
) -> str:
    try:
        response = model.invoke(messages)
    except RateLimitError as exc:
        raise RuntimeError(
            "Groq rate limit exceeded for the configured model. Check your Groq "
            "console quota or billing, or try again when capacity is available."
        ) from exc
    except APIError as exc:
        raise RuntimeError(f"Groq could not generate a response: {exc}") from exc
    content = response.content
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("The AI returned an empty response. Please try again.")
    return content.strip()

