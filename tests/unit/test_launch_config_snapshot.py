"""Evita la reintroduccion de atributos del motor en el lanzamiento web."""

import ast
from pathlib import Path


def test_launch_strategy_extracts_only_explicit_strategy_defaults():
    route_path = Path(__file__).resolve().parents[2] / "scenarios/BacktestWeb/routes/main_bp.py"
    module = ast.parse(route_path.read_text(encoding="utf-8"))
    launch = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "launch_strategy")
    values = [node.value for node in ast.walk(launch) if isinstance(node, ast.Assign)]
    assert any(
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == "extract_system_parameters"
        for value in values
    )
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "dir"
        and any(isinstance(arg, ast.Name) and arg.id == "System" for arg in node.args)
        for node in ast.walk(launch)
    )
