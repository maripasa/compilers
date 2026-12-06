"""Tabela de símbolos e verificação de tipos do Trabalho 3."""

from dataclasses import dataclass

from syntax_tree import (
    Assignment,
    Binary,
    Command,
    Declaration,
    Expr,
    If,
    Literal,
    Program,
    Variable,
    While,
)

WIDTH = {"int": 4, "float": 8, "char": 1}
RELATIONAL = {"==", "!=", "<", ">"}


@dataclass(frozen=True)
class Symbol:
    name: str
    type_name: str
    width: int
    offset: int


@dataclass
class Analysis:
    symbols: dict[str, Symbol]
    errors: list[str]
    types: dict[int, str]


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.result = Analysis({}, [], {})
        self.next_offset = 0
        self.scopes: list[dict[str, Symbol]] = [{}]

    def analyze(self, program: Program) -> Analysis:
        for command in program.commands:
            self.check_command(command)
        return self.result

    def error(self, line: int, column: int, message: str) -> None:
        self.result.errors.append(f"{line}:{column}: erro semântico: {message}")

    def resolve(self, name: str) -> Symbol | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def check_block(self, commands: list[Command]) -> None:
        self.scopes.append({})
        for command in commands:
            self.check_command(command)
        self.scopes.pop()

    def check_command(self, command: Command) -> None:
        if isinstance(command, Declaration):
            if command.name in self.result.symbols:
                self.error(command.line, command.column, f"redeclaração de '{command.name}'")
                return
            width = WIDTH[command.type_name]
            self.result.symbols[command.name] = Symbol(
                command.name, command.type_name, width, self.next_offset
            )
            self.scopes[-1][command.name] = self.result.symbols[command.name]
            self.next_offset += width
        elif isinstance(command, Assignment):
            target = self.resolve(command.name)
            if target is None:
                self.error(command.line, command.column, f"variável '{command.name}' não declarada")
            value_type = self.check_expr(command.value)
            if target is not None and value_type != "error":
                if target.type_name == "int" and value_type == "float":
                    self.error(command.line, command.column, "estreitamento inválido de float para int")
                elif target.type_name != value_type and not (
                    target.type_name == "float" and value_type == "int"
                ):
                    self.error(
                        command.line,
                        command.column,
                        f"atribuição incompatível: {target.type_name} recebendo {value_type}",
                    )
        elif isinstance(command, If):
            self.check_expr(command.condition)
            self.check_block(command.then_branch)
            if command.else_branch is not None:
                self.check_block(command.else_branch)
        elif isinstance(command, While):
            self.check_expr(command.condition)
            self.check_block(command.body)

    def check_expr(self, expr: Expr) -> str:
        if isinstance(expr, Literal):
            type_name = expr.type_name
        elif isinstance(expr, Variable):
            symbol = self.resolve(expr.name)
            if symbol is None:
                self.error(expr.line, expr.column, f"variável '{expr.name}' não declarada")
                type_name = "error"
            else:
                type_name = symbol.type_name
        elif isinstance(expr, Binary):
            left_type = self.check_expr(expr.left)
            right_type = self.check_expr(expr.right)
            if "error" in (left_type, right_type):
                type_name = "error"
            elif "char" in (left_type, right_type):
                self.error(expr.line, expr.column, f"operador '{expr.operator}' não aceita char")
                type_name = "error"
            elif expr.operator in RELATIONAL:
                type_name = "bool"
            else:
                type_name = "float" if "float" in (left_type, right_type) else "int"
        else:
            raise TypeError(f"Expressão inesperada: {type(expr).__name__}")
        self.result.types[id(expr)] = type_name
        return type_name


def analyze_program(program: Program) -> Analysis:
    return SemanticAnalyzer().analyze(program)
