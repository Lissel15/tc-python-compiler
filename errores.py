"""Error único del compilador (acuerdo con David y Mafa)."""


class ErrorCompilador(Exception):
    """etapa en {"léxico", "sintáctico", "semántico"}; línea y columna desde 1."""

    def __init__(self, etapa, linea, columna, motivo):
        super().__init__(motivo)
        self.etapa = etapa
        self.linea = linea
        self.columna = columna
        self.motivo = motivo

    def __str__(self):
        return (f"Error {self.etapa} [línea {self.linea}, "
                f"columna {self.columna}]: {self.motivo}")
