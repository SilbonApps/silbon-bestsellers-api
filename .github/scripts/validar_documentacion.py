"""Comprueba que un repositorio cumple la plantilla de documentación de Silbon.

- Están los ficheros de la plantilla (README, catalogo.yaml, docs/ARQUITECTURA|OPERACION|DATOS|SEGURIDAD, CHANGELOG).
- `catalogo.yaml` es válido: campos obligatorios, valores permitidos y revisión de hace menos de 180 días.
- No quedan marcadores de la plantilla sin rellenar («AAAA-MM-DD»).
- No hay en la documentación nada con pinta de secreto (claves, cadenas de conexión, claves privadas).

Uso: python validar_documentacion.py [ruta_del_repo]   → código 0 si todo bien, 1 si hay errores.
Original en documentacion-it/scripts/; cada repositorio lleva una copia en .github/scripts/.
"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime
from pathlib import Path

OBLIGATORIOS = ["README.md", "catalogo.yaml", "docs/ARQUITECTURA.md", "docs/OPERACION.md", "docs/DATOS.md",
                "docs/SEGURIDAD.md", "CHANGELOG.md"]
CAMPOS = ["version_ficha", "nombre", "nombre_visible", "descripcion", "estado", "criticidad", "responsable",
          "plataforma", "ultima_revision"]
ESTADOS = {"produccion", "piloto", "desarrollo", "mantenimiento", "obsoleta"}
CRITICIDADES = {"alta", "media", "baja"}
MAX_DIAS_REVISION = 180
SOSPECHOSOS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "clave privada"),
    (re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}"), "clave de cuenta de almacenamiento"),
    (re.compile(r"(?i)(password|contraseña|secret|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9+/_\-]{12,}"), "posible secreto"),
    # Contraseña en una URL, salvo marcadores evidentes (USER:PASS@, <contraseña>, ***, xxx).
    (re.compile(r"[a-z+]+://[^:/\s]*:(?!(?:PASS(?:WORD)?|CONTRASE(?:Ñ|N)A|<[^>@]*>|\*+|x+|X+)@)[^@\s/]+@"),
     "URL con usuario y contraseña"),
    (re.compile(r"(?i)sig=[A-Za-z0-9%+/=]{20,}"), "URL firmada (SAS)"),
    (re.compile(r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"), "token de GitHub"),
]


def validar(raiz: Path) -> tuple[list[str], list[str]]:
    errores: list[str] = []
    avisos: list[str] = []
    for f in OBLIGATORIOS:
        if not (raiz / f).is_file():
            errores.append(f"falta {f}")

    ficha_ruta = raiz / "catalogo.yaml"
    if ficha_ruta.is_file():
        try:
            import yaml
        except ImportError:
            errores.append("instala PyYAML para validar catalogo.yaml (pip install PyYAML)")
            yaml = None
        if yaml:
            try:
                ficha = yaml.safe_load(ficha_ruta.read_text(encoding="utf-8")) or {}
            except Exception as e:
                ficha = {}
                errores.append(f"catalogo.yaml no es YAML válido: {e}")
            if not isinstance(ficha, dict):
                errores.append("catalogo.yaml debe ser un mapa clave: valor")
                ficha = {}
            for c in CAMPOS:
                if ficha and ficha.get(c) in (None, "", []):
                    errores.append(f"catalogo.yaml: falta «{c}»")
            if ficha:
                if ficha.get("version_ficha") != 1:
                    errores.append("catalogo.yaml: version_ficha debe ser 1")
                if ficha.get("estado") and ficha["estado"] not in ESTADOS:
                    errores.append(f"catalogo.yaml: estado «{ficha['estado']}» no es uno de {sorted(ESTADOS)}")
                if ficha.get("criticidad") and ficha["criticidad"] not in CRITICIDADES:
                    errores.append(f"catalogo.yaml: criticidad «{ficha['criticidad']}» no es una de {sorted(CRITICIDADES)}")
                datos = ficha.get("datos") or {}
                if not isinstance(datos, dict) or not isinstance(datos.get("personales"), bool):
                    errores.append("catalogo.yaml: datos.personales debe ser true o false")
                rev = ficha.get("ultima_revision")
                try:
                    rev = rev if isinstance(rev, date) else datetime.strptime(str(rev), "%Y-%m-%d").date()
                    dias = (date.today() - rev).days
                    if dias > MAX_DIAS_REVISION:
                        errores.append(f"la documentación no se revisa desde hace {dias} días (máximo {MAX_DIAS_REVISION}): "
                                       "revísala y actualiza ultima_revision")
                    elif dias < 0:
                        avisos.append("catalogo.yaml: ultima_revision está en el futuro")
                except Exception:
                    if rev:
                        errores.append("catalogo.yaml: ultima_revision debe ser AAAA-MM-DD")

    docs = (sorted(str(p.relative_to(raiz)).replace("\\", "/") for p in (raiz / "docs").rglob("*.md"))
            if (raiz / "docs").is_dir() else [])
    for f in ["README.md", "CHANGELOG.md", *docs]:
        ruta = raiz / f
        if not ruta.is_file():
            continue
        texto = ruta.read_text(encoding="utf-8", errors="replace")
        if "AAAA-MM-DD" in texto:
            errores.append(f"{f}: quedan marcadores «AAAA-MM-DD» de la plantilla sin rellenar")
        for patron, que in SOSPECHOSOS:
            if patron.search(texto):
                errores.append(f"{f}: hay algo con pinta de {que}; los secretos nunca van en la documentación")
    return errores, avisos


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raiz = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    errores, avisos = validar(raiz)
    for a in avisos:
        print(f"AVISO: {a}")
    for e in errores:
        print(f"ERROR: {e}")
    if errores:
        print(f"\n{len(errores)} error(es). Plantilla y guía: repositorio SilbonApps/documentacion-it, carpeta plantilla/.")
        return 1
    print("Documentación conforme a la plantilla.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
