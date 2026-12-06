"""Geração de código de três endereços para programas válidos."""

from dataclasses import dataclass

from semantic import Analysis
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


@dataclass(frozen=True)
class Quadruple:
    operator: str
    argument1: str | None
    argument2: str | None
    result: str | None


@dataclass
class GeneratedCode:
    tac: list[str]
    quadruples: list[Quadruple]


class CodeGenerator:
    def __init__(self, analysis: Analysis) -> None:
        self.analysis = analysis
        self.lines: list[str] = []
        self.quadruples: list[Quadruple] = []
        self.temp_count = 0
        self.label_count = 0

    def emit(
        self,
        text: str,
        operator: str,
        argument1: str | None = None,
        argument2: str | None = None,
        result: str | None = None,
    ) -> None:
        self.lines.append(text)
        self.quadruples.append(Quadruple(operator, argument1, argument2, result))

    def temp(self) -> str:
        self.temp_count += 1
        return f"t{self.temp_count}"

    def label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def widen(self, place: str) -> str:
        result = self.temp()
        self.emit(f"{result} = float({place})", "float", place, result=result)
        return result

    def expression(self, expr: Expr) -> str:
        if isinstance(expr, Literal):
            return expr.text
        if isinstance(expr, Variable):
            return expr.name
        if isinstance(expr, Binary):
            left = self.expression(expr.left)
            right = self.expression(expr.right)
            left_type = self.analysis.types[id(expr.left)]
            right_type = self.analysis.types[id(expr.right)]
            if left_type == "int" and right_type == "float":
                left = self.widen(left)
            elif left_type == "float" and right_type == "int":
                right = self.widen(right)
            result = self.temp()
            self.emit(f"{result} = {left} {expr.operator} {right}", expr.operator, left, right, result)
            return result
        raise TypeError(f"Expressão inesperada: {type(expr).__name__}")

    def command(self, command: Command) -> None:
        if isinstance(command, Declaration):
            return
        if isinstance(command, Assignment):
            value = self.expression(command.value)
            target_type = self.analysis.symbols[command.name].type_name
            value_type = self.analysis.types[id(command.value)]
            if target_type == "float" and value_type == "int":
                value = self.widen(value)
            self.emit(f"{command.name} = {value}", "=", value, result=command.name)
        elif isinstance(command, If):
            false_label = self.label()
            end_label = self.label() if command.else_branch is not None else None
            condition = self.expression(command.condition)
            self.emit(f"if False {condition} goto {false_label}", "if_false", condition, result=false_label)
            for nested in command.then_branch:
                self.command(nested)
            if end_label is not None:
                self.emit(f"goto {end_label}", "goto", result=end_label)
            self.emit(f"{false_label}:", "label", result=false_label)
            for nested in command.else_branch or []:
                self.command(nested)
            if end_label is not None:
                self.emit(f"{end_label}:", "label", result=end_label)
        elif isinstance(command, While):
            start_label = self.label()
            end_label = self.label()
            self.emit(f"{start_label}:", "label", result=start_label)
            condition = self.expression(command.condition)
            self.emit(f"if False {condition} goto {end_label}", "if_false", condition, result=end_label)
            for nested in command.body:
                self.command(nested)
            self.emit(f"goto {start_label}", "goto", result=start_label)
            self.emit(f"{end_label}:", "label", result=end_label)


def generate_code(program: Program, analysis: Analysis) -> GeneratedCode:
    if analysis.errors:
        raise ValueError("Não é permitido gerar TAC para um programa com erros semânticos")
    generator = CodeGenerator(analysis)
    for command in program.commands:
        generator.command(command)
    return GeneratedCode(generator.lines, generator.quadruples)
