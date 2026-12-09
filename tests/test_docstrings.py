"""Tests that all Python code examples in docstrings execute without error and produce the expected output.

This test module scans docstrings for Markdown fenced code blocks and executes
Python examples. If an example is followed by a fenced non-Python block
(`text`, `txt`, empty language, or `none`), that block is treated as the expected
stdout and is compared against captured output.

Notes:
    - Code blocks are expected to be fenced with triple backticks.
    - Python blocks use language tags `python` or `py`.
    - Expected output blocks use language tags `text`, `txt`, `none`, or empty.
    - Each Python example runs in a fresh namespace to keep examples independent.
"""

from __future__ import annotations

import functools
import inspect
import re
from collections.abc import Iterator
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from typing import Any

import pytest

import bitbully_databases as bbd
from bitbully_databases import BitBullyDatabases

# ---------- Block parsing ----------

FENCE_RE = re.compile(
    r"""(?mx)                # m: ^/$ are per-line, x: allow comments/spaces
    ^[ \t]*```[ \t]*         # opening fence with optional indentation
    (?P<lang>[A-Za-z0-9_-]*) # optional language (can be empty)
    [ \t]*\r?\n              # end of the opening fence line
    (?P<body>.*?)            # fenced body (non-greedy)
    \r?\n[ \t]*```[ \t]*$    # closing fence with optional indentation
    """,
    re.DOTALL,
)


def _dedent_block(src: str) -> str:
    """Dedent a fenced block body while preserving relative indentation.

    This function is stricter than `textwrap.dedent` for doctest-style snippets:
    it expands tabs, trims leading/trailing blank lines, computes the minimum
    indentation across *non-empty* lines, and removes exactly that indentation.

    Args:
        src (str): Raw fenced code block body.

    Returns:
        str: Dedented code block body. If the body is empty (after trimming),
            returns an empty string.
    """
    src = src.expandtabs(4)
    lines = src.splitlines()

    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()

    if not lines:
        return ""

    indents = [len(line) - len(line.lstrip(" ")) for line in lines if line.strip()]
    min_indent = min(indents) if indents else 0
    return "\n".join(line[min_indent:] for line in lines)


def iter_fenced_blocks(doc: str | None) -> list[tuple[str, str]]:
    """Extract fenced code blocks from a Markdown-style docstring.

    Args:
        doc (str | None): Docstring text containing fenced code blocks.

    Returns:
        list[tuple[str, str]]: A list of `(language, body)` tuples where:
            - `language` is lowercased (may be empty).
            - `body` is dedented and trimmed appropriately for execution/comparison.
    """
    if not doc:
        return []

    blocks: list[tuple[str, str]] = []
    for m in FENCE_RE.finditer(doc):
        lang = (m.group("lang") or "").strip().lower()
        raw = m.group("body")
        body = _dedent_block(raw)
        blocks.append((lang, body))
    return blocks


def pair_python_with_expected(blocks: list[tuple[str, str]]) -> list[tuple[str, str | None]]:
    """Pair Python code blocks with an optional following expected-output block.

    A Python block (`python` or `py`) is paired with the next block if that next
    block is a non-Python output block (language in `{"", "text", "txt", "none"}`).
    The paired non-Python block is treated as expected stdout.

    Args:
        blocks (list[tuple[str, str]]): Sequence of `(language, body)` blocks.

    Returns:
        list[tuple[str, str | None]]: List of `(python_code, expected_stdout)` pairs.
            `expected_stdout` is `None` if no matching output block follows.
    """
    pairs: list[tuple[str, str | None]] = []
    i = 0
    while i < len(blocks):
        lang, body = blocks[i]
        if lang in {"python", "py"}:
            expected: str | None = None
            if i + 1 < len(blocks) and blocks[i + 1][0] in {"", "text", "txt", "none"}:
                expected = blocks[i + 1][1]
                i += 1  # consume expected
            pairs.append((body, expected))
        i += 1
    return pairs


# ---------- Execution helpers ----------


def _is_expression(src: str) -> bool:
    """Return whether `src` parses as a valid Python expression.

    Args:
        src (str): Candidate source code.

    Returns:
        bool: True if `src` compiles in `eval` mode; False otherwise.
    """
    try:
        compile(src, "<expr>", "eval")
        return True
    except SyntaxError:
        return False


def exec_python_block_capture_stdout(code: str, ns: dict[str, Any]) -> tuple[str, str]:
    """Execute a Python code block and capture stdout/stderr.

    The entire block is executed as-written (preserving indentation).
    Optionally emulates REPL behavior: if the *last non-empty line* is a
    top-level (non-indented) pure expression, it is evaluated and its value is
    printed to stdout.

    This avoids breaking indented blocks (e.g., `if:` suites) by only applying
    "expression tail" handling when the last line is top-level.

    Args:
        code (str): Python source to execute.
        ns (dict[str, Any]): Namespace used for execution/evaluation.

    Returns:
        tuple[str, str]: `(stdout, stderr)` captured during execution.
    """
    lines = code.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()

    if not lines:
        return "", ""

    last_line = lines[-1]
    last_stripped = last_line.strip()

    is_top_level = last_line[: len(last_line) - len(last_line.lstrip())] == ""
    can_eval_tail = is_top_level and _is_expression(last_stripped)

    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        if can_eval_tail:
            body = "\n".join(lines[:-1])
            if body.strip():
                exec(compile(body, "<doc-python-body>", "exec"), ns, ns)

            val = eval(compile(last_stripped, "<doc-python-expr>", "eval"), ns, ns)
            if val is not None:
                print(val)
        else:
            exec(compile("\n".join(lines), "<doc-python>", "exec"), ns, ns)

    return out.getvalue(), err.getvalue()


def normalize(s: str) -> str:
    """Normalize text for robust comparisons.

    Normalization rules:
      - Strip leading/trailing whitespace from the whole string.
      - Strip leading/trailing whitespace from each line.
      - Keep line order intact.

    Args:
        s (str): Input text.

    Returns:
        str: Normalized text.
    """
    lines = [ln.strip() for ln in s.strip().splitlines()]
    return "\n".join(lines)


def public_doc_objects_of(cls: type, skip_private: bool = False) -> list[object]:
    """Return the class object and its members that have docstrings.

    This collects:
      - The class itself if it has a docstring.
      - Public members (or all members if `skip_private=False`) that have docstrings.

    Args:
        cls (type): Class to inspect.
        skip_private (bool): If True, skip members whose names start with `_`.

    Returns:
        list[object]: Objects (class and members) with docstrings.
    """
    objs: list[object] = []
    if cls.__doc__:
        objs.append(cls)

    for name, member in inspect.getmembers(cls):
        if skip_private and name.startswith("_"):
            continue
        doc = getattr(member, "__doc__", None)
        if not doc:
            continue
        objs.append(member)

    return objs


def target_id(obj: object) -> str:
    """Return a stable pytest id for a documented object.

    Args:
        obj (object): Runtime object (class/function/etc.).

    Returns:
        str: Stable identifier used by pytest parameterization.
    """
    return getattr(obj, "__qualname__", str(obj))


def get_doc(obj: object) -> str:
    """Get the docstring text of a runtime object.

    Args:
        obj (object): Runtime object.

    Returns:
        str: Docstring text (empty string if absent).
    """
    return inspect.getdoc(obj) or ""


TARGETS: list[object] = public_doc_objects_of(BitBullyDatabases)


@pytest.fixture(scope="module", autouse=True)
def _cache_database_reads() -> Iterator[None]:
    """Read each database only once for all docstring examples.

    The examples load the same databases many times, and reading them in pure
    Python takes seconds. The examples only read the loaded books, so sharing
    them between instances does not change the results.

    Yields:
        None: The cache is active while the tests of this module run.
    """
    cached_read_book = functools.cache(BitBullyDatabases._read_book)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(BitBullyDatabases, "_read_book", staticmethod(cached_read_book))
        yield


@pytest.mark.parametrize("obj", TARGETS, ids=target_id)
def test_docstring_code_examples(obj: object) -> None:
    """Execute fenced Python examples in docstrings and assert they are correct.

    For each target object's docstring:
      1) Extract fenced blocks (`iter_fenced_blocks`).
      2) Pair Python blocks with optional expected-output blocks (`pair_python_with_expected`).
      3) Execute each Python block in a fresh namespace and capture stdout/stderr.
      4) If an expected-output block exists, compare normalized stdout to it.
      5) Always assert that stderr is empty.

    Args:
        obj (object): Runtime object (class/function).
    """
    doc = get_doc(obj)
    blocks = iter_fenced_blocks(doc)
    pairs = pair_python_with_expected(blocks)

    for idx, (py_code, expected) in enumerate(pairs, start=1):
        ns: dict[str, Any] = {"bbd": bbd}

        stdout, stderr = exec_python_block_capture_stdout(py_code, ns)

        if expected is not None:
            assert normalize(stdout) == normalize(expected), (
                f"Docstring example #{idx} in {target_id(obj)} "
                f"did not match expected output.\n--- got ---\n{stdout}\n--- expected ---\n{expected}"
            )

        assert stderr == "", f"Docstring example #{idx} in {target_id(obj)} wrote to stderr:\n{stderr}"
