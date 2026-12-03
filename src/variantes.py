"""Señales de variante que justifican revisar un par de ofertas."""

from collections.abc import Iterable
from decimal import Decimal
import re
from typing import TypeVar

from .senales import ACCESORIO, normalizar, texto_del_articulo


_DOSIS_DISTINTA = "Dosis distinta"
_ENVASE_DISTINTO = "Cantidad por envase distinta"
_DIENTES_DISTINTOS = "Rango de dientes distinto"
_APD_POR_CONFIRMAR = "Variante APD por confirmar"
MOTIVOS_REVISION = (_DOSIS_DISTINTA, _ENVASE_DISTINTO, _DIENTES_DISTINTOS, _APD_POR_CONFIRMAR)

FORMAS = (
    r"(?P<blanda>soft[-\s]?gels?)|(?P<capsula>c[aá]psulas?|capsules?)"
    r"|(?P<tableta>tabletas?|tablets?)"
)
FORMA = re.compile(rf"\b(?:{FORMAS})\b")
COQ10 = re.compile(r"\b(?:co\s*q\s*10|ubiquinol)\b")
DOSIS = re.compile(
    r"(?<![\w.,])(?:(?P<alternativa>\d+(?:[.,]\d{1,2})?)\s*[-/+]\s*)?"
    r"(?P<valor>\d+(?:[.,]\d{1,2})?)\s*mg\b"
)
ENVASE = re.compile(
    rf"(?<![\w.,])(?:(?P<alternativa>\d+)\s*[-/+x×]\s*)?"
    rf"(?P<valor>\d+)\s*(?:{FORMAS})\b"
)
CASSETTE = re.compile(r"\b(?:cassettes?|casetes?)\b")
RANGO_DIENTES = re.compile(
    r"(?<![\w.,])(\d{1,2})\s*t?\s*-\s*(\d{1,2})\s*(?:t|dientes|teeth)\b"
)
LENTE_XF = re.compile(r"\bxf\s*-?\s*(\d+)\s*mm[\s,]+f\s*/?\s*(\d+(?:[.,]\d+)?)\b")
MARCA_XF = re.compile(r"\b(?:fujifilm|fujinon)\b")
ACCESORIO_LENTE = re.compile(r"\b(?:hoods?|caps?|parasol(?:es)?|tapas?|fundas?)\b")
APD = re.compile(r"\bapd\b")
APD_NEGADO = re.compile(r"\b(?:no|non|sin|without)[\s-]+apd\b")

T = TypeVar("T")


def _unico(valores: Iterable[T]) -> T | None:
    distintos = set(valores)
    return next(iter(distintos)) if len(distintos) == 1 else None


def _datos_suplemento(texto: str) -> tuple[str | None, Decimal | None, int | None] | None:
    formas = {forma.lastgroup for forma in FORMA.finditer(texto)}
    dosis = list(DOSIS.finditer(texto))
    if len(formas) > 1 or not (formas or COQ10.search(texto)) or not dosis:
        return None

    dosis_mg = None
    if len(dosis) == 1 and dosis[0]["alternativa"] is None:
        dosis_mg = Decimal(dosis[0]["valor"].replace(",", "."))

    forma = _unico(formas)
    cantidad = list(ENVASE.finditer(texto))
    unidades = None
    if forma is not None and all(valor["alternativa"] is None for valor in cantidad):
        unidades = _unico(int(valor["valor"]) for valor in cantidad)
    return forma, dosis_mg, unidades


def _rango_dientes(texto: str) -> tuple[int, int] | None:
    if not CASSETTE.search(texto):
        return None
    rango = _unico((int(menor), int(mayor)) for menor, mayor in RANGO_DIENTES.findall(texto))
    return rango if rango is not None and rango[0] < rango[1] else None


def _es_lente_xf_56(texto: str) -> bool:
    if not MARCA_XF.search(texto) or ACCESORIO_LENTE.search(texto) or APD_NEGADO.search(texto):
        return False
    lente = _unico(
        (int(focal), Decimal(apertura.replace(",", ".")))
        for focal, apertura in LENTE_XF.findall(texto)
    )
    return lente == (56, Decimal("1.2"))


def motivos_revision(titulo_a: str, titulo_b: str) -> tuple[str, ...]:
    """Detecta diferencias explícitas o indicios de variantes en los títulos."""
    texto_a, texto_b = normalizar(titulo_a), normalizar(titulo_b)
    if any(not texto.strip() or ACCESORIO.search(texto) for texto in (texto_a, texto_b)):
        return ()

    motivos = []
    suplemento_a, suplemento_b = _datos_suplemento(texto_a), _datos_suplemento(texto_b)
    if suplemento_a is not None and suplemento_b is not None:
        forma_a, dosis_a, cantidad_a = suplemento_a
        forma_b, dosis_b, cantidad_b = suplemento_b
        if dosis_a is not None and dosis_b is not None and dosis_a != dosis_b:
            motivos.append(_DOSIS_DISTINTA)
        if (
            forma_a == forma_b
            and cantidad_a is not None
            and cantidad_b is not None
            and cantidad_a != cantidad_b
        ):
            motivos.append(_ENVASE_DISTINTO)

    articulo_a, articulo_b = texto_del_articulo(titulo_a), texto_del_articulo(titulo_b)
    rango_a, rango_b = _rango_dientes(articulo_a), _rango_dientes(articulo_b)
    if rango_a is not None and rango_b is not None and rango_a != rango_b:
        motivos.append(_DIENTES_DISTINTOS)

    if (
        _es_lente_xf_56(articulo_a)
        and _es_lente_xf_56(articulo_b)
        and bool(APD.search(articulo_a)) != bool(APD.search(articulo_b))
    ):
        motivos.append(_APD_POR_CONFIRMAR)

    return tuple(motivos)
