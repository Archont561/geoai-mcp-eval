"""Provider responses preserve canonical tool-call values across SDK formats."""

import json

from hypothesis import given
from hypothesis import strategies as st

from experiment.adapters.providers._ollama_chat import normalize_ollama_chat_response
from experiment.adapters.providers.openrouter import normalize_openrouter_chat_result


@given(
    name=st.text(alphabet="abcxyz", min_size=1, max_size=8),
    arguments=st.dictionaries(st.text(alphabet="abc", min_size=1, max_size=5), st.integers()),
    call_id=st.one_of(st.none(), st.text(alphabet="xyz123", min_size=1, max_size=8)),
)
def test_tool_call_normalization_preserves_canonical_data(
    name: str, arguments: dict[str, int], call_id: str | None
) -> None:
    call = {"id": call_id, "function": {"name": name, "arguments": arguments}}
    message = {"role": "assistant", "content": None, "tool_calls": [call]}
    ollama = normalize_ollama_chat_response({"message": message})
    openrouter = normalize_openrouter_chat_result({"choices": [{"message": message}]})
    expected = {
        "id": call_id or f"call_1_{name}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments, sort_keys=True)},
    }
    assert ollama["choices"][0]["message"]["tool_calls"] == [expected]
    assert openrouter["choices"][0]["message"]["tool_calls"] == [expected]


@given(arguments=st.text(max_size=30))
def test_tool_call_string_arguments_are_not_reencoded(arguments: str) -> None:
    message = {"tool_calls": [{"function": {"name": "test", "arguments": arguments}}]}
    responses = (
        normalize_ollama_chat_response({"message": message}),
        normalize_openrouter_chat_result({"choices": [{"message": message}]}),
    )
    for response in responses:
        call = response["choices"][0]["message"]["tool_calls"][0]
        assert call["function"]["arguments"] == arguments


@given(ollama=st.booleans())
def test_provider_sdk_conversion_keeps_its_own_dump_policy(ollama: bool) -> None:
    class SDKResponse:
        def __init__(self, payload: dict) -> None:
            self.payload = payload
            self.calls: list[dict] = []

        def model_dump(self, **kwargs: object) -> dict:
            self.calls.append(kwargs)
            return self.payload

    message = {"tool_calls": [{"function": {"name": "test", "arguments": {"x": 1}}}]}
    response = SDKResponse({"message": message} if ollama else {"choices": [{"message": message}]})
    normalized = (
        normalize_ollama_chat_response(response)
        if ollama
        else normalize_openrouter_chat_result(response)
    )
    assert normalized["choices"][0]["message"]["tool_calls"][0]["function"]["name"] == "test"
    expected = {"mode": "json"} if ollama else {"mode": "json", "exclude_none": True}
    assert response.calls == [expected]
