"""Replay isolated Tag operations for the unchanged BeautifulSoup Oracle."""
import contextlib
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType

TASK_ID = "beautifulsoup4-task-037"
FUNCTION = "rename_tag_preserving_contents"
COUNT = 15
CANDIDATE = Path("/submission/agent_output.py")
ENVELOPE = Path("/observations/envelope.json")
CASES = (
    ('<div>content</div>', 'div', 'span'),
    ('<p>Hello World</p>', 'p', 'div'),
    ('<div><span>inner</span> text</div>', 'div', 'section'),
    ('<ul><li>one</li><li>two</li><li>three</li></ul>', 'ul', 'ol'),
    ('<div id="test">content</div>', 'div', 'span'),
    ('<a href="url" class="link" target="_blank">Click</a>', 'a', 'button'),
    ('<h1>Title</h1>', 'h1', 'h2'),
    ('<div></div>', 'div', 'span'),
    ('<p>plain text</p>', 'p', 'div'),
    ('<div class="container"><h1>Title</h1><p>Paragraph <b>bold</b> text</p></div>', 'div', 'article'),
    ('<div><p id="first">First</p><p id="target">Target</p><p id="last">Last</p></div>', '#target', 'div'),
    ('<b id="test">content</b>', 'b', 'strong'),
    ('<div><span class="test">nested <b>content</b></span></div>', 'span', 'p'),
)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def key_for(tag, new_name):
    parent = tag.parent
    return json.dumps([str(parent), next(i for i, child in enumerate(parent.contents) if child is tag), new_name])


def observe():
    from bs4 import BeautifulSoup, Tag

    data = {"candidate_sha256": digest(CANDIDATE), "present": False, "callable": False, "cases": {}}
    try:
        with contextlib.redirect_stdout(sys.stderr):
            spec = importlib.util.spec_from_file_location("agent_output", CANDIDATE)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            function = getattr(module, FUNCTION, None)
            data.update(present=hasattr(module, FUNCTION), callable=callable(function))
            if callable(function):
                for html, selector, name in CASES:
                    tree = BeautifulSoup(html, "html.parser")
                    tag = tree.select_one(selector)
                    parent = tag.parent
                    key = key_for(tag, name)
                    try:
                        value = function(tag, name)
                        data["cases"][key] = {
                            "same": value is tag,
                            "return_markup": str(value) if isinstance(value, Tag) else None,
                            "children": [{"same": entry is value, "markup": str(entry), "tag": isinstance(entry, Tag)}
                                          for entry in parent.contents],
                        }
                    except Exception as error:
                        data["cases"][key] = {"error": type(error).__name__}
    except Exception as error:
        data["error"] = type(error).__name__
    print(json.dumps(data, allow_nan=False))


def pytest_configure(config):
    from bs4 import BeautifulSoup
    envelope = json.loads(ENVELOPE.read_bytes())
    state = envelope["observation"]
    assert state["candidate_sha256"] == digest(CANDIDATE)
    assert envelope["oracle_sha256"] == digest(Path("/oracle/eval.py"))

    def element(markup):
        return BeautifulSoup(markup, "html.parser").find()

    def replay(tag, new_name):
        op = state["cases"][key_for(tag, new_name)]
        if "error" in op:
            raise RuntimeError("Isolated Tag operation failed")
        original_parent = tag.parent
        value = element(op["return_markup"]) if op["return_markup"] is not None else None
        if op["same"]:
            tag.name, tag.attrs = value.name, dict(value.attrs)
            tag.clear()
            for child in list(value.contents):
                tag.append(child.extract())
            value = tag
        for child in list(original_parent.contents):
            child.extract()
        for child in op["children"]:
            content = value if child["same"] and value is not None else (
                element(child["markup"]) if child["tag"] else child["markup"])
            original_parent.append(content)
        return value

    module = ModuleType("agent_output")
    module.__file__ = str(CANDIDATE)
    if state["present"]:
        setattr(module, FUNCTION, replay if state["callable"] else None)
    sys.modules[module.__name__] = module


def pytest_collection_modifyitems(items):
    assert len(items) == COUNT and all(Path(item.module.__file__).resolve() == Path("/oracle/eval.py") for item in items)


def pytest_sessionfinish(session, exitstatus):
    envelope = json.loads(ENVELOPE.read_bytes())
    proxy = sys.modules.get("agent_output")
    imported = any(getattr(module, "__file__", None) == str(CANDIDATE) and module is not proxy
                   for module in tuple(sys.modules.values()))
    Path("/results/bridge.json").write_text(json.dumps({"candidate_code_imported": imported,
        "candidate_sha256": envelope["observation"]["candidate_sha256"], "oracle_sha256": envelope["oracle_sha256"],
        "test_count": len(session.items)}))
    if imported:
        session.exitstatus = 4


if __name__ == "__main__":
    observe()
