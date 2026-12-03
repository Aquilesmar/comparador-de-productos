"""Señales comparables entre dos ofertas de producto."""

from decimal import Decimal
import re
import unicodedata


TOKEN = re.compile(r"\b[a-z][a-z0-9]*(?:[-_./][a-z0-9]+)*\b")
COMPATIBILIDAD = re.compile(r"\b(?:compatible\s+(?:con|with)|for|für|para|fits)\b")
ESPECIFICACION = re.compile(
    r"^(?:(?:usb|hdmi|ddr|pcie|sata|ieee|wifi|wi-fi|bluetooth|vesa)[-_.]?\d"
    r"|f/?\d+[.-]\d|ip\d{2}$|[a-z]\d+(?:gb|tb|mb|mm|cm|ml|mhz|ghz|hz|mp|mbps)$)"
)
GUIONES = str.maketrans("‐‑‒–—−", "------")
ACCESORIO = re.compile(
    r"\b(?:adapter|adaptador|cable|carcasa|case|caddy|dock|docking|enclosure|funda)\b"
)
ALMACENAMIENTO = re.compile(
    r"\b(?:ssd|hdd|hard\s+(?:drive|disk)|solid\s+state|festplatte|disco\s+duro"
    r"|flash\s+drive|pendrive|usb\s+stick|microsd|sdxc|nvme)\b"
)
MEMORIA = re.compile(r"\b(?:ram|ddr[345]|sodimm|so-dimm|dimm|dram)\b")
CAPACIDAD = re.compile(
    r"(?<![\w.,])(?P<valor>\d+(?:[.,]\d{1,2})?)\s*(?P<unidad>gb|tb)\b"
)


def normalizar(texto: str | None) -> str:
    return unicodedata.normalize("NFKC", texto or "").casefold().translate(GUIONES)


def texto_del_articulo(titulo: str | None) -> str:
    return COMPATIBILIDAD.split(normalizar(titulo), maxsplit=1)[0]


def extraer_codigos(titulo: str | None) -> set[str]:
    return {
        candidato
        for candidato in TOKEN.findall(texto_del_articulo(titulo))
        if len(re.sub(r"[-_./]", "", candidato)) >= 5
        and sum(c.isdigit() for c in candidato) >= 2
        and not ESPECIFICACION.search(candidato)
    }


def difieren_en_un_caracter(izquierdo: str, derecho: str) -> bool:
    return (
        len(izquierdo) == len(derecho)
        and izquierdo[:2] == derecho[:2]
        and sum(a != b for a, b in zip(izquierdo, derecho)) == 1
    )


def extraer_capacidad(titulo: str | None) -> tuple[str, Decimal] | None:
    """Devuelve el tipo de capacidad y su valor decimal en GB."""
    texto = texto_del_articulo(titulo)
    if ACCESORIO.search(texto):
        return None

    almacenamiento = bool(ALMACENAMIENTO.search(texto))
    memoria = bool(MEMORIA.search(texto))
    if almacenamiento == memoria:
        return None

    valores = {
        Decimal(m["valor"].replace(",", ".")) * (1000 if m["unidad"] == "tb" else 1)
        for m in CAPACIDAD.finditer(texto)
    }
    if len(valores) != 1:
        return None

    tipo = "almacenamiento" if almacenamiento else "memoria"
    return tipo, next(iter(valores))


def atributos_del_par(par: dict) -> dict[str, int]:
    titulo_a, titulo_b = par["title_left"], par["title_right"]
    marca_a, marca_b = (" ".join(normalizar(par[f"brand_{lado}"]).split()) for lado in ("left", "right"))
    codigos_a, codigos_b = extraer_codigos(titulo_a), extraer_codigos(titulo_b)
    codigo_a = next(iter(codigos_a)) if len(codigos_a) == 1 else None
    codigo_b = next(iter(codigos_b)) if len(codigos_b) == 1 else None
    capacidad_a, capacidad_b = extraer_capacidad(titulo_a), extraer_capacidad(titulo_b)
    capacidades_comparables = (
        capacidad_a is not None and capacidad_b is not None and capacidad_a[0] == capacidad_b[0]
    )

    return {
        "marca_igual": int(bool(marca_a and marca_b) and marca_a == marca_b),
        "marca_distinta": int(bool(marca_a and marca_b) and marca_a != marca_b),
        "codigo_igual": int(codigo_a is not None and codigo_a == codigo_b),
        "codigo_difiere_en_un_caracter": int(
            codigo_a is not None and codigo_b is not None and difieren_en_un_caracter(codigo_a, codigo_b)
        ),
        "capacidad_igual": int(capacidades_comparables and capacidad_a == capacidad_b),
        "capacidad_distinta": int(capacidades_comparables and capacidad_a != capacidad_b),
    }
