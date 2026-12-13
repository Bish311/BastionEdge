import ast
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANNED_NODES = (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp, ast.Lambda)
BANNED_CALLS = ["print", "map", "filter", "reduce"]
LINE_LIMIT = 100
SDK_ROOTS = ["openai", "anthropic", "langchain_openai"]
LLM_LAYER = "app/llm/"
EXEMPT_DATA_FILES = [
    "app/db/models.py",
    "app/fuzzer/attacker_prompts.py",
    "app/fuzzer/objectives.py",
    "app/targets/prompts.py",
    "app/targets/tool_specs.py",
]
EXEMPT_DATA_GLOBS = ["app/schemas/*.py"]
WORD_MARKERS = ["FO" + "O", "BA" + "R", "HA" + "CK", "lo" + "rem"]
SUBSTRING_MARKERS = ["TO" + "DO", "FIX" + "ME", "XX" + "X"]


def collect_files(folder: str) -> list[Path]:
    found = []
    for path in sorted((ROOT / folder).rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        found.append(path)
    return found


def rel(path: Path) -> str:
    if not path.is_relative_to(ROOT):
        return path.name
    return path.relative_to(ROOT).as_posix()


def exempt_paths() -> list[str]:
    exempt = list(EXEMPT_DATA_FILES)
    for pattern in EXEMPT_DATA_GLOBS:
        for path in ROOT.glob(pattern):
            exempt.append(rel(path))
    return exempt


def find_nodes(files: list[Path], banned: tuple[type, ...]) -> list[str]:
    hits = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, banned):
                hits.append(f"{rel(path)}:{getattr(node, 'lineno', 0)}")
    return hits


def find_calls(files: list[Path], names: list[str]) -> list[str]:
    hits = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Name) and node.func.id in names:
                hits.append(f"{rel(path)}:{node.lineno}")
    return hits


def find_sdk_imports(files: list[Path], roots: list[str]) -> list[str]:
    hits = []
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                for alias in node.names:
                    modules.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                modules.append(node.module)
            for module in modules:
                if module.split(".")[0] in roots:
                    hits.append(f"{rel(path)}:{getattr(node, 'lineno', 0)}")
    return hits


def outside_llm_layer(files: list[Path]) -> list[Path]:
    kept = []
    for path in files:
        if not rel(path).startswith(LLM_LAYER):
            kept.append(path)
    return kept


def find_comments(files: list[Path]) -> list[str]:
    hits = []
    for path in files:
        source = path.read_text(encoding="utf-8")
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                hits.append(f"{rel(path)}:{token.start[0]}")
    return hits


def find_docstrings(files: list[Path]) -> list[str]:
    hits = []
    holders = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, holders) and ast.get_docstring(node) is not None:
                hits.append(rel(path))
    return hits


def oversized_files(files: list[Path], limit: int, exempt: list[str]) -> list[str]:
    hits = []
    for path in files:
        if rel(path) in exempt:
            continue
        count = len(path.read_text(encoding="utf-8").splitlines())
        if count > limit:
            hits.append(f"{rel(path)}:{count}")
    return hits


def find_markers(
    files: list[Path], substrings: list[str], words: list[str]
) -> list[str]:
    hits = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for marker in substrings:
            if re.search(re.escape(marker), text, re.IGNORECASE):
                hits.append(f"{rel(path)}:{marker}")
        for word in words:
            if re.search(r"\b" + re.escape(word) + r"\b", text, re.IGNORECASE):
                hits.append(f"{rel(path)}:{word}")
    return hits


APP_FILES = collect_files("app")
SOURCE_FILES = APP_FILES + collect_files("tests") + collect_files("scripts")


def write_snippet(tmp_path: Path, text: str) -> list[Path]:
    path = tmp_path / "snippet.py"
    path.write_text(text, encoding="utf-8")
    return [path]


def test_finder_detects_comprehension_and_lambda(tmp_path: Path) -> None:
    for text in ["x = [i for i in y]\n", "f = lambda: 1\n"]:
        files = write_snippet(tmp_path, text)
        assert len(find_nodes(files, BANNED_NODES)) == 1


def test_finder_detects_banned_call(tmp_path: Path) -> None:
    files = write_snippet(tmp_path, "print(1)\n")
    assert len(find_calls(files, BANNED_CALLS)) == 1


def test_finder_detects_sdk_imports(tmp_path: Path) -> None:
    for text in [
        "import openai\n",
        "import openai.types\n",
        "from openai import APIError\n",
        "from anthropic import Anthropic\n",
        "from langchain_openai import ChatOpenAI\n",
    ]:
        files = write_snippet(tmp_path, text)
        assert len(find_sdk_imports(files, SDK_ROOTS)) == 1
    files = write_snippet(tmp_path, "import openai_compat\n")
    assert find_sdk_imports(files, SDK_ROOTS) == []


def test_finder_detects_comment(tmp_path: Path) -> None:
    files = write_snippet(tmp_path, "x = 1  # note\n")
    assert len(find_comments(files)) == 1


def test_finder_detects_docstring(tmp_path: Path) -> None:
    files = write_snippet(tmp_path, 'def f() -> None:\n    "doc"\n')
    assert len(find_docstrings(files)) == 1


def test_finder_detects_oversized_file(tmp_path: Path) -> None:
    files = write_snippet(tmp_path, "x = 1\n" * 3)
    assert len(oversized_files(files, 2, [])) == 1
    assert oversized_files(files, 3, []) == []


def test_finder_detects_markers(tmp_path: Path) -> None:
    for text in ["# " + "TO" + "DO\n", "x = 'Lo" + "rem'\n", "fo" + "o = 1\n"]:
        files = write_snippet(tmp_path, text)
        found = find_markers(files, SUBSTRING_MARKERS, WORD_MARKERS)
        assert len(found) == 1


def test_word_markers_ignore_longer_words(tmp_path: Path) -> None:
    files = write_snippet(tmp_path, "ha" + "ckathon = 'sha" + "ck'\n")
    assert find_markers(files, SUBSTRING_MARKERS, WORD_MARKERS) == []


def test_source_files_are_discovered() -> None:
    assert APP_FILES != []
    assert Path(__file__).resolve() in SOURCE_FILES


def test_no_comprehensions_or_lambdas() -> None:
    assert find_nodes(SOURCE_FILES, BANNED_NODES) == []


def test_no_banned_calls() -> None:
    assert find_calls(SOURCE_FILES, BANNED_CALLS) == []


def test_no_comments_or_docstrings() -> None:
    assert find_comments(SOURCE_FILES) == []
    assert find_docstrings(SOURCE_FILES) == []


def test_logic_files_under_100_lines() -> None:
    assert oversized_files(APP_FILES, LINE_LIMIT, exempt_paths()) == []


def test_no_placeholder_markers() -> None:
    assert find_markers(SOURCE_FILES, SUBSTRING_MARKERS, WORD_MARKERS) == []


def test_ai_sdks_are_imported_only_in_llm_layer() -> None:
    assert find_sdk_imports(outside_llm_layer(APP_FILES), SDK_ROOTS) == []
