"""Regression guard for the 'name math is not defined' kind of failure: a standard module used without being imported anywhere in its file."""
import ast
import os

MODULES = ("math", "os", "json", "re", "time", "random", "hashlib", "copy", "datetime", "shutil", "subprocess", "tempfile")


def test_no_source_file_uses_a_standard_module_it_never_imports():
    bad = []
    for root, _, files in os.walk("src"):
        for f in files:
            if not f.endswith(".py"):
                continue
            path = os.path.join(root, f); tree = ast.parse(open(path, encoding="utf-8").read())
            known = set()
            for n in ast.walk(tree):
                if isinstance(n, ast.Import): known |= {a.asname or a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom): known |= {a.asname or a.name for a in n.names}
                elif isinstance(n, (ast.FunctionDef, ast.ClassDef)): known.add(n.name)
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): known.add(n.id)
                elif isinstance(n, ast.arg): known.add(n.arg)
            used = {n.value.id for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
            bad += [(path, m) for m in MODULES if m in used and m not in known]
    assert not bad, bad
