"""Analisador semântico e gerador de TAC do Trabalho 3."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from semantic import analyze_program
from syntax_tree import parse_program
from tac import generate_code


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def read_syntax_result(source: Path) -> dict[str, Any]:
    """Executa o analisador Rust e devolve seu resultado JSON."""
    command = ["cargo", "run", "--quiet", "--", "--json", str(source)]
    try:
        process = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        raise RuntimeError(f"Não foi possível executar o analisador Rust: {error}") from error

    try:
        result = json.loads(process.stdout)
    except json.JSONDecodeError as error:
        details = process.stderr.strip() or process.stdout.strip() or "nenhuma saída"
        raise RuntimeError(f"O analisador Rust não devolveu JSON válido: {details}") from error

    if not isinstance(result, dict) or not isinstance(result.get("accepted"), bool):
        raise RuntimeError("Resposta JSON inesperada do analisador Rust")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Analisador semântico e gerador de TAC")
    parser.add_argument("source", type=Path, help="arquivo-fonte .java")
    args = parser.parse_args()

    try:
        result = read_syntax_result(args.source.resolve())
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 2

    if result["accepted"]:
        print("Análises léxica e sintática: aprovadas.")
        program = parse_program(result["tree"])
        analysis = analyze_program(program)
        print("\nTabela de símbolos:")
        for symbol in analysis.symbols.values():
            print(
                f"{symbol.name}: type={symbol.type_name}, "
                f"width={symbol.width}, offset={symbol.offset}"
            )
        if analysis.errors:
            print("\nAnálise semântica: reprovada.")
            for error in analysis.errors:
                print(f"- {error}")
            return 1
        print("\nAnálise semântica: aprovada.")
        code = generate_code(program, analysis)
        print("\nTAC:")
        for instruction in code.tac:
            print(instruction)
        print("\nQuádruplas (op, arg1, arg2, resultado):")
        for quad in code.quadruples:
            print(
                f"({quad.operator}, {quad.argument1 or '-'}, "
                f"{quad.argument2 or '-'}, {quad.result or '-'})"
            )
        return 0

    phase = {
        "lexical": "léxica",
        "syntax": "sintática",
        "input": "da entrada",
        "internal": "interna",
    }.get(result.get("phase"), "desconhecida")
    print(f"Análise {phase}: reprovada.")
    for error in result.get("errors", []):
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
