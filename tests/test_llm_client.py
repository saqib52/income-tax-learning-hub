"""Unit tests for GeminiJSONClient JSON cleanup and extraction."""

from tax_lab.learning.llm_client import extract_json_payload


def test_extract_json_strips_fences_and_trailing_commas():
    raw = 'Here is the JSON:\n```json\n{"a": 1, "b": [2, 3,],}\n```\nDone.'
    data = extract_json_payload(raw)
    assert data == {"a": 1, "b": [2, 3]}
