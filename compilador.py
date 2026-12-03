#!/usr/bin/env python3
"""Compilador TC -> Python.

Uso: python compilador.py programa.tc [-o salida.py] [--tokens] [--ast] [--simbolos]
Etapas: lexer (completo) -> parser -> semántica -> generador.
Solo se reporta el primer error (a stderr, código de salida 1, sin traceback)
y el .py solo se escribe si la compilación terminó sin errores.
"""
import argparse
import os
import shutil
import sys

from errores import ErrorCompilador
from lexer import tokenizar
from parser import parsear
from semantica import analizar
from generador import generar, usa_validar
from nodos import a_sexpr

AQUI = os.path.dirname(os.path.abspath(__file__))


def compilar(texto):
    """Devuelve (tokens, programa, simbolos, codigo). Lanza ErrorCompilador."""
    tokens = tokenizar(texto)
    programa = parsear(tokens)
    simbolos = analizar(programa)
    return tokens, programa, simbolos, generar(programa)


def _escribir(destino, codigo):
    tmp = destino + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(codigo)
    os.replace(tmp, destino)


def _copiar_soporte(programa, destino):
    """El .py generado importa soporte; se deja junto a él con sus autómatas."""
    carpeta = os.path.dirname(os.path.abspath(destino))
    if os.path.samefile(carpeta, AQUI) or not usa_validar(programa):
        return
    shutil.copy(os.path.join(AQUI, "soporte.py"), carpeta)
    shutil.copytree(os.path.join(AQUI, "automatas"),
                    os.path.join(carpeta, "automatas"), dirs_exist_ok=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compilador TC -> Python")
    ap.add_argument("fuente", help="archivo .tc")
    ap.add_argument("-o", "--salida", default="salida.py")
    ap.add_argument("--tokens", action="store_true", help="muestra los tokens")
    ap.add_argument("--ast", action="store_true", help="muestra el AST")
    ap.add_argument("--simbolos", action="store_true", help="muestra la tabla de símbolos")
    a = ap.parse_args(argv)
    try:
        with open(a.fuente, encoding="utf-8") as f:
            texto = f.read()
    except OSError as e:
        print(f"No se pudo leer '{a.fuente}': {e.strerror}", file=sys.stderr)
        return 1
    try:
        tokens, programa, simbolos, codigo = compilar(texto)
    except ErrorCompilador as e:
        print(e, file=sys.stderr)
        return 1
    if a.tokens:
        print("== Tokens ==")
        for t in tokens:
            print(f"{t.linea}:{t.columna}\t{t.tipo}\t{t.lexema!r}")
    if a.ast:
        print("== AST ==")
        print(a_sexpr(programa))
    if a.simbolos:
        print("== Símbolos ==")
        for n, (l, c) in simbolos.items():
            print(f"{n}\tdeclarada en {l}:{c}")
    try:
        _escribir(a.salida, codigo)
        _copiar_soporte(programa, a.salida)
    except OSError as e:
        print(f"No se pudo escribir '{a.salida}': {e.strerror}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
