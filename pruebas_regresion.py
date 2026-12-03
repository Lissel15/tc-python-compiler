import random
import sys
from itertools import product

import proyecto1_original as p1
import soporte
from soporte import ACEPTA, RECHAZA, FUERA_DEL_ALFABETO as FUERA

SIGMA = set("AEMOY0123456789")
PREFIJOS = ["AM", "E7", "M7", "Y4", "4O"]
DIGITOS = "0123456789"

# (cadena, esperado, descripción) -- esperado definido antes de ejecutar
CASOS_AFD = [
    ("AM1234", ACEPTA, "Aeroméxico"),
    ("E70001", ACEPTA, "Estafeta"),
    ("M79999", ACEPTA, "MasAir"),
    ("Y45678", ACEPTA, "Volaris"),
    ("4O0420", ACEPTA, "Interjet"),
    ("AM123", RECHAZA, "Falta un dígito"),
    ("AM12345", RECHAZA, "Sobra un dígito"),
    ("MM1234", RECHAZA, "Prefijo inexistente"),
    ("4012345", RECHAZA, "Cero en lugar de la letra O"),
    ("AM12A4", RECHAZA, "Letra dentro del número de vuelo"),
    ("", RECHAZA, "Cadena vacía (está en Σ*, no en L1)"),
    ("am1234", FUERA, "Minúsculas: símbolos fuera de Σ"),
]
CASOS_AFN = [
    ("AM1007", ACEPTA, "00 en dígitos 2-3"),
    ("E70012", ACEPTA, "00 en dígitos 1-2"),
    ("M72500", ACEPTA, "00 en dígitos 3-4"),
    ("Y40099", ACEPTA, "00 en dígitos 1-2, termina en 99"),
    ("4O1001", ACEPTA, "00 en dígitos 2-3"),
    ("AM1234", RECHAZA, "No hay ningún 00"),
    ("AM1010", RECHAZA, "Ceros no consecutivos"),
    ("AM100", RECHAZA, "Tiene 00 pero faltan dígitos"),
    ("AM10005", RECHAZA, "Tiene 00 pero sobra un dígito"),
    ("MM1007", RECHAZA, "Prefijo inexistente"),
    ("", RECHAZA, "Cadena vacía (está en Σ*, no en L2)"),
    ("am1007", FUERA, "Minúsculas: símbolos fuera de Σ"),
]


def oraculo(modelo, w):
    """Definición del lenguaje, sin usar autómatas."""
    if any(c not in SIGMA for c in w):
        return FUERA
    ok = (len(w) == 6 and w[:2] in PREFIJOS
          and all(c in DIGITOS for c in w[2:]))
    if ok and modelo == "afn":
        ok = "00" in w[2:]
    return ACEPTA if ok else RECHAZA


def cadenas_de_equivalencia():
    # a) todas las cadenas de longitud <= 3 sobre Σ
    sigma = sorted(SIGMA)
    for n in range(4):
        for t in product(sigma, repeat=n):
            yield "".join(t)
    # b) cada prefijo IATA + todos los sufijos numéricos de 0 a 4 dígitos
    #    (incluye todos los números de vuelo de 4 dígitos)
    for p in PREFIJOS:
        for n in range(5):
            for t in product(DIGITOS, repeat=n):
                yield p + "".join(t)
    # c) cadenas aleatorias reproducibles (semilla fija), con sesgo a ceros
    rnd = random.Random(2026)
    for _ in range(30000):
        base = rnd.choice(PREFIJOS + ["", "A", "MM", "am"])
        cola = "".join(rnd.choice("000012345679") for _ in range(rnd.randint(0, 6)))
        extra = rnd.choice(["", "", "", "A", " ", "O"])
        yield base + cola + extra


def main():
    fallos = 0
    print("## Regresión AFD (L1)\n")
    print("| Cadena | Esperado | AFD original | ¿Coincide? | Descripción |")
    print("|---|---|---|---|---|")
    for w, esp, desc in CASOS_AFD:
        obt = soporte.validar("afd", w)
        ok = obt == esp
        fallos += not ok
        print(f"| `{w}` | {esp} | {obt} | {'Sí' if ok else 'No'} | {desc} |")

    print("\n## Regresión AFN (L2)\n")
    print("| Cadena | Esperado | AFN original | AFD convertido | ¿Coincide? | Descripción |")
    print("|---|---|---|---|---|---|")
    for w, esp, desc in CASOS_AFN:
        o = soporte.validar_afn_original(w)
        c = soporte.validar("afn", w)
        ok = o == esp == c
        fallos += not ok
        print(f"| `{w}` | {esp} | {o} | {c} | {'Sí' if ok else 'No'} | {desc} |")

    # Integración con el Proyecto I: mismas tablas δ que el notebook original
    m = soporte._modelos()
    afd_nuevo, afn_nuevo = m["afd"], m["afn_original"]
    estructura = [
        ("AFD: δ idéntica a la del notebook (180 parejas)",
         afd_nuevo.delta == p1.AFD["delta"] and len(afd_nuevo.delta) == 180),
        ("AFD: estados, inicial y finales idénticos",
         set(afd_nuevo.estados) == p1.AFD["estados"]
         and {afd_nuevo.inicial} == {p1.AFD["inicial"]}
         and afd_nuevo.finales == p1.AFD["aceptacion"]),
        ("AFN: δ idéntica a la del notebook (54 parejas con destino)",
         {k: set(v) for k, v in afn_nuevo.delta.items()} == p1.transiciones
         and len(afn_nuevo.delta) == 54),
        ("AFN: estados, inicial y finales idénticos",
         set(afn_nuevo.estados) == p1.estados
         and {afn_nuevo.inicial} == p1.inicial
         and afn_nuevo.finales == p1.finales),
        ("AFD original completo (verificar_completitud)",
         soporte.verificar_completitud(afd_nuevo) == []),
        ("AFD convertido completo (verificar_completitud)",
         soporte.verificar_completitud(m["afn"]) == []),
    ]
    print("\n## Integración con el Proyecto I (estructura)\n")
    print("| Comprobación | ¿Coincide? |\n|---|---|")
    for nombre, ok in estructura:
        fallos += not ok
        print(f"| {nombre} | {'Sí' if ok else 'No'} |")

    total = 0
    desacuerdos = []
    for w in cadenas_de_equivalencia():
        total += 1
        # comportamiento: ¿ACEPTA? igual que el código original del Proyecto I
        if (soporte.validar("afd", w) == ACEPTA) != p1.ejecutar(p1.AFD, w, avisar=False):
            desacuerdos.append(("AFD vs Proyecto I", w))
        if (soporte.validar_afn_original(w) == ACEPTA) != p1.leeCadena(w, avisar=False):
            desacuerdos.append(("AFN vs Proyecto I", w))
        for modelo in ("afd", "afn"):
            esp = oraculo(modelo, w)
            obt = soporte.validar(modelo, w)
            if modelo == "afn" and obt != soporte.validar_afn_original(w):
                desacuerdos.append(("AFN≠AFD conv.", w))
            if obt != esp:
                desacuerdos.append((modelo, w, esp, obt))
    fallos += len(desacuerdos)
    print(f"\n## Equivalencia\n\nCadenas comparadas: {total} (por modelo, "
          f"incluida la comparación con el código original del Proyecto I). "
          f"Desacuerdos: {len(desacuerdos)}.")
    for d in desacuerdos[:10]:
        print("  ", d)
    print("\nRESULTADO:", "TODO COINCIDE" if not fallos else f"{fallos} FALLOS")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())