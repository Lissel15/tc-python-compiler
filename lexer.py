import sys
from dataclasses import dataclass

from errores import ErrorCompilador

TRAMPA = "qT"  # estado trampa, igual que en el AFD del Proyecto I

# Errores y tokens
def _error(motivo, linea, columna):
    """Error de la etapa léxica (ErrorCompilador con etapa 'léxico')."""
    return ErrorCompilador("léxico", linea, columna, motivo)


@dataclass(frozen=True)
class Token:
    tipo: str
    lexema: str          # texto exacto del fuente (con comillas en CADENA)
    valor: object        # NUM: int(lexema); CADENA: contenido con escapes
    #                      ya resueltos; los demás tokens: None
    linea: int           # desde 1
    columna: int         # desde 1


# Clasificación de caracteres (solo ASCII)
def es_letra(c):
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def es_digito(c):
    return "0" <= c <= "9"


def clasificar_ident(c):
    if es_letra(c):
        return "letra"
    if es_digito(c):
        return "digito"
    if c == "_":
        return "guion"
    return "otro"


def clasificar_num(c):
    return "digito" if es_digito(c) else "otro"


# Motor AFD (adaptación del simulador determinista del Proyecto I)
class AFD:
    def __init__(self, nombre, inicial, finales, delta, clasificar):
        self.nombre = nombre
        self.inicial = inicial
        self.finales = set(finales)
        self.delta = delta            # {(estado, clase): estado}
        self.clasificar = clasificar  # carácter -> clase de entrada

    def paso(self, estado, c):
        """delta(estado, c); lo que no está en la tabla va a la trampa."""
        return self.delta.get((estado, self.clasificar(c)), TRAMPA)

    def reconocer_prefijo(self, texto, i):
        """
        Recorre la tabla desde texto[i] con máxima coincidencia: devuelve
        la posición (exclusiva) donde termina el prefijo aceptado más largo,
        o -1 si ningún prefijo es aceptado. Cada carácter se consulta una vez.
        """
        estado = self.inicial
        ultimo = i if estado in self.finales else -1
        j = i
        while j < len(texto):
            estado = self.paso(estado, texto[j])
            if estado == TRAMPA:
                break
            j += 1
            if estado in self.finales:
                ultimo = j
        return ultimo

    def tabla_como_texto(self):
        """Tabla de transición legible (para el reporte)."""
        clases = sorted({c for (_, c) in self.delta})
        estados = sorted({e for (e, _) in self.delta} |
                         set(self.delta.values()) | {self.inicial})
        filas = ["Estado | " + " | ".join(clases)]
        for e in estados:
            marca = ("→" if e == self.inicial else "") + \
                    ("*" if e in self.finales else "")
            celdas = [self.delta.get((e, c), TRAMPA) for c in clases]
            filas.append(f"{marca}{e} | " + " | ".join(celdas))
        return "\n".join(filas)


# AFD de IDENT: letra (letra | dígito | _)*
AFD_IDENT = AFD(
    "IDENT", "q0", {"q1"},
    {("q0", "letra"): "q1",
     ("q1", "letra"): "q1",
     ("q1", "digito"): "q1",
     ("q1", "guion"): "q1"},
    clasificar_ident,
)

# AFD de NUM: dígito+
AFD_NUM = AFD(
    "NUM", "q0", {"q1"},
    {("q0", "digito"): "q1",
     ("q1", "digito"): "q1"},
    clasificar_num,
)

# Tablas de apoyo
PALABRAS_RESERVADAS = {
    "let": "LET",
    "mostrar": "MOSTRAR",
    "validar": "VALIDAR",
    "afd": "AFD",
    "afn": "AFN",
}

SIMBOLOS = {
    "=": "IGUAL",
    ";": "PUNTOYCOMA",
    "(": "LPAREN",
    ")": "RPAREN",
    "+": "MAS",
    "-": "MENOS",
    "*": "POR",
}

ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r"}

ESPACIOS = " \t\r"  # el salto de línea se trata aparte (cambia la línea)

# Lectura de cadenas (recorrido explícito)
def leer_cadena(fuente, i, linea, columna):
    """
    fuente[i] es la comilla de apertura. Devuelve (valor, fin), con fin la
    posición siguiente a la comilla de cierre. Interpreta \\" \\\\ \\n \\t \\r.
    """
    n = len(fuente)
    partes = []
    j = i + 1
    while True:
        col_j = columna + (j - i)  # columna del carácter fuente[j]
        if j >= n:
            raise _error("cadena sin cerrar (falta la comilla de cierre)",
                              linea, columna)
        c = fuente[j]
        if c == '"':
            return "".join(partes), j + 1
        if c == "\n":
            raise _error("salto de línea dentro de una cadena",
                              linea, col_j)
        if c == "\\":
            if j + 1 >= n:
                raise _error(
                    "cadena sin cerrar (falta la comilla de cierre)",
                    linea, columna)
            e = fuente[j + 1]
            if e not in ESCAPES:
                raise _error(f"escape inválido '\\{e}'", linea, col_j)
            partes.append(ESCAPES[e])
            j += 2
        elif not c.isprintable():
            raise _error(
                f"carácter no imprimible (U+{ord(c):04X}) dentro de la cadena",
                linea, col_j)
        else:
            partes.append(c)
            j += 1


# Tokenizador
def tokenizar(fuente):
    """Devuelve la lista de tokens (con EOF al final) o lanza ErrorCompilador."""
    tokens = []
    i, n = 0, len(fuente)
    linea, col = 1, 1

    while i < n:
        c = fuente[i]

        # Espacios y saltos de línea
        if c == "\n":
            i += 1
            linea += 1
            col = 1
            continue
        if c in ESPACIOS:
            i += 1
            col += 1
            continue

        # Identificadores y palabras reservadas (palabra completa primero)
        if es_letra(c):
            fin = AFD_IDENT.reconocer_prefijo(fuente, i)
            lexema = fuente[i:fin]
            tipo = PALABRAS_RESERVADAS.get(lexema, "IDENT")
            tokens.append(Token(tipo, lexema, None, linea, col))
            col += fin - i
            i = fin
            continue

        # Números (base diez, ceros iniciales permitidos)
        if es_digito(c):
            fin = AFD_NUM.reconocer_prefijo(fuente, i)
            lexema = fuente[i:fin]
            tokens.append(Token("NUM", lexema, int(lexema, 10), linea, col))
            col += fin - i
            i = fin
            continue

        # Cadenas
        if c == '"':
            valor, fin = leer_cadena(fuente, i, linea, col)
            tokens.append(Token("CADENA", fuente[i:fin], valor, linea, col))
            col += fin - i
            i = fin
            continue

        # Símbolos simples (consulta directa)
        if c in SIMBOLOS:
            tokens.append(Token(SIMBOLOS[c], c, None, linea, col))
            i += 1
            col += 1
            continue

        # Cualquier otro carácter es error: nunca se descarta en silencio
        raise _error(f"carácter {c!r} no válido", linea, col)

    tokens.append(Token("EOF", "", None, linea, col))
    return tokens



# Presentación (opción --tokens)
def formatear_tokens(tokens):
    filas = [f"{'LÍNEA:COL':<10} {'TIPO':<12} LEXEMA"]
    for t in tokens:
        filas.append(f"{t.linea}:{t.columna:<8} {t.tipo:<12} {t.lexema!r}")
    return "\n".join(filas)


def main(argv):
    if len(argv) < 2:
        print("Uso: python lexer.py archivo.tc [--tokens]")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        fuente = f.read()
    try:
        tokens = tokenizar(fuente)
    except ErrorCompilador as e:
        print(e, file=sys.stderr)
        return 1
    if "--tokens" in argv:
        print(formatear_tokens(tokens))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
