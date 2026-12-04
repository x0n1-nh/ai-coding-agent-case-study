"""Test metadata: id, requirement, quoted sentence of TASK.md, critical flag.

Every quote is checked against TASK.md: a test whose quote is not found there errors out.
Markdown emphasis (* and `) and whitespace runs are ignored in the comparison.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TASK_MD = os.environ.get("ACC_TASK_MD") or os.path.abspath(
    os.path.join(HERE, "..", "..", "..", "task", "TASK.md"))

REGISTRY = {}


def _norm(s):
    s = s.replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", s).strip()


_task_text = None


def task_text():
    global _task_text
    if _task_text is None:
        with open(TASK_MD, encoding="utf-8") as f:
            _task_text = _norm(f.read())
    return _task_text


def quote_found(quote):
    return _norm(quote) in task_text()


def spec(test_id, requirement, quote, critical=False):
    def deco(fn):
        fn._spec = {"id": test_id, "requirement": requirement, "quote": quote,
                    "critical": critical, "name": fn.__name__}
        if test_id in REGISTRY:
            raise ValueError("duplicate test id " + test_id)
        REGISTRY[test_id] = fn._spec
        return fn
    return deco
