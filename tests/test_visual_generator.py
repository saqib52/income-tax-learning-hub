"""Unit tests for Mermaid syntax validation."""

from tax_lab.learning.visual_generator import validate_mermaid_code


def test_valid_mermaid_flowchart():
    code = 'flowchart TD\n  A["Salary (Sec. 12)"] --> B["Taxable Income"]'
    assert validate_mermaid_code(code) == []


def test_rejects_unquoted_parentheses():
    code = "flowchart TD\n  A[Salary (Sec. 12)] --> B[End]"
    errs = validate_mermaid_code(code)
    assert any("unquoted parentheses" in e for e in errs)


def test_rejects_invalid_header():
    code = "gantt\n  title Bad diagram"
    errs = validate_mermaid_code(code)
    assert any("Unsupported or missing Mermaid header" in e for e in errs)
