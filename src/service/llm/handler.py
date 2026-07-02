"""OpenAI-compatible chat completion handler with streaming and tool-call accumulation.

The service targets DeepSeek, which exposes the OpenAI Chat Completions API
rather than the Responses API. `Handler` drives the stream and accumulates
partial tool-call deltas into complete calls. It does not own the chat
history — the caller (typically `AgentLoop`) keeps the session and passes
the current message list to `stream()` for each turn.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterable
from typing import Any, cast

from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletionChunk,
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)


class ToolCallAccumulator:
    """Accumulate chat-completion tool-call deltas into complete calls.

    Chat completions stream tool calls as a sequence of `ChoiceDeltaToolCall`
    fragments indexed by `index`. Each fragment may carry `id`, `function.name`,
    and/or `function.arguments`. This class reconstructs the full call.
    """

    def __init__(self) -> None:
        self._calls: dict[int, dict[str, Any]] = {}

    def apply(self, delta: ChatCompletionChunk) -> None:
        """Apply one chunk's tool-call deltas to the accumulator."""
        choice = delta.choices[0] if delta.choices else None
        if choice is None:
            return
        for tc in choice.delta.tool_calls or []:
            call = self._calls.setdefault(
                tc.index,
                {"id": None, "name": None, "arguments": ""},
            )
            if tc.id is not None:
                call["id"] = tc.id
            if tc.function is not None:
                if tc.function.name is not None:
                    call["name"] = tc.function.name
                if tc.function.arguments is not None:
                    call["arguments"] += tc.function.arguments

    def finalize_all(self) -> list[dict[str, Any]]:
        """Return complete tool calls sorted by index."""
        return [self._calls[i] for i in sorted(self._calls)]


class Handler:
    """Thin async wrapper around the OpenAI chat-completions streaming endpoint."""

    def __init__(
        self,
        api_key: str,
        tools: Iterable[ChatCompletionToolParam],
        model: str,
        *,
        base_url: str = "https://api.deepseek.com",
    ) -> None:
        self._api_key = api_key
        self._tools = list(tools)
        self._model = model
        self._base_url = base_url
        # Snapshot of the assistant message produced by the most recent turn.
        self._last_assistant_message: dict[str, Any] | None = None

    @property
    def last_assistant_message(self) -> dict[str, Any] | None:
        """The full assistant message from the latest streamed turn."""
        return self._last_assistant_message

    async def stream(
        self,
        messages: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[ChatCompletionChunk]:
        """Yield every chunk from the chat-completions stream.

        The caller is responsible for maintaining the message history. After
        the stream ends, the complete assistant message (text + any tool
        calls) is exposed via `last_assistant_message` so the caller can
        append it to its own session.

        For DeepSeek models, reasoning_effort and extra_body are added to
        enable thinking/reasoning mode.
        """
        client = AsyncOpenAI(
            api_key=self._api_key,
            base_url=self._base_url,
        )
        request: dict[str, Any] = {
            "model": self._model,
            "messages": cast(
                Iterable[ChatCompletionMessageParam],
                messages,
            ),
            "stream": True,
            "reasoning_effort": "high",
            "extra_body": {"thinking": {"type": "enabled"}},
        }
        if self._tools:
            request["tools"] = self._tools
        stream = await client.chat.completions.create(**request)

        accumulator = ToolCallAccumulator()
        text_parts: list[str] = []

        async for chunk in stream:
            accumulator.apply(chunk)
            choice = chunk.choices[0] if chunk.choices else None
            if choice is not None and choice.delta.content:
                text_parts.append(choice.delta.content)
            yield chunk

        tool_calls = accumulator.finalize_all()
        message: dict[str, Any] = {
            "role": "assistant",
            "content": "".join(text_parts),
        }
        if tool_calls:
            message["tool_calls"] = [
                {
                    "id": call["id"] or f"call_{i}",
                    "type": "function",
                    "function": {
                        "name": call["name"] or "",
                        "arguments": call["arguments"],
                    },
                }
                for i, call in enumerate(tool_calls)
            ]

        self._last_assistant_message = message
