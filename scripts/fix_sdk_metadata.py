#!/usr/bin/env python3
"""Fix the metadata of the generated Python SDK before publishing to PyPI.

OpenAPI Generator's python generator has no additional-properties for the
author, author e-mail, description, or Python floor (see
docs/generators/python.md upstream): the templates take the author from
``info.contact`` and the description from ``info.title``/``info.description``
of the spec, and hard-code ``>=3.11``. Our spec has no contact and a demo
title, so the generated setup.py/pyproject.toml need fixing after generation.

This script rewrites only the fields listed below, fails loudly if the
generated files do not look the way it expects, and is safe to run twice
(the second run is a byte-for-byte no-op).

setup.py is edited through the AST: the exact source span of each string
constant is replaced, so a multi-line long_description (the generator puts
the HTML-rendered spec description there) is handled without line-based
deletions. pyproject.toml is edited with anchored replacements verified by
parsing the result with tomllib; tomli-w is not a project dependency, and
adding one just for this CI step is not worth it.

The generated setup.py defines PYTHON_REQUIRES but the template's setup()
call does not pass python_requires, so the constant is currently unused
(the effective floor is pyproject.toml's requires-python). It is rewritten
anyway: leaving a stale ">=3.11" in the published sdist would mislead
readers, and if a future template starts using the constant it should
already hold the right value. Its presence is also part of the expected
generated shape, so a template change there fails loudly here.

Requires Python >= 3.11 (tomllib).

Usage: python3 scripts/fix_sdk_metadata.py [sdk_dir]   (default: boaviztapi_sdk)
"""

import ast
import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None  # type: ignore[assignment]

# The metadata we publish. Change it here, not in the workflow.
AUTHOR = "Boavizta"
AUTHOR_EMAIL = "open-source@boavizta.org"
DESCRIPTION = "BoaviztAPI SDK"
LONG_DESCRIPTION = "BoaviztAPI SDK for Python applications."
REQUIRES_PYTHON = ">=3.12"


class MetadataError(RuntimeError):
    pass


def _string_constant(node: ast.expr, where: str) -> str:
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        raise MetadataError(
            f"{where}: expected a string constant, got {ast.dump(node)}"
        )
    return node.value


def _replace_spans(text: str, replacements: list[tuple[ast.expr, str]]) -> str:
    """Replace the source span of each node with repr(value), back to front
    so earlier offsets stay valid. ast col_offsets are UTF-8 byte offsets."""
    data = text.encode("utf-8")
    line_starts = [0]
    for line in data.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))

    def span(node: ast.expr) -> tuple[int, int]:
        start = line_starts[node.lineno - 1] + node.col_offset
        end = line_starts[node.end_lineno - 1] + node.end_col_offset
        return start, end

    for node, value in sorted(replacements, key=lambda r: span(r[0])[0], reverse=True):
        start, end = span(node)
        data = data[:start] + repr(value).encode("utf-8") + data[end:]
    return data.decode("utf-8")


def _reject_bom(text: str, filename: str) -> None:
    if text.startswith("\ufeff"):
        raise MetadataError(
            f"{filename}: unexpected UTF-8 BOM; "
            "the generated file should be plain UTF-8"
        )


def _bindings(tree: ast.Module, name: str) -> int:
    """Count places that bind or delete ``name`` (assignments, defs,
    imports, ``del``, ...). A ``del`` counts: the name is gone afterwards,
    so the generated shape no longer holds."""

    def binds(node: ast.AST) -> bool:
        return (
            (
                isinstance(node, ast.Name)
                and node.id == name
                and isinstance(node.ctx, (ast.Store, ast.Del))
            )
            or (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and node.name == name
            )
            or (isinstance(node, ast.arg) and node.arg == name)
            or (isinstance(node, ast.alias) and (node.asname or node.name) == name)
            or (isinstance(node, (ast.Global, ast.Nonlocal)) and name in node.names)
        )

    return sum(1 for node in ast.walk(tree) if binds(node))


def _python_requires_assign(tree: ast.Module) -> ast.Assign:
    assigns = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "PYTHON_REQUIRES"
    ]
    if len(assigns) != 1 or _bindings(tree, "PYTHON_REQUIRES") != 1:
        raise MetadataError(
            "setup.py: expected exactly one module-level PYTHON_REQUIRES "
            "assignment and no other binding of that name"
        )
    return assigns[0]


def _setup_call(tree: ast.Module) -> ast.Call:
    """The generated file imports setup from setuptools and calls it once,
    at module level. Anything else (a same-named local function, a nested
    or attribute-style call, shadowing) means the shape changed."""
    imported = [
        alias
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module == "setuptools"
        for alias in node.names
        if alias.name == "setup" and alias.asname is None
    ]
    if len(imported) != 1 or _bindings(tree, "setup") != 1:
        raise MetadataError(
            "setup.py: expected setup imported once from setuptools "
            "and not redefined or shadowed"
        )
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            (isinstance(node.func, ast.Name) and node.func.id == "setup")
            or (isinstance(node.func, ast.Attribute) and node.func.attr == "setup")
        )
    ]
    top_level = [
        node.value
        for node in tree.body
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "setup"
    ]
    if len(calls) != 1 or len(top_level) != 1:
        raise MetadataError(
            "setup.py: expected exactly one module-level setup() call, "
            f"found {len(calls)} setup-like call(s)"
        )
    if top_level[0].args:
        raise MetadataError(
            "setup.py: setup() takes positional arguments; "
            "the generated call is keyword-only"
        )
    return top_level[0]


def fix_setup_py(text: str) -> str:
    _reject_bom(text, "setup.py")
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        raise MetadataError(
            f"setup.py: cannot parse generated file: {error}"
        ) from error

    replacements: list[tuple[ast.expr, str]] = []

    python_requires = _python_requires_assign(tree)
    _string_constant(python_requires.value, "setup.py PYTHON_REQUIRES")
    replacements.append((python_requires.value, REQUIRES_PYTHON))

    setup_call = _setup_call(tree)
    if any(kw.arg is None for kw in setup_call.keywords):
        raise MetadataError("setup.py: setup() uses **kwargs, cannot verify fields")
    kw_names = [kw.arg for kw in setup_call.keywords]
    if len(kw_names) != len(set(kw_names)):
        raise MetadataError("setup.py: setup() has duplicate keyword arguments")
    kwargs = {kw.arg: kw.value for kw in setup_call.keywords}

    fields = {
        "description": DESCRIPTION,
        "long_description": LONG_DESCRIPTION,
        "author": AUTHOR,
        "author_email": AUTHOR_EMAIL,
    }
    for name, value in fields.items():
        if name not in kwargs:
            raise MetadataError(f"setup.py: setup() has no {name}= argument")
        _string_constant(kwargs[name], f"setup.py {name}")
        replacements.append((kwargs[name], value))

    if "python_requires" in kwargs:
        node = kwargs["python_requires"]
        if isinstance(node, ast.Constant):
            _string_constant(node, "setup.py python_requires")
            replacements.append((node, REQUIRES_PYTHON))
        elif not (isinstance(node, ast.Name) and node.id == "PYTHON_REQUIRES"):
            raise MetadataError(
                "setup.py: python_requires is neither PYTHON_REQUIRES nor a string"
            )

    fixed = _replace_spans(text, replacements)
    _verify_setup_py(fixed)
    return fixed


def _verify_setup_py(text: str) -> None:
    """Re-parse the rewritten setup.py and check the values actually landed
    (ast.parse alone only proves it is still valid Python)."""
    tree = ast.parse(text)
    assign = _python_requires_assign(tree)
    if _string_constant(assign.value, "verify") != REQUIRES_PYTHON:
        raise MetadataError("setup.py: PYTHON_REQUIRES was not updated")
    call = _setup_call(tree)
    kwargs = {kw.arg: kw.value for kw in call.keywords if kw.arg is not None}
    expected = {
        "description": DESCRIPTION,
        "long_description": LONG_DESCRIPTION,
        "author": AUTHOR,
        "author_email": AUTHOR_EMAIL,
    }
    for name, value in expected.items():
        node = kwargs.get(name)
        if node is None or _string_constant(node, f"verify {name}") != value:
            raise MetadataError(f"setup.py: {name} was not updated")
    node = kwargs.get("python_requires")
    if node is not None and not (
        (isinstance(node, ast.Name) and node.id == "PYTHON_REQUIRES")
        or (isinstance(node, ast.Constant) and node.value == REQUIRES_PYTHON)
    ):
        raise MetadataError("setup.py: python_requires does not match REQUIRES_PYTHON")


def _replace_once(text: str, pattern: str, replacement: str, where: str) -> str:
    """Replace exactly one match; a missing or repeated field means the
    generator output changed shape and a human should look at it."""
    new_text, count = re.subn(
        pattern, lambda _: replacement, text, flags=re.MULTILINE | re.DOTALL
    )
    if count != 1:
        raise MetadataError(
            f"{where}: expected exactly one match for {pattern!r}, found {count}"
        )
    return new_text


def fix_pyproject_toml(text: str) -> str:
    _reject_bom(text, "pyproject.toml")
    if tomllib is None:
        raise MetadataError("this script requires Python >= 3.11 (tomllib)")
    # The replacements below preserve one line-ending style; a file mixing
    # CRLF and LF (or using lone CR) is not generator output, so stop
    # rather than guess which style each touched line should get.
    without_crlf = text.replace("\r\n", "")
    if "\r" in without_crlf or ("\r\n" in text and "\n" in without_crlf):
        raise MetadataError(
            "pyproject.toml: mixed line endings; "
            "expected uniform LF or CRLF as generated"
        )
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise MetadataError(
            f"pyproject.toml: cannot parse generated file: {error}"
        ) from error

    # json.dumps is used only to escape individual string values (a JSON
    # string literal is a valid TOML basic string); the TOML structure
    # itself, including the authors array below, is written by hand.
    # Preserve the file's line-ending style on the lines we touch.
    cr = "\r" if "\r\n" in text else ""
    text = _replace_once(
        text,
        r'^description = "[^"\r\n]*"\r?$',
        f"description = {json.dumps(DESCRIPTION)}{cr}",
        "pyproject.toml description",
    )
    text = _replace_once(
        text,
        r'^requires-python = "[^"\r\n]*"\r?$',
        f"requires-python = {json.dumps(REQUIRES_PYTHON)}{cr}",
        "pyproject.toml requires-python",
    )
    # authors is a (possibly multi-line) array of inline tables in the
    # generated file; match the whole array, non-greedy to the closing ].
    text = _replace_once(
        text,
        r"^authors = \[.*?\]\r?$",
        f"authors = [{cr}\n  {{name = {json.dumps(AUTHOR)}, "
        f"email = {json.dumps(AUTHOR_EMAIL)}}},{cr}\n]{cr}",
        "pyproject.toml authors",
    )

    try:
        project = tomllib.loads(text).get("project", {})
    except tomllib.TOMLDecodeError as error:
        raise MetadataError(
            f"pyproject.toml: rewrite produced invalid TOML: {error}"
        ) from error
    expected = {
        "description": DESCRIPTION,
        "requires-python": REQUIRES_PYTHON,
        "authors": [{"name": AUTHOR, "email": AUTHOR_EMAIL}],
    }
    for key, value in expected.items():
        if project.get(key) != value:
            raise MetadataError(
                f"pyproject.toml: {key} is {project.get(key)!r}, expected {value!r}"
            )
    return text


def fix_sdk_metadata(sdk_dir: Path) -> None:
    if sys.version_info < (3, 11) or tomllib is None:
        raise MetadataError(
            "this script requires Python >= 3.11 (tomllib), "
            f"running {sys.version.split()[0]}"
        )
    if not sdk_dir.is_dir():
        raise MetadataError(f"SDK directory not found: {sdk_dir}")
    # Compute both rewrites before writing either, so a failure halfway
    # does not leave one file fixed and the other not.
    pending = []
    for filename, fixer in (
        ("setup.py", fix_setup_py),
        ("pyproject.toml", fix_pyproject_toml),
    ):
        path = sdk_dir / filename
        if not path.is_file():
            raise MetadataError(f"generated file not found: {path}")
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise MetadataError(f"cannot read {path}: {error}") from error
        pending.append((path, fixer(text)))
    for path, text in pending:
        path.write_bytes(text.encode("utf-8"))


def main(argv: list[str]) -> int:
    sdk_dir = Path(argv[1]) if len(argv) > 1 else Path("boaviztapi_sdk")
    try:
        fix_sdk_metadata(sdk_dir)
    except MetadataError as error:
        print(f"fix_sdk_metadata: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
