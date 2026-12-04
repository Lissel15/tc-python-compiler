#!/usr/bin/env python3
"""Corre todas las pruebas: python tests/run_tests.py

- tests/validos/*.tc: se compilan, se ejecuta el .py generado como subproceso y se
  compara su salida con el .esperado.
- tests/errores_*/*.tc (léxicos, sintácticos y semánticos): deben fallar con código 1, sin traceback, sin
  escribir el .py, y con la etapa:línea:columna del .esperado (escrito antes de ejecutar).
- Equivalencia: AFN original vs AFD convertido (y chequeo de completitud).
"""
import glob, itertools, os, re, subprocess, sys, tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
COMP = os.path.join(RAIZ, "compilador.py")
fallos, total = 0, 0


def check(nombre, ok, detalle=""):
    global fallos, total
    total += 1
    print(("OK    " if ok else "FALLA ") + nombre + ("" if ok else f"\n      {detalle}"))
    fallos += 0 if ok else 1


def leer(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


with tempfile.TemporaryDirectory() as tmp:
    for tc in sorted(glob.glob(os.path.join(RAIZ, "tests", "validos", "*.tc"))):
        nom, out = os.path.basename(tc), os.path.join(tmp, "salida.py")
        r = subprocess.run([sys.executable, COMP, tc, "-o", out], capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            check("válido " + nom, False, "no compiló: " + r.stderr); continue
        e = subprocess.run([sys.executable, out], capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        esp = leer(tc[:-3] + ".esperado")
        check("válido " + nom, e.stdout == esp, f"esperado {esp!r}, obtenido {e.stdout!r} {e.stderr}")

    for tc in sorted(glob.glob(os.path.join(RAIZ, "tests", "errores_*", "*.tc"))):
        nom = os.path.basename(os.path.dirname(tc)) + "/" + os.path.basename(tc)
        out = os.path.join(tmp, "no_debe_existir.py")
        r = subprocess.run([sys.executable, COMP, tc, "-o", out], capture_output=True, text=True, encoding="utf-8")
        m = re.match(r"Error (\w+) \[línea (\d+), columna (\d+)\]", r.stderr)
        obtenido = f"{m.group(1)}:{m.group(2)}:{m.group(3)}" if m else r.stderr
        ok = (r.returncode == 1 and "Traceback" not in r.stderr
              and not os.path.exists(out) and obtenido == leer(tc[:-3] + ".esperado").strip())
        check("error " + nom, ok, f"esperado {leer(tc[:-3] + '.esperado').strip()}, obtenido {obtenido!r} (código {r.returncode})")

import soporte
m = soporte._modelos()
# verificar_completitud devuelve la lista de problemas: vacía = autómata completo
problemas_afd = soporte.verificar_completitud(m["afd"])
check("AFD completo (180 parejas)",
      problemas_afd == [] and len(m["afd"].delta) == 180,
      f"problemas: {problemas_afd[:3]}, |delta| = {len(m['afd'].delta)}")
problemas_afn = soporte.verificar_completitud(m["afn"])
check("AFD convertido completo y 17 estados",
      problemas_afn == [] and len(m["afn"].estados) == 17
      and len(m["afn"].delta) == len(m["afn"].estados) * len(m["afn"].alfabeto),
      f"problemas: {problemas_afn[:3]}, estados = {len(m['afn'].estados)}")
Sigma = "AEMOY0123456789"
casos = ["", "AM1234", "E70001", "M79999", "Y45678", "4O0420", "AM1007", "E70012", "M72500",
         "Y40099", "4O1001", "AM1010", "AM100", "AM10005", "MM1007", "am1007", "AM 1007"]
casos += ["".join(p) for n in range(0, 4) for p in itertools.product("AM0 ", repeat=n)]
casos += ["AM" + "".join(p) for p in itertools.product("01", repeat=4)]
casos += [p + "".join(d) for p in ("AM", "E7", "M7", "Y4", "4O") for d in itertools.product("0159", repeat=4)]
dif = [c for c in casos if soporte.validar("afn", c) != soporte.validar_afn_original(c)]
check(f"AFN original = AFD convertido en {len(casos)} cadenas", not dif, str(dif[:5]))
check("L2 ⊂ L1 en vuelos válidos con 00", soporte.validar("afn", "AM1007") == "ACEPTA"
      and soporte.validar("afd", "AM1007") == "ACEPTA")
print(f"\n{total - fallos}/{total} pruebas pasan")
sys.exit(1 if fallos else 0)
