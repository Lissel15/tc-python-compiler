"""
Código del Proyecto I (Equipo3_ProyectoI.ipynb), extraído del notebook SIN
cambios de lógica, salvo lo indicado como CORRECCIÓN. Se conserva solo para
comparar el comportamiento original contra la integración del Proyecto II
(ver pruebas_regresion.py). Se quitaron las llamadas de demostración y las
funciones de dibujo (ahora en diagramas.py).
"""

DIGITOS = set("0123456789")

# ---- AFD de L1 (celda "Representación del AFD como datos")
AFD = {
    "estados": {"q0", "qA", "qE", "qM", "qY", "q4", "qI", "d1", "d2", "d3", "d4", "qT"},
    "inicial": "q0",
    "alfabeto": set("AEMOY") | DIGITOS,
    "aceptacion": {"d4"},
    "delta": {
        # IATA
        ("q0", "A"): "qA", ("q0", "E"): "qE", ("q0", "M"): "qM",
        ("q0", "Y"): "qY", ("q0", "4"): "q4",
        ("qA", "M"): "qI",   # AM
        ("qE", "7"): "qI",   # E7
        ("qM", "7"): "qI",   # M7
        ("qY", "4"): "qI",   # Y4
        ("q4", "O"): "qI",   # 4O
    }
}
for d in DIGITOS:
    AFD["delta"][("qI", d)] = "d1"
    AFD["delta"][("d1", d)] = "d2"
    AFD["delta"][("d2", d)] = "d3"
    AFD["delta"][("d3", d)] = "d4"
for q in AFD["estados"]:
    for s in AFD["alfabeto"]:
        AFD["delta"].setdefault((q, s), "qT")


def mensaje_alfabeto(alfabeto, cadena):
    # regresa el mensaje de error, o None si todos los símbolos están en el alfabeto
    for i, c in enumerate(cadena):
        if c not in alfabeto:
            nombre = {" ": "espacio", "\n": "salto de línea", "\t": "tabulador"}.get(c, repr(c))
            return f"Símbolo fuera del alfabeto: {nombre} en la posición {i}. La cadena se rechaza"
    return None


def ejecutar(AFD, cadena, avisar=True):
    msg = mensaje_alfabeto(AFD["alfabeto"], cadena)
    if msg:
        if avisar:
            print(msg)
        return False
    estado = AFD["inicial"]
    for simbolo in cadena:
        estado = AFD["delta"][(estado, simbolo)]
    return estado in AFD["aceptacion"]


# ---- AFN de L2 (celda "Representación del AFN como datos")
estados = {"q0", "qA", "qE", "qM", "qY", "q4",
           "n0", "n1", "n2", "z1", "z2", "z3", "f2", "f3", "f4"}
alfabeto = set("AEMOY") | DIGITOS
inicial = {"q0"}
finales = {"f4"}

transiciones = {
    # IATA
    ("q0", "A"): {"qA"}, ("q0", "E"): {"qE"}, ("q0", "M"): {"qM"},
    ("q0", "Y"): {"qY"}, ("q0", "4"): {"q4"},
    ("qA", "M"): {"n0"},   # AM
    ("qE", "7"): {"n0"},   # E7
    ("qM", "7"): {"n0"},   # M7
    ("qY", "4"): {"n0"},   # Y4
    ("q4", "O"): {"n0"},   # 4O
    # "00" seguido (los estados z son la apuesta)
    ("n2", "0"): {"z3"},
    ("z1", "0"): {"f2"},
    ("z2", "0"): {"f3"},
    ("z3", "0"): {"f4"},
}
for d in DIGITOS:
    transiciones[("n0", d)] = {"n1"}
    transiciones[("n1", d)] = {"n2"}
    transiciones[("f2", d)] = {"f3"}
    transiciones[("f3", d)] = {"f4"}
# al leer un 0, el AFN va a DOS estados a la vez
transiciones[("n0", "0")] = {"n1", "z1"}
transiciones[("n1", "0")] = {"n2", "z2"}


def leeCadena(cadena, avisar=True):
    msg = mensaje_alfabeto(alfabeto, cadena)
    if msg:
        if avisar:
            print(msg)
        return False
    activos = set(inicial)         # conjunto de estados activos
    for simbolo in cadena:
        siguiente = set()
        for estado in activos:
            siguiente.update(transiciones.get((estado, simbolo), set()))
        activos = siguiente
    return bool(activos & finales)


def formato_conjunto(activos):
    # estados activos ordenados; ∅ si no queda ninguno
    return ("{" + ", ".join(sorted(activos)) + "}") if activos else "∅"


def leeCadenaTraza(cadena):
    activos = set(inicial)
    print("Configuración inicial: (" + formato_conjunto(activos) + ",", (cadena or "ε") + ")")

    # CORRECCIÓN (Proyecto II): el notebook original llamaba
    # mensaje_alfabeto(cadena, alfabeto), con los argumentos al revés; por eso
    # toda cadena válida se rechazaba con "Símbolo fuera del alfabeto: '6'..."
    # (se ve en la salida guardada del notebook). El orden correcto es
    # (alfabeto, cadena), como en leeCadena y ejecutar.
    msg = mensaje_alfabeto(alfabeto, cadena)
    if msg:
        print(msg)
        print("RECHAZADA")
        return

    for i, simbolo in enumerate(cadena):
        siguiente = set()
        for estado in activos:
            siguiente.update(transiciones.get((estado, simbolo), set()))
        activos = siguiente
        print(f"({formato_conjunto(activos)}, {cadena[i+1:] or 'ε'})")

    aceptan = activos & finales
    if aceptan:
        print("ACEPTADA: estado activo de aceptación al terminar:", formato_conjunto(aceptan))
    elif not activos:
        print("RECHAZADA: no quedó ningún estado activo (∅)")
    else:
        print("RECHAZADA: ningún estado activo es de aceptación")