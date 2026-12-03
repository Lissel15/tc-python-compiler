"""Análisis semántico: tabla de símbolos, no declaradas y redeclaraciones.

No calcula valores. Orden por sentencia (decidido con el equipo):
  1. se revisa si el nombre ya existe (redeclaración, en el IDENT);
  2. se revisa la expresión con la tabla SIN el nombre nuevo
     (así `let x = x + 1;` falla);
  3. se inserta el nombre.
"""
from errores import ErrorCompilador
from nodos import Declaracion, Salida, Validacion, BinOp, Num, Var


def revisar_expr(e, simbolos):
    if isinstance(e, Var):
        if e.nombre not in simbolos:
            raise ErrorCompilador("semántico", e.linea, e.columna,
                                  f"la variable '{e.nombre}' no fue declarada")
    elif isinstance(e, BinOp):
        revisar_expr(e.izq, simbolos)
        revisar_expr(e.der, simbolos)
    elif not isinstance(e, Num):
        raise TypeError(f"expresión desconocida: {e!r}")


def analizar(programa):
    """Devuelve la tabla de símbolos {nombre: (línea, columna)}."""
    simbolos = {}
    for s in programa.sentencias:
        if isinstance(s, Declaracion):
            if s.nombre in simbolos:
                raise ErrorCompilador("semántico", s.linea, s.columna,
                                      f"la variable '{s.nombre}' ya fue declarada")
            revisar_expr(s.expr, simbolos)
            simbolos[s.nombre] = (s.linea, s.columna)
        elif isinstance(s, Salida):
            revisar_expr(s.expr, simbolos)
        elif not isinstance(s, Validacion):
            raise TypeError(f"sentencia desconocida: {s!r}")
    return simbolos
