import json
import sys
from pathlib import Path

DIR_AUTOMATAS = Path(__file__).resolve().parent / "automatas"

ACEPTA = "ACEPTA"
RECHAZA = "RECHAZA"
FUERA_DEL_ALFABETO = "FUERA_DEL_ALFABETO"


def primer_simbolo_ajeno(cadena, alfabeto):
    """
    Diagnóstico adaptado de mensaje_alfabeto() del Proyecto I: devuelve
    (posición, símbolo) del primer símbolo fuera del alfabeto, o None.
    """
    for i, c in enumerate(cadena):
        if c not in alfabeto:
            return i, c
    return None


def verificar_completitud(afd):
    """
    Verificador de completitud que el notebook del Proyecto I anunciaba (su
    celda 10 repetía el código de la traza). Comprueba que delta esté definida
    en las |Q| x |Σ| parejas y que todo destino sea un estado del AFD.
    Devuelve la lista de problemas (vacía si el AFD es completo).
    """
    problemas = []
    for e in afd.estados:
        for a in afd.alfabeto:
            if (e, a) not in afd.delta:
                problemas.append(f"falta delta({e}, {a})")
            elif afd.delta[(e, a)] not in afd.estados:
                problemas.append(f"destino inválido en delta({e}, {a})")
    if afd.inicial not in afd.estados:
        problemas.append("estado inicial inexistente")
    if not afd.finales <= set(afd.estados):
        problemas.append("estado final inexistente")
    return problemas


# AFD (delta total; lo que el JSON no lista va al estado trampa)
class AFD:
    def __init__(self, nombre, alfabeto, estados, inicial, finales, delta,
                 trampa=None):
        self.nombre = nombre
        self.alfabeto = list(alfabeto)
        self._sigma = set(alfabeto)
        self.estados = list(estados)
        self.inicial = inicial
        self.finales = set(finales)
        self.delta = delta            # {(estado, simbolo): estado}, total
        self.trampa = trampa

    @classmethod
    def desde_dict(cls, d):
        alf, trampa = list(d["alfabeto"]), d.get("trampa")
        estados = list(d["estados"])
        for e, fila in d["transiciones"].items():
            if e not in estados:
                raise ValueError(f"estado desconocido en transiciones: {e}")
            for a, destino in fila.items():
                if a not in alf or destino not in estados:
                    raise ValueError(f"transición inválida: {e},{a}->{destino}")
        delta = {}
        for e in estados:
            for a in alf:
                delta[(e, a)] = d["transiciones"].get(e, {}).get(a, trampa)
        if None in delta.values():
            raise ValueError("faltan transiciones y no hay estado trampa")
        return cls(d["nombre"], alf, estados, d["inicial"], d["finales"],
                   delta, trampa)

    def acepta(self, w):
        """Supone que w está sobre el alfabeto."""
        e = self.inicial
        for c in w:
            e = self.delta[(e, c)]
        return e in self.finales

    def categoria(self, w):
        if any(c not in self._sigma for c in w):
            return FUERA_DEL_ALFABETO
        return ACEPTA if self.acepta(w) else RECHAZA


# AFN (sin transiciones vacías, como en el Proyecto I)
class AFN:
    def __init__(self, nombre, alfabeto, estados, inicial, finales, delta):
        self.nombre = nombre
        self.alfabeto = list(alfabeto)
        self._sigma = set(alfabeto)
        self.estados = list(estados)
        self.orden = {e: i for i, e in enumerate(self.estados)}
        self.inicial = inicial
        self.finales = set(finales)
        self.delta = delta            # {(estado, simbolo): frozenset}

    @classmethod
    def desde_dict(cls, d):
        alf, estados = list(d["alfabeto"]), list(d["estados"])
        delta = {}
        for e, fila in d["transiciones"].items():
            if e not in estados:
                raise ValueError(f"estado desconocido en transiciones: {e}")
            for a, destinos in fila.items():
                if a not in alf or any(q not in estados for q in destinos):
                    raise ValueError(f"transición inválida: {e},{a}")
                delta[(e, a)] = frozenset(destinos)
        return cls(d["nombre"], alf, estados, d["inicial"], d["finales"], delta)

    def traza(self, w):
        """Conjuntos de estados activos tras cada símbolo (incluye el inicial)."""
        actual = frozenset({self.inicial})
        pasos = [actual]
        for c in w:
            actual = frozenset().union(
                *[self.delta.get((q, c), frozenset()) for q in actual])
            pasos.append(actual)
        return pasos

    def acepta(self, w):
        return bool(self.traza(w)[-1] & self.finales)

    def categoria(self, w):
        if any(c not in self._sigma for c in w):
            return FUERA_DEL_ALFABETO
        return ACEPTA if self.acepta(w) else RECHAZA


# Conversión AFN -> AFD (algoritmo de subconjuntos, solo estados alcanzables)
def afn_a_afd(afn):
    """
    Devuelve (afd, correspondencia). correspondencia: {nombre_estado: lista
    ordenada de estados del AFN}. El estado vacío se llama 'qT' (trampa) y
    se completan todas las transiciones sobre el alfabeto.
    No se implementan clausuras ε: el AFN del Proyecto I no tiene
    transiciones vacías.
    """
    inicio = frozenset({afn.inicial})
    orden = [inicio]
    visto = {inicio}
    delta_conj = {}
    i = 0
    while i < len(orden):                      # búsqueda en anchura
        S = orden[i]
        i += 1
        for a in afn.alfabeto:
            T = frozenset().union(
                *[afn.delta.get((q, a), frozenset()) for q in S])
            delta_conj[(S, a)] = T
            if T not in visto:
                visto.add(T)
                orden.append(T)

    nombre, n = {}, 0
    for S in orden:
        if S:
            nombre[S] = f"S{n}"
            n += 1
        else:
            nombre[S] = "qT"
    trampa = "qT" if frozenset() in nombre else None

    estados = [nombre[S] for S in orden]
    delta = {(nombre[S], a): nombre[delta_conj[(S, a)]]
             for S in orden for a in afn.alfabeto}
    finales = [nombre[S] for S in orden if S & afn.finales]
    afd = AFD(afn.nombre + " (convertido a AFD)", afn.alfabeto, estados,
              nombre[inicio], finales, delta, trampa)
    corr = {nombre[S]: sorted(S, key=afn.orden.get) for S in orden}
    return afd, corr



# Carga de datos y función de validación
def _leer(nombre_archivo):
    with open(DIR_AUTOMATAS / nombre_archivo, encoding="utf-8") as f:
        return json.load(f)


_MODELOS = {}


def _modelos():
    if not _MODELOS:
        afn = AFN.desde_dict(_leer("afn_l2.json"))
        afd_conv, corr = afn_a_afd(afn)
        _MODELOS.update({
            "afd": AFD.desde_dict(_leer("afd_l1.json")),  # AFD original
            "afn": afd_conv,           # validar afn usa el AFD convertido
            "afn_original": afn,       # solo para comparar en pruebas
            "correspondencia": corr,
        })
    return _MODELOS


def validar(modelo, cadena):
    """Devuelve 'ACEPTA', 'RECHAZA' o 'FUERA_DEL_ALFABETO'."""
    if modelo not in ("afd", "afn"):
        raise ValueError(f"modelo desconocido: {modelo!r}")
    return _modelos()[modelo].categoria(cadena)


def validar_afn_original(cadena):
    """Simula el AFN original (para comparar con el AFD convertido)."""
    return _modelos()["afn_original"].categoria(cadena)


# Salida de datos y tablas para el reporte
def volcar_json(ruta, meta, transiciones):
    """JSON legible: una línea por estado."""
    lineas = ["{"]
    for k, v in meta.items():
        lineas.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},")
    lineas.append('  "transiciones": {')
    items = list(transiciones.items())
    for i, (e, fila) in enumerate(items):
        coma = "," if i < len(items) - 1 else ""
        lineas.append(f"    {json.dumps(e)}: "
                      f"{json.dumps(fila, ensure_ascii=False)}{coma}")
    lineas += ["  }", "}"]
    Path(ruta).write_text("\n".join(lineas) + "\n", encoding="utf-8")


def exportar_afd_convertido(ruta=None):
    afd, corr = afn_a_afd(_modelos()["afn_original"])
    trans = {e: {a: afd.delta[(e, a)] for a in afd.alfabeto}
             for e in afd.estados}
    meta = {"nombre": afd.nombre, "alfabeto": afd.alfabeto,
            "estados": afd.estados, "inicial": afd.inicial,
            "finales": sorted(afd.finales), "trampa": afd.trampa,
            "correspondencia": corr}
    ruta = ruta or DIR_AUTOMATAS / "afd_l2_convertido.json"
    volcar_json(ruta, meta, trans)
    return ruta


def _tabla_md(filas, alfabeto):
    """Fusiona columnas idénticas (p. ej. los dígitos que se comportan igual)."""
    columnas = {}
    for a in alfabeto:
        firma = tuple(celdas[a] for _, celdas in filas)
        columnas.setdefault(firma, []).append(a)
    cols = list(columnas.items())
    out = ["| Estado | " + " | ".join(",".join(s) for _, s in cols) + " |",
           "|---|" + "---|" * len(cols)]
    for i, (etiqueta, _) in enumerate(filas):
        out.append(f"| {etiqueta} | " + " | ".join(f[i] for f, _ in cols) + " |")
    return "\n".join(out)


def _conj(S):
    return "{" + ", ".join(S) + "}" if S else "∅"


def informe_conversion_md():
    afn = _modelos()["afn_original"]
    afd, corr = afn_a_afd(afn)

    def etiqueta(e, inicial, finales):
        return ("→" if e == inicial else "") + ("*" if e in finales else "") \
            + (" " if e == inicial or e in finales else "") + e

    filas_afn = [(etiqueta(q, afn.inicial, afn.finales),
                  {a: _conj(sorted(afn.delta.get((q, a), frozenset()),
                                   key=afn.orden.get))
                   for a in afn.alfabeto}) for q in afn.estados]
    filas_afd = [(etiqueta(e, afd.inicial, afd.finales),
                  {a: afd.delta[(e, a)] for a in afd.alfabeto})
                 for e in afd.estados]

    out = [f"### Tabla de transición del AFN original ({len(afn.estados)} estados)",
           _tabla_md(filas_afn, afn.alfabeto), "",
           f"### Tabla de transición del AFD convertido ({len(afd.estados)} "
           f"estados alcanzables)",
           _tabla_md(filas_afd, afd.alfabeto), "",
           "### Correspondencia de estados (nuevo estado = conjunto de estados "
           "del AFN)",
           "| Estado del AFD | Conjunto del AFN | ¿Final? |", "|---|---|---|"]
    for e in afd.estados:
        marca = "inicio" if e == afd.inicial else ""
        fin = "sí" if e in afd.finales else "no"
        out.append(f"| {e} | {_conj(corr[e])} | {fin}"
                   f"{' (inicio)' if marca else ''} |")
    out += ["",
            f"Subconjuntos alcanzables: {len(afd.estados)} de "
            f"2^{len(afn.estados)} = {2 ** len(afn.estados)} posibles.",
            f"Estado inicial: {afd.inicial} = {_conj(corr[afd.inicial])}. "
            f"Finales: {', '.join(sorted(afd.finales))}. "
            f"Estado trampa: {afd.trampa} = ∅."]
    return "\n".join(out)


def main(argv):
    if len(argv) >= 2 and argv[1] == "--subconjuntos":
        print(informe_conversion_md())
    elif len(argv) >= 2 and argv[1] == "--exportar":
        print("Escrito:", exportar_afd_convertido())
    elif len(argv) == 4 and argv[1] == "--validar":
        res = validar(argv[2], argv[3])
        print(res)
        if res == FUERA_DEL_ALFABETO:
            i, c = primer_simbolo_ajeno(argv[3], _modelos()[argv[2]]._sigma)
            print(f"  (primer símbolo ajeno: {c!r} en la posición {i})")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))