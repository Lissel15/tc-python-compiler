# Compilador TC -> Python (Proyecto II, Equipo 03)
#
# Uso rapido:
#   make            compila ejemplos/demo.tc y ejecuta el programa generado
#   make test       corre todas las pruebas del compilador
#   make ayuda      lista los objetivos
#
# Si en tu equipo el interprete se llama "python", usa:  make PYTHON=python

PYTHON ?= python3
FUENTE ?= ejemplos/demo.tc
SALIDA ?= salida.py
NOMBRE ?= Equipo03_ProyectoII

.PHONY: all compilar ejecutar inspeccionar ejemplo test regresion medir verificar \
        zip probar-zip limpiar ayuda

all: ejecutar

# python compilador.py ejemplos/demo.tc -o salida.py
compilar:
	$(PYTHON) compilador.py $(FUENTE) -o $(SALIDA)

# python salida.py
ejecutar: compilar
	$(PYTHON) $(SALIDA)

# Muestra tokens, AST y tabla de simbolos del programa fuente
inspeccionar:
	$(PYTHON) compilador.py $(FUENTE) --tokens --ast --simbolos -o $(SALIDA)

# Genera el codigo de ejemplo de la entrega: salida_demo.py (se queda en la raiz,
# junto a soporte.py, para poder ejecutarse con "python salida_demo.py") y
# ejemplos/demo_evidencia.txt con tokens, AST, tabla de simbolos y la salida.
ejemplo:
	$(PYTHON) compilador.py ejemplos/demo.tc --tokens --ast --simbolos -o salida_demo.py > ejemplos/demo_evidencia.txt
	@echo "== Salida del programa ==" >> ejemplos/demo_evidencia.txt
	$(PYTHON) salida_demo.py >> ejemplos/demo_evidencia.txt
	@echo "Generados: salida_demo.py y ejemplos/demo_evidencia.txt"

# Pruebas del compilador (validos, errores lexicos/sintacticos/semanticos,
# fuera del alfabeto) y equivalencia AFN original = AFD convertido
test:
	$(PYTHON) tests/run_tests.py

# Pruebas de regresion del Proyecto I (AFD y AFN originales vs integrados)
regresion:
	$(PYTHON) pruebas_regresion.py

# Mediciones de compilacion y ejecucion para tres tamanos (mediana de 5 corridas)
medir:
	$(PYTHON) tests/medir.py

# Todo lo verificable: pruebas del compilador y regresion
verificar: test regresion

# Arma $(NOMBRE).zip con todo el proyecto (dentro de la carpeta $(NOMBRE)/).
# Incluye salida.py si existe (genéralo antes con "make compilar").
# Excluye .git, caches, .DS_Store y zips anteriores.
zip:
	rm -rf .empaque $(NOMBRE).zip
	mkdir -p .empaque/$(NOMBRE)
	tar --exclude='./.git' --exclude='./.empaque' --exclude='*.zip' \
	    --exclude='.DS_Store' --exclude='__pycache__' --exclude='*.pyc' \
	    -cf - . | tar -xf - -C .empaque/$(NOMBRE)
	cd .empaque && zip -qr ../$(NOMBRE).zip $(NOMBRE)
	rm -rf .empaque
	@echo "Creado $(NOMBRE).zip"

# Extrae el ZIP en una carpeta temporal nueva y repite compilacion, ejecucion,
# pruebas y regresion desde ahi (la comprobacion que pide el PDF antes de entregar)
probar-zip: zip
	@d=$$(mktemp -d); trap 'rm -rf $$d' EXIT; \
	unzip -q $(NOMBRE).zip -d $$d && cd $$d/$(NOMBRE) && \
	$(PYTHON) compilador.py ejemplos/demo.tc -o salida.py && \
	$(PYTHON) salida.py && \
	$(PYTHON) tests/run_tests.py | tail -1 && \
	$(PYTHON) pruebas_regresion.py | tail -1 && \
	echo "ZIP verificado desde una carpeta nueva"

# Borra el .py generado y las cache de Python
limpiar:
	rm -f $(SALIDA)
	rm -rf __pycache__ tests/__pycache__

ayuda:
	@echo "make             compila $(FUENTE) y ejecuta el programa generado"
	@echo "make compilar    genera $(SALIDA) (FUENTE=archivo.tc SALIDA=archivo.py)"
	@echo "make ejecutar    compila y ejecuta"
	@echo "make inspeccionar  muestra tokens, AST y tabla de simbolos"
	@echo "make ejemplo     genera salida_demo.py y ejemplos/demo_evidencia.txt"
	@echo "make test        pruebas del compilador"
	@echo "make regresion   regresion del Proyecto I"
	@echo "make verificar   test + regresion"
	@echo "make medir       mediciones de compilacion y ejecucion"
	@echo "make zip         arma $(NOMBRE).zip"
	@echo "make probar-zip  arma el ZIP y lo prueba en una carpeta nueva"
	@echo "make limpiar     borra $(SALIDA) y cache"