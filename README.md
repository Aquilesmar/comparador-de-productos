# Comparador de productos entre tiendas

Dos tiendas anuncian un SSD Faro N4. Una ofrece la versión de 1 TB y la otra, la de 500 GB. Si las trato como equivalentes, puedo terminar recomendando el disco de menor capacidad solo porque cuesta menos.

Usé pares de ofertas etiquetadas de WDC Products para probar cuándo podía aceptar una coincidencia y cuándo me convenía revisar el par. Es un problema de resolución de entidades (*entity resolution*).

## Qué encontré

En validación, la regla con revisión acertó en 87 de los 95 pares que aceptó. Fijé el corte allí y, en la prueba en la que todos los productos eran nuevos para el modelo, acerté en 70 de 123 aceptaciones (56,91 %). Mi meta era acertar al menos 99 de cada 100 aceptaciones. El resultado me llevó a investigar qué confundía al comparador con productos que veía por primera vez.

Para ver cómo elegí la regla y qué pasó al probarla, empezá por la parte 4 (notebooks/04_aceptacion_y_prueba.ipynb).

## Tres ejemplos

Estos pares son inventados para explicar el problema. Supongo que cada oferta corresponde a una unidad nueva y que quiero comparar la misma variante.

| Oferta A | Oferta B | Qué haría y por qué |
| --- | --- | --- |
| Disco SSD Faro N4 de 1 TB, interno | Faro N4 interno, SSD 1000 GB | **Compararlas.** Coinciden marca, modelo y capacidad nominal, aunque cambian el orden y la unidad. |
| Disco SSD Faro N4 de 1 TB, interno | Disco SSD Faro N4 de 500 GB, interno | **Mantenerlas separadas.** Casi todo el título coincide, pero la segunda unidad tiene la mitad de capacidad. |
| Disco SSD Faro N4 de 1 TB, interno | SSD interno Faro N4 | **Revisarlas.** Buscaría la capacidad en la ficha de la segunda oferta. Si ese dato falta también allí, dejaría la comparación pendiente. |

## Qué quiero construir

Mi primera versión va a recibir dos ofertas candidatas. Para cada par quiero obtener una decisión —mismo producto, productos distintos o requiere revisión— y poder identificar qué detalle hizo difícil el caso. El alcance inicial es comparar pares ya seleccionados. Buscar posibles coincidencias en un catálogo entero sería una etapa posterior.

Cuando el asistente propone revisar un par, me interesa poder leer los fragmentos de ambas ofertas que respaldan el aviso.

## Cómo voy a saber si funciona

Me preocupa especialmente que el comparador presente como equivalentes dos artículos distintos. Por eso mi meta inicial es que al menos 99 de cada 100 coincidencias aceptadas sean correctas. Ese porcentaje es un objetivo de diseño. Uso los pares de validación para elegir el corte y los de prueba para medir la precisión y su incertidumbre.

Además de la precisión, miro cuántas coincidencias reales recupero y cuántos pares quedan pendientes. Me interesa ver si esos resultados cambian con productos nuevos para el modelo.

## Cómo fui probando las ideas

Empecé por el parecido entre títulos. Encontré 478 coincidencias correctas y acepté 772 pares de productos distintos. Probar una regla de «código» me permitió apartar 18 errores. La precisión quedó en 38,80 % y los candidatos a código aparecían en pocas ofertas, así que quise aprovechar más pistas.

Pasé a una regresión logística. Sumar «marca» al texto aportó poco en validación y sumar «código» llevó los aciertos de 66 a 88 entre los primeros 100 pares. La versión con «marca», «código» y «capacidad» obtuvo la mejor precisión promedio del ranking, 62,77 %. Al exigir 99 % de precisión observada, la mejor opción solo aceptó dos pares. Miré los errores con mayor puntaje para entender qué se escapaba.

Vi que variantes distintas podían compartir el código. Probé usar las señales de variante como un segundo filtro y como entradas de otra versión del modelo. Con las señales dentro del modelo, la precisión promedio subió a 63,76 % y ambas versiones acertaron 87 de sus primeros 100 pares. Con la regla de revisión, aparté cinco errores del grupo de 100 y quedaron 87 aciertos entre 95 aceptados.

Para saber cuánto aportaba la regla, comparé tres opciones con 95 aceptaciones cada una. En validación, el modelo anterior con revisión acertó 87 pares. Aceptando por puntaje, acerté 82 con el modelo anterior y 83 con el modelo que incorporó las variantes. Elegí la opción con revisión y fijé su corte. En prueba, pasé de 78,89 % de precisión con productos conocidos a 63,97 % cuando la mitad de los productos eran nuevos, y la precisión siguió cayendo en la última prueba. La cobertura estuvo entre 2,00 % y 3,02 %.

Eso me llevó a revisar dónde quedaron los errores. En la prueba con todos los productos nuevos, 430 de las 500 coincidencias quedaron por debajo del corte y 53 pares de productos distintos se aceptaron. En 39 de esos 53 errores había descripciones en las dos ofertas. Me pregunté si ese texto podía aportar motivos para revisar un par.

En la parte 6 probé un asistente sobre los mismos 40 pares cerca del corte. Eran ofertas que todavía no había usado. Tanto con títulos como con títulos y descripciones, el asistente apartó dos de los tres errores de la muestra. Mandó a revisión cinco coincidencias correctas con títulos y siete al sumar las descripciones. Para esa muestra me quedé con la lectura de títulos.

## Cómo ejecutar los notebooks

Usé Python 3.12. Para preparar el entorno, instalá estas dependencias.

```bash
python -m pip install numpy==1.26.4 scikit-learn==1.5.1 matplotlib==3.9.2 scipy==1.15.2 ipython==8.27.0 jupyterlab==4.2.5
```

Descargá 50pair.zip desde la sección de descargas de WDC Products, en la fila 50% corner-cases. Guardalo en data/raw/50pair.zip y dejalo comprimido. Abrí la carpeta notebooks/ en JupyterLab y ejecutá las partes del 01 al 06.

La parte 6 vuelve a calcular sus métricas con las cuatro lecturas guardadas de Codex en data/processed/revision_codex_parte6.json. El registro identifica la familia GPT-6. Podés repetir el cálculo sin cuenta ni clave de API.

## Organización del proyecto

| Carpeta | Para qué la voy a usar |
| --- | --- |
| data/raw/ y data/processed/ | Conservar los datos originales y guardar por separado las tablas derivadas. |
| notebooks/ | Inspeccionar pares y explorar por qué dos ofertas se confunden. |
| sql/ | Consultar el catálogo y resumir la calidad de sus datos. |
| src/ | Implementar las reglas, el modelo y la comparación de ofertas. |
| tests/ | Comprobar comportamientos concretos, como detectar capacidades incompatibles. |
| reports/ | Guardar métricas, ejemplos de errores y resultados de evaluación. |

## Datos y referencias

- Web Data Commons. WDC Products: A Multi-Dimensional Entity Matching Benchmark.
- SciPy. Referencia de BinomTestResult.proportion_ci para el intervalo de Wilson que usé en la parte 4.
