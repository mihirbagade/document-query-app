"""The one place that talks to Claude: credentials, timeouts, retries and usage logging."""

import logging
from functools import lru_cache

import anthropic

from app.config import get_settings
from app.exceptions import AIRequestFailed, AIUnavailable
from app.services.usage import current_user_id, record_usage

logger = logging.getLogger(__name__)

# On a policy refusal, the API retries the same request on a suitable fallback model.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

NOT_CONFIGURED = (
    "AI answers are not set up. Run `ant auth login` or set ANTHROPIC_API_KEY in backend/.env, "
    "then restart the API."
)


@lru_cache
def get_client() -> anthropic.AsyncAnthropic:
    settings = get_settings()
    try:
        # With no key in settings, the SDK looks for ANTHROPIC_API_KEY or an `ant` profile.
        return anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key or None,
            timeout=settings.llm_timeout_seconds,
            max_retries=2,
        )
    except anthropic.AnthropicError as exc:
        raise AIUnavailable(NOT_CONFIGURED) from exc


async def create_message(
    *,
    system: str,
    messages: list[dict],
    effort: str = "medium",
    output_schema: dict | None = None,
    **options,
):
    """Send one request and return the response. Raises AppErrors the API can show.

    With `output_schema`, the reply is guaranteed to be JSON matching that schema.
    """
    settings = get_settings()
    client = get_client()
    output_config: dict = {"effort": effort}
    if output_schema is not None:
        output_config["format"] = {"type": "json_schema", "schema": output_schema}
    try:
        response = await client.beta.messages.create(
            model=settings.anthropic_model,
            max_tokens=16000,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            output_config=output_config,
            system=system,
            messages=messages,
            **options,
        )
    except anthropic.AuthenticationError as exc:
        raise AIUnavailable(NOT_CONFIGURED) from exc
    except TypeError as exc:
        # The SDK raises this at request time when it finds no credentials at all.
        if "authentication" not in str(exc):
            raise
        raise AIUnavailable(NOT_CONFIGURED) from exc
    except anthropic.RateLimitError as exc:
        raise AIUnavailable("The AI service is busy. Try again in a minute.") from exc
    except anthropic.APITimeoutError as exc:
        raise AIRequestFailed("The AI service took too long to answer. Try again.") from exc
    except anthropic.APIConnectionError as exc:
        raise AIRequestFailed("Could not reach the AI service. Check the connection.") from exc
    except anthropic.APIStatusError as exc:
        logger.error("Claude API error %s (request %s): %s", exc.status_code, exc.request_id, exc.message)
        raise AIRequestFailed("The AI service returned an error. Try again later.") from exc

    usage = response.usage
    logger.info(
        "Claude %s: %s input, %s output tokens, stop=%s, request=%s",
        response.model,
        usage.input_tokens,
        usage.output_tokens,
        response.stop_reason,
        response._request_id,
    )

    if (owner_id := current_user_id.get()) is not None:
        try:
            await record_usage(owner_id, usage_of(response))
        except Exception:
            # Failing to count must not lose an answer that was already paid for.
            logger.exception("Could not record AI usage for user %s", owner_id)
    return response


def usage_of(response) -> dict:
    server_tools = getattr(response.usage, "server_tool_use", None)
    return {
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "web_searches": getattr(server_tools, "web_search_requests", 0) or 0,
    }


def text_of(response) -> str:
    return "".join(block.text for block in response.content if block.type == "text")
