# Compilador TC → Python (Proyecto II, Equipo 3)

Probado con Python 3.10+ (solo biblioteca estándar).

## Comandos
```
python compilador.py ejemplos/demo.tc -o salida.py     # compila
python compilador.py ejemplos/demo.tc --tokens --ast --simbolos -o salida.py
python salida.py                                       # ejecuta el programa generado
python tests/run_tests.py                              # corre todas las pruebas
```
Si la compilación falla: el error sale por stderr (`Error semántico [línea 2, columna 5]: ...`),
el código de salida es 1, no hay traceback y no se escribe el `.py`.

## Estructura
`errores.py`, `nodos.py` (AST), `lexer.py`, `parser.py`, `semantica.py`, `generador.py`,
`soporte.py` (AFD, AFN, `afn_a_afd`, `validar`), `automatas/*.json`, `compilador.py`, `tests/`, `ejemplos/`.

## Módulo de apoyo
El `.py` generado hace `from soporte import validar`. `soporte.py` y `automatas/` deben estar
junto al `.py` generado; `compilador.py` los copia a esa carpeta si el programa usa `validar`.
Las rutas son relativas a `__file__`, nunca absolutas.
`validar("afd", c)` usa el AFD de L1; `validar("afn", c)` usa el AFD convertido del AFN de L2.

Nota: `lexer.py` y `parser.py` son provisionales hasta integrar los de Mafa y David
(interfaz: `tokenizar(texto)` y `parsear(tokens)`).
