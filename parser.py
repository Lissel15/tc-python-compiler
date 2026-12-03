"""Parser descendente recursivo del lenguaje TC (Proyecto II, Equipo 3).

Una función por regla de la EBNF, igual que en el transpilador de referencia:

    programa    = { sentencia } ;
    sentencia   = declaracion | salida | validacion ;
    declaracion = "let", IDENT, "=", expresion, ";" ;
    salida      = "mostrar", "(", expresion, ")", ";" ;
    validacion  = "validar", modelo, CADENA, ";" ;
    expresion   = termino, { ("+" | "-"), termino } ;
    termino     = factor, { "*", factor } ;
    factor      = NUM | IDENT | "(", expresion, ")" ;

Interfaz con el resto del compilador: parsear(tokens) -> Programa.
Solo se reporta el primer error (ErrorCompilador, etapa "sintáctico").

Decisiones:
- Las llaves { } de la EBNF son ciclos while: así no hay recursión por la
  izquierda y el AST se arma de izquierda a derecha: 8-3-1 -> ((8-3)-1).
- Los paréntesis no generan nodo: factor devuelve el AST de la subexpresión.
- Posición de cada nodo: Declaracion en su IDENT, Salida en 'mostrar',
  Validacion en 'validar', BinOp en el operador, Num y Var en su token.
- La posición de un error "se esperaba X" es la del token encontrado
  (para un ';' faltante, el primer token de lo que sigue).
- Límites para no llegar a RecursionError (que sería un traceback):
  MAX_ANIDAMIENTO paréntesis anidados y MAX_PROFUNDIDAD niveles de AST.
"""
import functools
import sys

from errores import ErrorCompilador
from nodos import Programa, Declaracion, Salida, Validacion, BinOp, Num, Var, a_sexpr

MAX_ANIDAMIENTO = 150
MAX_PROFUNDIDAD = 300

DESCRIPCION = {
    "LET": "'let'", "IDENT": "un identificador", "IGUAL": "'='", "NUM": "un número",
    "MAS": "'+'", "MENOS": "'-'", "POR": "'*'", "PUNTOYCOMA": "';'",
    "LPAREN": "'('", "RPAREN": "')'", "MOSTRAR": "'mostrar'", "VALIDAR": "'validar'",
    "AFD": "'afd'", "AFN": "'afn'", "CADENA": "una cadena", "EOF": "el fin de la entrada",
}


def _rastreado(regla):
    """Si hay traza activa, registra entrada y retorno de cada regla."""
    nombre = regla.__name__

    @functools.wraps(regla)
    def envoltura(self, *args):
        if self.traza is None:
            return regla(self, *args)
        self.altura += 1
        self.altura_max = max(self.altura_max, self.altura)
        sangria = "  " * (self.altura - 1)
        t = self.actual()
        visto = "EOF" if t.tipo == "EOF" else repr(t.lexema)
        self.traza.append(f"{sangria}→ {nombre:<10} pila={self.altura}  token={visto}")
        resultado = regla(self, *args)
        if isinstance(resultado, Programa):
            resumen = f"Programa de {len(resultado.sentencias)} sentencia(s)"
        else:
            resumen = a_sexpr(resultado)
        self.traza.append(f"{sangria}← {nombre:<10} {resumen}")
        self.altura -= 1
        return resultado
    return envoltura


class Parser:
    def __init__(self, tokens, traza=None):
        self.tokens = tokens
        self.pos = 0
        self.anidamiento = 0      # paréntesis abiertos en este momento
        self.prof = {}            # id(BinOp) -> profundidad del subárbol
        self.traza = traza        # lista de líneas, o None si no se traza
        self.altura = 0           # llamadas activas (altura de la pila)
        self.altura_max = 0

    # --- acceso a tokens -------------------------------------------------
    def actual(self):
        return self.tokens[self.pos]

    def consumir(self):
        t = self.tokens[self.pos]
        if t.tipo != "EOF":
            self.pos += 1
        return t

    def error(self, token, motivo):
        return ErrorCompilador("sintáctico", token.linea, token.columna, motivo)

    def error_esperaba(self, esperado, token):
        encontrado = DESCRIPCION["EOF"] if token.tipo == "EOF" else repr(token.lexema)
        return self.error(token, f"se esperaba {esperado} pero se encontró {encontrado}")

    def esperar(self, tipo):
        t = self.actual()
        if t.tipo != tipo:
            raise self.error_esperaba(DESCRIPCION[tipo], t)
        return self.consumir()

    def binop(self, op, izq, der):
        """Crea la operación y vigila la profundidad del AST."""
        p = 1 + max(self.prof.get(id(izq), 0), self.prof.get(id(der), 0))
        if p > MAX_PROFUNDIDAD:
            raise self.error(op, f"expresión demasiado larga o anidada "
                                 f"(límite {MAX_PROFUNDIDAD} niveles de AST)")
        n = BinOp(op.lexema, izq, der, op.linea, op.columna)
        self.prof[id(n)] = p
        return n

    # --- reglas de la gramática -----------------------------------------
    @_rastreado
    def programa(self):
        sentencias = []
        while self.actual().tipo != "EOF":
            sentencias.append(self.sentencia())
        self.esperar("EOF")       # la entrada se consume completa
        return Programa(sentencias)

    @_rastreado
    def sentencia(self):
        t = self.actual()
        if t.tipo == "LET":
            return self.declaracion()
        if t.tipo == "MOSTRAR":
            return self.salida()
        if t.tipo == "VALIDAR":
            return self.validacion()
        raise self.error_esperaba("'let', 'mostrar' o 'validar'", t)

    @_rastreado
    def declaracion(self):
        self.esperar("LET")
        nombre = self.esperar("IDENT")
        self.esperar("IGUAL")
        expr = self.expresion()
        self.esperar("PUNTOYCOMA")
        return Declaracion(nombre.lexema, expr, nombre.linea, nombre.columna)

    @_rastreado
    def salida(self):
        kw = self.esperar("MOSTRAR")
        self.esperar("LPAREN")
        expr = self.expresion()
        self.esperar("RPAREN")
        self.esperar("PUNTOYCOMA")
        return Salida(expr, kw.linea, kw.columna)

    @_rastreado
    def validacion(self):
        kw = self.esperar("VALIDAR")
        modelo = self.actual()
        if modelo.tipo not in ("AFD", "AFN"):
            raise self.error_esperaba("'afd' o 'afn'", modelo)
        self.consumir()
        cadena = self.esperar("CADENA")
        self.esperar("PUNTOYCOMA")
        return Validacion(modelo.lexema, cadena.valor, kw.linea, kw.columna)

    @_rastreado
    def expresion(self):
        n = self.termino()
        while self.actual().tipo in ("MAS", "MENOS"):
            op = self.consumir()
            n = self.binop(op, n, self.termino())     # acumula a la izquierda
        return n

    @_rastreado
    def termino(self):
        n = self.factor()
        while self.actual().tipo == "POR":
            op = self.consumir()
            n = self.binop(op, n, self.factor())
        return n

    @_rastreado
    def factor(self):
        t = self.actual()
        if t.tipo == "NUM":
            self.consumir()
            return Num(t.valor, t.linea, t.columna)
        if t.tipo == "IDENT":
            self.consumir()
            return Var(t.lexema, t.linea, t.columna)
        if t.tipo == "LPAREN":
            if self.anidamiento >= MAX_ANIDAMIENTO:
                raise self.error(t, f"demasiados paréntesis anidados "
                                    f"(límite {MAX_ANIDAMIENTO})")
            self.consumir()
            self.anidamiento += 1
            interna = self.expresion()
            self.anidamiento -= 1
            self.esperar("RPAREN")
            return interna                            # sin nodo para ( )
        raise self.error_esperaba("un número, un identificador o '('", t)


def parsear(tokens, traza=None):
    """Interfaz del compilador: lista de tokens (con EOF) -> Programa."""
    return Parser(tokens, traza).programa()


# --- presentación -------------------------------------------------------
def a_arbol(n, nivel=0):
    """AST con sangrías (una línea por nodo), como dump_node del transpilador."""
    pad = "  " * nivel
    if isinstance(n, Programa):
        return "\n".join([pad + "Programa"] + [a_arbol(s, nivel + 1) for s in n.sentencias])
    if isinstance(n, Declaracion):
        return pad + f"Declaracion({n.nombre})\n" + a_arbol(n.expr, nivel + 1)
    if isinstance(n, Salida):
        return pad + "Salida\n" + a_arbol(n.expr, nivel + 1)
    if isinstance(n, Validacion):
        return pad + f"Validacion({n.modelo}, {n.cadena!r})"
    if isinstance(n, BinOp):
        return (pad + f"BinOp({n.op})\n" + a_arbol(n.izq, nivel + 1) + "\n"
                + a_arbol(n.der, nivel + 1))
    if isinstance(n, Num):
        return pad + f"Num({n.valor})"
    if isinstance(n, Var):
        return pad + f"Var({n.nombre})"
    raise TypeError(f"nodo desconocido: {n!r}")


def trazar_expresion(texto):
    """Traza de llamadas y retornos al analizar solo una expresión."""
    from lexer import tokenizar
    p = Parser(tokenizar(texto), traza=[])
    n = p.expresion()
    p.esperar("EOF")
    return n, p.traza, p.altura_max


def main(argv):
    uso = ("Uso: python parser.py archivo.tc [--ast] [--sexpr] [--traza]\n"
           "     python parser.py --expr \"2 * (3 + (4 - 1))\"   (traza de una expresión)")
    if len(argv) < 2:
        print(uso)
        return 2
    from lexer import tokenizar
    try:
        if argv[1] == "--expr":
            n, traza, alto = trazar_expresion(argv[2])
            print("\n".join(traza))
            print(f"\nAST: {a_sexpr(n)}\nAltura máxima de la pila: {alto}")
            return 0
        with open(argv[1], encoding="utf-8") as f:
            tokens = tokenizar(f.read())
        traza = [] if "--traza" in argv else None
        programa = parsear(tokens, traza)
    except ErrorCompilador as e:
        print(e, file=sys.stderr)
        return 1
    if traza is not None:
        print("\n".join(traza))
    if "--ast" in argv:
        print(a_arbol(programa))
    if "--sexpr" in argv:
        print(a_sexpr(programa))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))