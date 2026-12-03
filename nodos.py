"""Nodos del AST (siete tipos, según el acuerdo del equipo).

Los paréntesis no llevan nodo. BinOp guarda la posición del operador.
Declaracion guarda la posición del IDENT declarado.
"""
from dataclasses import dataclass, field


@dataclass
class Programa:
    sentencias: list = field(default_factory=list)


@dataclass
class Declaracion:
    nombre: str
    expr: object
    linea: int
    columna: int


@dataclass
class Salida:
    expr: object
    linea: int
    columna: int


@dataclass
class Validacion:
    modelo: str      # "afd" o "afn"
    cadena: str
    linea: int
    columna: int


@dataclass
class BinOp:
    op: str          # "+", "-" o "*"
    izq: object
    der: object
    linea: int
    columna: int


@dataclass
class Num:
    valor: int
    linea: int
    columna: int


@dataclass
class Var:
    nombre: str
    linea: int
    columna: int


def a_sexpr(n):
    """Representación legible del AST como S-expression."""
    if isinstance(n, Programa):
        return "(Programa" + "".join("\n  " + a_sexpr(s) for s in n.sentencias) + ")"
    if isinstance(n, Declaracion):
        return f"(Declaracion {n.nombre} {a_sexpr(n.expr)})"
    if isinstance(n, Salida):
        return f"(Salida {a_sexpr(n.expr)})"
    if isinstance(n, Validacion):
        return f"(Validacion {n.modelo} {n.cadena!r})"
    if isinstance(n, BinOp):
        return f"(BinOp {n.op} {a_sexpr(n.izq)} {a_sexpr(n.der)})"
    if isinstance(n, Num):
        return f"(Num {n.valor})"
    if isinstance(n, Var):
        return f"(Var {n.nombre})"
    raise TypeError(f"nodo desconocido: {n!r}")
