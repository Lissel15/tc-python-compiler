class ErrorCompilador(Exception):
    def __init__(self, etapa, linea, columna, motivo):
        super().__init__(motivo)
        self.etapa = etapa
        self.linea = linea
        self.columna = columna
        self.motivo = motivo

    def __str__(self):
        return (f"Error {self.etapa} [línea {self.linea}, "
                f"columna {self.columna}]: {self.motivo}")