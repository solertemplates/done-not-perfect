"""REGLA DE ORO: todo objeto, lugar o acción importante que nombra la voz se ve tal cual.

En el guion, cada frase que nombra algo importante lleva `objeto:` (por ejemplo `red mug | red cup`):
solo vale un clip cuyas etiquetas contengan TODAS las palabras de una de esas alternativas (mismo objeto,
color y tipo). Si no hay ninguno, se fija con `pin:` (id de Pixabay) o se cambia la frase.

Antes de cada render se escribe videos/<id>_objetos.txt con cada objeto y el clip usado:
  ✅ EXACTO   el clip enseña el objeto (sus etiquetas lo contienen)
  📌 PIN      clip fijado a mano en el guion
  ❌ FALTA    no hay clip exacto: salió un plano neutro (hay que poner pin: o cambiar la frase)
"""
from __future__ import annotations

from .guion import Guion

MARCA = {"exacto": "✅ EXACTO", "pin": "📌 PIN", "clip": "✅ EXACTO", "mismo": "✅ EXACTO (el mismo clip que antes)",
         "neutro": "❌ FALTA", "repetido": "❌ FALTA"}


def faltan(registros) -> list:
    """Frases con objeto cuyo plano no lo enseña."""
    return [(f, clips) for f, clips in registros
            if f.objeto and any(o in ("neutro", "repetido") for _, o in clips)]


def informe(g: Guion, registros, rechazos: dict | None = None, crudos: dict | None = None) -> str:
    """Texto del informe a partir de Buscador.informe (frase, [(candidato, origen)])."""
    con_objeto = [(f, clips) for f, clips in registros if f.objeto]
    malos = faltan(registros)
    lineas = [f"INFORME DE OBJETOS — {g.cab('en', 'expediente', g.id)} ({g.id})",
              "Regla de oro: todo objeto que nombra la voz se ve tal cual (mismo objeto, color, tipo y nivel).",
              f"Objetos: {len(con_objeto)} · exactos: {len(con_objeto) - len(malos)} · sin clip exacto: {len(malos)}",
              ""]
    if malos:
        lineas += ["HAY QUE ARREGLAR (poner pin: con un id de Pixabay o cambiar la frase):",
                   *[f"  - \"{f.limpio('en')[:80]}\" → {' | '.join(f.objeto)}" for f, _ in malos], ""]
    for f, clips in con_objeto:
        lineas.append(f"\"{f.limpio('en')}\"")
        lineas.append(f"  ES: \"{f.limpio('es')}\"")
        lineas.append(f"  Objeto: {' | '.join(f.objeto)}")
        for c, origen in clips:
            etiquetas = ", ".join(sorted(c.etiquetas))[:120]
            lineas.append(f"  {MARCA.get(origen, origen)}  {c.pagina or c.clave}  (etiquetas: {etiquetas})")
        if any(o in ("neutro", "repetido") for _, o in clips) and rechazos:
            for pagina, motivo in list(dict.fromkeys(rechazos.get(tuple(f.objeto), [])))[:5]:
                lineas.append(f"     descartado: {pagina} → {motivo}")
        if any(o in ("neutro", "repetido") for _, o in clips) and crudos:
            for alt in f.objeto:
                for linea in crudos.get(alt, [])[:6]:
                    lineas.append(f"     en Pixabay \"{alt}\": {linea}")
        lineas.append("")
    return "\n".join(lineas).rstrip() + "\n"


def revisar(g: Guion, buscador, segundos_por_clip: float = 3.6) -> list:
    """Busca el clip de cada frase como en el render (sin hacer el vídeo) y devuelve Buscador.informe.
    Sirve para comprobar los objetos de un guion antes de renderizarlo."""
    for f in g.frases():
        palabras = len(f.limpio("en").split())
        trozos = max(1, round(palabras / 2.75 / segundos_por_clip))  # ~165 ppm
        buscador.elegir(f, [segundos_por_clip] * trozos)
    # Para cada objeto sin clip exacto: qué hay de verdad en Pixabay (para poner pin: o cambiar la frase).
    buscador.crudos = {}
    for f, _ in faltan(buscador.informe):
        for alt in f.objeto:
            if alt not in buscador.crudos:
                buscador.crudos[alt] = buscador.pixabay_crudo(alt)
    return buscador.informe
