"""Carga de WDC y cálculo de puntajes para los experimentos del comparador."""

import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .senales import atributos_del_par, normalizar


NOMBRES_MARCA_CODIGO = (
    "marca_igual",
    "marca_distinta",
    "codigo_igual",
    "codigo_difiere_en_un_caracter",
)
NOMBRES_CAPACIDAD = ("capacidad_igual", "capacidad_distinta")
NOMBRES_ATRIBUTOS = NOMBRES_MARCA_CODIGO + NOMBRES_CAPACIDAD
PUESTO_CORTE_CON_REVISION = 100
PREFIJO_WDC = "wdcproducts50cc50rnd000un"


def cargar_pares(archivo: Path, particion: str, *, tamano: str = "small") -> list[dict]:
    miembro = f"{PREFIJO_WDC}_{particion}_{tamano}.json.gz"
    return _leer_pares(archivo, miembro)


def cargar_prueba(archivo: Path, porcentaje_nuevo: int) -> list[dict]:
    miembro = f"wdcproducts50cc50rnd{porcentaje_nuevo:03d}un_gs.json.gz"
    return _leer_pares(archivo, miembro)


def _leer_pares(archivo: Path, miembro: str) -> list[dict]:
    with ZipFile(archivo) as zip_wdc:
        with gzip.open(zip_wdc.open(miembro), "rt", encoding="utf-8") as datos:
            return [json.loads(linea) for linea in datos]


def _titulos(pares, lado):
    return [normalizar(par[f"title_{lado}"]) for par in pares]


def _similitud_coseno(vectorizador, pares):
    izquierda = vectorizador.transform(_titulos(pares, "left"))
    derecha = vectorizador.transform(_titulos(pares, "right"))
    return np.asarray(izquierda.multiply(derecha).sum(axis=1)).ravel()


def ajustar_vectorizadores(entrenamiento):
    corpus = list(dict.fromkeys(_titulos(entrenamiento, "left") + _titulos(entrenamiento, "right")))
    vectorizadores = [
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
        TfidfVectorizer(analyzer="word", ngram_range=(1, 2)),
    ]
    for vectorizador in vectorizadores:
        vectorizador.fit(corpus)
    return vectorizadores


def matriz_similitudes(vectorizadores, pares):
    return np.column_stack([_similitud_coseno(v, pares) for v in vectorizadores])


def similitudes_de_titulos(entrenamiento, evaluacion):
    vectorizadores = ajustar_vectorizadores(entrenamiento)
    return (
        matriz_similitudes(vectorizadores, entrenamiento),
        matriz_similitudes(vectorizadores, evaluacion),
    )


def matriz_atributos(pares):
    señales = [atributos_del_par(par) for par in pares]
    return np.array([[fila[nombre] for nombre in NOMBRES_ATRIBUTOS] for fila in señales])


def matriz_entradas_base(vectorizadores, pares):
    """Combina las similitudes de títulos con las señales de marca, código y capacidad."""
    return np.column_stack([matriz_similitudes(vectorizadores, pares), matriz_atributos(pares)])


def ajustar_modelo(x_train, y_train):
    return LogisticRegression(max_iter=1000).fit(x_train, y_train)


def puntuar_pares(x_train, y_train, x_evaluacion):
    modelo = ajustar_modelo(x_train, y_train)
    return modelo.predict_proba(x_evaluacion)[:, 1]


def corte_en_puesto(puntajes, puesto):
    """Devuelve el puntaje del puesto indicado, contando desde el mayor."""
    return float(np.sort(puntajes)[-puesto])
