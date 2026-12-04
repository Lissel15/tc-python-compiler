# Compilador TC → Python (Proyecto II, Equipo 03)

Compila un lenguaje pequeño (variables enteras, expresiones aritméticas, `mostrar` y
`validar afd|afn "cadena"`) a un programa Python. Etapas: análisis léxico, sintáctico,
AST, semántico y generación de código.

**Versión de Python:** 3.10 o superior (también ejecutado con 3.13). Solo usa la biblioteca
estándar; no hay nada que instalar.

## Inicio rápido

Desde la carpeta del proyecto (la que contiene `compilador.py`):

```
make              # compila ejemplos/demo.tc y ejecuta el programa generado
make test         # pruebas del compilador
make regresion    # regresión del Proyecto I
```

Si en tu equipo el intérprete se llama `python` y no `python3`: `make PYTHON=python`.
`make ayuda` lista todos los objetivos.

## Comandos exactos (sin make)

```
python compilador.py ejemplos/demo.tc -o salida.py     # compila
python salida.py                                       # ejecuta el programa generado
python tests/run_tests.py                              # pruebas del compilador
python pruebas_regresion.py                            # regresión del Proyecto I
python tests/medir.py                                  # mediciones de compilación y ejecución
```

## Consultar tokens, AST y tabla de símbolos

```
python compilador.py ejemplos/demo.tc --tokens --ast --simbolos -o salida.py
```

o `make inspeccionar`. Cada opción se puede usar por separado.
`make ejemplo` genera `salida_demo.py` (código Python generado a partir de `ejemplos/demo.tc`)
y `ejemplos/demo_evidencia.txt` con tokens, AST, tabla de símbolos y la salida del programa.

## Errores de compilación

El primer error sale por stderr con etapa, línea, columna y motivo, por ejemplo
`Error semántico [línea 2, columna 5]: ...`. El código de salida es 1, no hay traceback de
Python y no se escribe el `.py`.

## Módulo de apoyo (`soporte.py`)

El programa generado hace `from soporte import validar`, así que necesita `soporte.py` y la
carpeta `automatas/` junto a él.

- Si generas el `.py` en la carpeta del proyecto, ya están ahí y no hay que hacer nada.
- Si generas el `.py` en otra carpeta con `-o ruta/salida.py`, `compilador.py` copia
  `soporte.py` y `automatas/` a esa carpeta cuando el programa usa `validar`.
- Si mueves un `.py` ya generado a otra carpeta, copia `soporte.py` y `automatas/` junto a él.

Las rutas son relativas a `__file__`, nunca absolutas.
`validar("afd", c)` usa el AFD original de L1; `validar("afn", c)` usa el AFD obtenido al
convertir el AFN de L2. Devuelve `ACEPTA`, `RECHAZA` o `FUERA_DEL_ALFABETO`.

## Pruebas

`tests/run_tests.py` termina con código 0 solo si todo pasa. Cubre:

| Carpeta | Qué comprueba |
|---|---|
| `tests/validos/` | Se compila, se ejecuta el `.py` generado y su salida debe ser igual al `.esperado`. |
| `tests/errores_lex/` | Errores léxicos: falla con código 1, sin traceback, sin escribir el `.py`, y con `etapa:línea:columna` igual al `.esperado`. |
| `tests/errores_sintacticos/` | Igual que el anterior, para errores sintácticos. |
| `tests/errores_semanticos/` | Igual que el anterior, para errores semánticos. |
| `tests/fuera_alfabeto/` | Programas que compilan y reportan `FUERA_DEL_ALFABETO` al ejecutarse (con `afd` y con `afn`). |

Además comprueba que el AFD original y el AFD convertido estén completos y que el AFN original
y el AFD convertido den el mismo resultado en las cadenas de prueba.

`pruebas_regresion.py` compara los autómatas integrados con los del Proyecto I
(`proyecto1_original.py`): transiciones, estados, inicial y finales, completitud y equivalencia
sobre todas las cadenas de prueba.

`tests/medir.py [--tamanos N1 N2 N3] [--rep R]` mide por separado compilación y ejecución para
tres tamaños de una misma familia de programas y reporta la mediana.

## Estructura

| Archivo o carpeta | Contenido |
|---|---|
| `compilador.py` | Punto de entrada (línea de comandos). |
| `lexer.py` | Analizador léxico basado en tablas de transición (AFD de `IDENT` y `NUM`). |
| `parser.py` | Parser descendente recursivo; produce el AST. |
| `nodos.py` | Nodos del AST y su representación textual. |
| `semantica.py` | Tabla de símbolos y comprobaciones semánticas. |
| `generador.py` | Generación del código Python. |
| `errores.py` | `ErrorCompilador`, el error único de todas las etapas. |
| `errores_lexicos.py` | Copia de `errores.py` que ningún módulo importa. |
| `soporte.py` | Módulo de apoyo: AFD, AFN, `afn_a_afd` y `validar`. |
| `automatas/` | Los autómatas como datos: `afd_l1.json`, `afn_l2.json`, `afd_l2_convertido.json`. |
| `proyecto1_original.py` | Código del Proyecto I que se conserva para comparar. |
| `pruebas_regresion.py` | Regresión del Proyecto I. |
| `tests/` | Programas de prueba con sus `.esperado`, `run_tests.py` y `medir.py`. |
| `ejemplos/` | `demo.tc` y la evidencia generada con `make ejemplo`. |
| `Makefile` | Atajos para compilar, probar, medir y armar el ZIP. |

## Armar y probar el ZIP

```
make zip           # crea Equipo03_ProyectoII.zip
make probar-zip    # lo extrae en una carpeta nueva y repite compilación, pruebas y regresión
```