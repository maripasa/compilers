"""Converte a árvore de derivação LL(1) do Rust em comandos e expressões."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Node = dict[str, Any]


@dataclass(frozen=True)
class Literal:
    text: str
    type_name: str
    line: int
    column: int


@dataclass(frozen=True)
class Variable:
    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Binary:
    left: Expr
    operator: str
    right: Expr
    line: int
    column: int


Expr = Literal | Variable | Binary


@dataclass(frozen=True)
class Declaration:
    type_name: str
    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Assignment:
    name: str
    value: Expr
    line: int
    column: int


@dataclass(frozen=True)
class If:
    condition: Binary
    then_branch: list[Command]
    else_branch: list[Command] | None


@dataclass(frozen=True)
class While:
    condition: Binary
    body: list[Command]


Command = Declaration | Assignment | If | While


@dataclass(frozen=True)
class Program:
    commands: list[Command]


def parse_program(node: Node) -> Program:
    commands = next(child for child in node["children"] if child["symbol"] == "CMDS")
    return Program(parse_commands(commands))


def parse_commands(node: Node) -> list[Command]:
    children = node["children"]
    if children[0]["symbol"] == "ε":
        return []
    return [parse_command(children[0]), *parse_commands(children[1])]


def parse_command(node: Node) -> Command:
    child = node["children"][0]
    match child["symbol"]:
        case "DECL":
            type_node, name_node, _ = child["children"]
            return Declaration(
                type_node["children"][0]["symbol"],
                name_node["lexeme"],
                name_node["line"],
                name_node["column"],
            )
        case "ATRIB":
            name_node, _, expression, _ = child["children"]
            return Assignment(
                name_node["lexeme"],
                parse_expression(expression),
                name_node["line"],
                name_node["column"],
            )
        case "IF_STMT":
            parts = child["children"]
            condition = parse_condition(parts[2])
            then_branch = parse_commands(parts[5])
            else_parts = parts[7]["children"]
            else_branch = None if else_parts[0]["symbol"] == "ε" else parse_commands(else_parts[2])
            return If(condition, then_branch, else_branch)
        case "WHILE_STMT":
            parts = child["children"]
            return While(parse_condition(parts[2]), parse_commands(parts[5]))
        case other:
            raise ValueError(f"Comando inesperado na árvore: {other}")


def parse_condition(node: Node) -> Binary:
    left_node, operator_node, right_node = node["children"]
    operator = operator_node["children"][0]
    return Binary(
        parse_expression(left_node),
        operator["symbol"],
        parse_expression(right_node),
        operator["line"],
        operator["column"],
    )


def parse_expression(node: Node) -> Expr:
    term, tail = node["children"]
    return fold_tail(tail, parse_term(term), parse_term)


def parse_term(node: Node) -> Expr:
    factor, tail = node["children"]
    return fold_tail(tail, parse_factor(factor), parse_factor)


def fold_tail(tail: Node, left: Expr, parse_operand: Callable[[Node], Expr]) -> Expr:
    while tail["children"][0]["symbol"] != "ε":
        operator, right_node, tail = tail["children"]
        right = parse_operand(right_node)
        left = Binary(left, operator["symbol"], right, operator["line"], operator["column"])
    return left


def parse_factor(node: Node) -> Expr:
    parts = node["children"]
    token = parts[0]
    match token["symbol"]:
        case "(":
            return parse_expression(parts[1])
        case "id":
            return Variable(token["lexeme"], token["line"], token["column"])
        case "num":
            type_name = "float" if token["token_kind"] == "RealLiteral" else "int"
        case "char_lit":
            type_name = "char"
        case other:
            raise ValueError(f"Fator inesperado na árvore: {other}")
    return Literal(token["lexeme"], type_name, token["line"], token["column"])
