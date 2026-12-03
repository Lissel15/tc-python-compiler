"""Generador de código Python a partir del AST ya validado.

- Paréntesis en cada operación binaria (no se depende de la precedencia).
- Variables con prefijo v_ (evita choques con palabras reservadas de Python).
- Literales con int(): "007" sale 7. Cadenas con repr(): se conservan sus caracteres.
- Devuelve el texto; compilador.py lo escribe solo si todo salió bien.
"""
from nodos import Declaracion, Salida, Validacion, BinOp, Num, Var

PREFIJO = "v_"


def gen_expr(e):
    if isinstance(e, Num):
        return str(int(e.valor))
    if isinstance(e, Var):
        return PREFIJO + e.nombre
    if isinstance(e, BinOp):
        return f"({gen_expr(e.izq)} {e.op} {gen_expr(e.der)})"
    raise TypeError(f"expresión desconocida: {e!r}")


def usa_validar(programa):
    return any(isinstance(s, Validacion) for s in programa.sentencias)


def generar(programa):
    lineas = ["# -*- coding: utf-8 -*-",
              "# Generado por compilador.py (TC -> Python)."]
    if usa_validar(programa):
        lineas.append("from soporte import validar")
    lineas.append("")
    for s in programa.sentencias:
        if isinstance(s, Declaracion):
            lineas.append(f"{PREFIJO}{s.nombre} = {gen_expr(s.expr)}")
        elif isinstance(s, Salida):
            lineas.append(f"print({gen_expr(s.expr)})")
        elif isinstance(s, Validacion):
            lineas.append(f"print(validar({s.modelo!r}, {s.cadena!r}))")
        else:
            raise TypeError(f"sentencia desconocida: {s!r}")
    return "\n".join(lineas) + "\n"
