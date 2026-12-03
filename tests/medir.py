#!/usr/bin/env python3
"""Mide por separado COMPILACIÓN y EJECUCIÓN para tres tamaños de una misma familia.

Uso: python tests/medir.py [--tamanos 500 2000 8000] [--rep 5]

Familia: N bloques de dos sentencias, con N declaraciones encadenadas y N salidas:
    let a0 = 0;
    let a1 = (a0 + 1) * 2 - a0 * 2;   mostrar(a1 + (a0 - 1));
    ...
Tamaño = N (el programa tiene 2N+1 sentencias). Sin validar: se mide solo el compilador.

Compilación (en el mismo proceso, tiempo de pared con perf_counter):
    léxico + parser/AST + semántica + generación. NO incluye leer el fuente
    ni escribir el .py. Se reporta cada fase y el total.
Ejecución: el .py generado como proceso independiente (subprocess), desde que se
    lanza hasta que termina; INCLUYE el arranque del intérprete de Python.
    Se reporta también el arranque solo (programa vacío) como referencia.
Cada medición: 1 corrida de calentamiento descartada y REP repeticiones; se reporta la mediana.
"""
import argparse
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from lexer import tokenizar          # noqa: E402
from parser import parsear           # noqa: E402
from semantica import analizar       # noqa: E402
from generador import generar        # noqa: E402


def fuente(n):
    lineas = ["let a0 = 0;"]
    for k in range(1, n + 1):
        lineas.append(f"let a{k} = (a{k-1} + {k}) * 2 - a{k-1} * 2;")
        lineas.append(f"mostrar(a{k} + (a{k-1} - 1));")
    return "\n".join(lineas) + "\n"


def tiempo(f, *args):
    t0 = time.perf_counter()
    r = f(*args)
    return time.perf_counter() - t0, r


def compilar_por_fases(texto):
    t_lex, tokens = tiempo(tokenizar, texto)
    t_par, programa = tiempo(parsear, tokens)
    t_sem, _ = tiempo(analizar, programa)
    t_gen, codigo = tiempo(generar, programa)
    return (t_lex, t_par, t_sem, t_gen), codigo, len(tokens)


def ejecutar(ruta):
    t0 = time.perf_counter()
    r = subprocess.run([sys.executable, ruta], capture_output=True, text=True, encoding="utf-8")
    dt = time.perf_counter() - t0
    if r.returncode != 0:
        sys.exit(f"El programa generado falló: {r.stderr}")
    return dt, r.stdout


def mediana_ms(xs):
    return statistics.median(xs) * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tamanos", type=int, nargs=3, default=[500, 2000, 8000])
    ap.add_argument("--rep", type=int, default=5)
    a = ap.parse_args()

    print(f"Entorno: Python {platform.python_version()} ({platform.python_implementation()}), "
          f"{platform.system()} {platform.release()}, {platform.machine()}, "
          f"{os.cpu_count()} núcleos lógicos, procesador: {platform.processor() or 'n/d'}")
    print(f"Repeticiones por tamaño: {a.rep} (más 1 de calentamiento descartada); se reporta la mediana.\n")

    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "salida.py")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("")
        ejecutar(ruta)
        base = mediana_ms([ejecutar(ruta)[0] for _ in range(a.rep)])

        filas = []
        for n in a.tamanos:
            texto = fuente(n)
            compilar_por_fases(texto)                       # calentamiento
            muestras = []
            for _ in range(a.rep):
                fases, codigo, ntok = compilar_por_fases(texto)
                muestras.append(fases)
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(codigo)
            ejecutar(ruta)                                   # calentamiento
            tiempos_ej = []
            for _ in range(a.rep):
                dt, salida = ejecutar(ruta)
                tiempos_ej.append(dt)
            assert salida.count("\n") == n, "salida inesperada"
            por_fase = [mediana_ms([m[i] for m in muestras]) for i in range(4)]
            total = mediana_ms([sum(m) for m in muestras])
            filas.append((n, len(texto), ntok, *por_fase, total, mediana_ms(tiempos_ej)))

    print("| N | caracteres | tokens | léxico (ms) | parser+AST (ms) | semántica (ms) | generación (ms) "
          "| COMPILACIÓN total (ms) | EJECUCIÓN (ms) |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for n, c, t, l, p, s, g, tot, ej in filas:
        print(f"| {n} | {c} | {t} | {l:.1f} | {p:.1f} | {s:.1f} | {g:.1f} | {tot:.1f} | {ej:.1f} |")
    print(f"\nReferencia: arranque del intérprete con programa vacío = {base:.1f} ms (incluido en EJECUCIÓN).")
    print("\nRazón entre tamaños consecutivos (parser+AST y compilación total):")
    for f0, f1 in zip(filas, filas[1:]):
        print(f"  N x{f1[0] / f0[0]:.0f}: parser+AST x{f1[4] / f0[4]:.2f}, compilación x{f1[7] / f0[7]:.2f}, "
              f"ejecución x{f1[8] / f0[8]:.2f}")

if __name__ == "__main__":
    main()