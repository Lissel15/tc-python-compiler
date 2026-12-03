"""Módulo de apoyo: autómatas del Proyecto I y validar(modelo, cadena).

- AFD de L1 y AFN de L2 se cargan de automatas/*.json (ruta relativa a __file__).
- validar("afd", c) usa el AFD de L1 sin modificarlo.
- validar("afn", c) usa el AFD que resulta de convertir el AFN de L2 por subconjuntos.
- FUERA_DEL_ALFABETO se decide al ejecutar: se revisa la cadena completa
  contra Σ ANTES de simular. La cadena vacía está sobre Σ, así que da RECHAZA.
"""
import json
import os
from collections import deque

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "automatas")


def _cargar(nombre):
    with open(os.path.join(_DIR, nombre), encoding="utf-8") as f:
        return json.load(f)


class AFD:
    def __init__(self, estados, alfabeto, inicial, finales, transiciones):
        self.estados, self.alfabeto = list(estados), list(alfabeto)
        self.inicial, self.finales = inicial, set(finales)
        self.delta = transiciones            # {estado: {símbolo: estado}}

    def fuera_del_alfabeto(self, cadena):
        return any(c not in self.alfabeto for c in cadena)

    def acepta(self, cadena):
        e = self.inicial
        for c in cadena:
            e = self.delta[e][c]
        return e in self.finales

    def categoria(self, cadena):
        if self.fuera_del_alfabeto(cadena):
            return "FUERA_DEL_ALFABETO"
        return "ACEPTA" if self.acepta(cadena) else "RECHAZA"


class AFN:
    def __init__(self, estados, alfabeto, inicial, finales, transiciones):
        self.estados, self.alfabeto = list(estados), list(alfabeto)
        self.inicial, self.finales = inicial, set(finales)
        self.delta = transiciones            # {estado: {símbolo: [estados]}}

    def acepta(self, cadena):
        """Simulación con conjunto de estados activos."""
        activos = {self.inicial}
        for c in cadena:
            activos = {d for q in activos for d in self.delta[q].get(c, [])}
            if not activos:
                return False
        return bool(activos & self.finales)


def verificar_completitud(afd):
    """Comprueba las |Q|x|Σ| parejas y que todo destino exista."""
    q = set(afd.estados)
    faltantes = [(e, a) for e in afd.estados for a in afd.alfabeto
                 if a not in afd.delta.get(e, {})]
    fuera = [(e, a, d) for e in afd.delta for a, d in afd.delta[e].items()
             if d not in q]
    assert not faltantes and not fuera, f"AFD incompleto: {faltantes} {fuera}"
    return len(afd.estados) * len(afd.alfabeto)


def afn_a_afd(afn):
    """Conversión por subconjuntos (sin transiciones vacías).

    Solo se generan los subconjuntos alcanzables; el conjunto vacío es el
    estado trampa qT. Los estados se numeran S0, S1, ... en orden de descubrimiento.
    Devuelve (afd, correspondencia {nombre: subconjunto ordenado}).
    """
    inicio = frozenset([afn.inicial])
    nombres = {inicio: "S0"}
    cola, trans = deque([inicio]), {}
    vacio = frozenset()
    usa_trampa = False
    while cola:
        S = cola.popleft()
        fila = {}
        for a in afn.alfabeto:
            T = frozenset(d for q in S for d in afn.delta[q].get(a, []))
            if not T:
                T, usa_trampa = vacio, True
            elif T not in nombres:
                nombres[T] = f"S{len(nombres)}"
                cola.append(T)
            fila[a] = T
        trans[S] = fila
    if usa_trampa:
        nombres[vacio] = "qT"
        trans[vacio] = {a: vacio for a in afn.alfabeto}
    nom = lambda s: nombres[s]
    delta = {nom(S): {a: nom(T) for a, T in f.items()} for S, f in trans.items()}
    finales = [nom(S) for S in nombres if S & afn.finales]
    afd = AFD(list(delta), afn.alfabeto, "S0", finales, delta)
    corr = {nom(S): sorted(S) for S in nombres}
    return afd, corr


_cache = {}


def _modelos():
    if not _cache:
        d, n = _cargar("afd_l1.json"), _cargar("afn_l2.json")
        _cache["afd"] = AFD(d["estados"], d["alfabeto"], d["inicial"],
                            d["finales"], d["transiciones"])
        _cache["afn_original"] = AFN(n["estados"], n["alfabeto"], n["inicial"],
                                     n["finales"], n["transiciones"])
        _cache["afn"], _cache["correspondencia"] = afn_a_afd(_cache["afn_original"])
    return _cache


def validar(modelo, cadena):
    """Devuelve "ACEPTA", "RECHAZA" o "FUERA_DEL_ALFABETO"."""
    m = _modelos()
    if modelo not in ("afd", "afn"):
        raise ValueError(f"modelo desconocido: {modelo!r}")
    return m[modelo].categoria(cadena)


def validar_afn_original(cadena):
    """Misma categoría, pero simulando el AFN original (para comparar)."""
    m = _modelos()
    afn = m["afn_original"]
    if any(c not in afn.alfabeto for c in cadena):
        return "FUERA_DEL_ALFABETO"
    return "ACEPTA" if afn.acepta(cadena) else "RECHAZA"
