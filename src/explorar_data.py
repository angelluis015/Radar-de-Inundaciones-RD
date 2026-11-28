
from pathlib import Path

import pandas as pd


# Rutas de los archivos
RAIZ_PROYECTO = Path(__file__).resolve().parents[1]

ruta_entrada = (
    RAIZ_PROYECTO
    / "data"
    / "cruda"
    / "Estadistica-hechos-Reportados-DC-2018-2026.xlsx"
)

ruta_salida = (
    RAIZ_PROYECTO
    / "data"
    / "procesada"
    / "inundaciones_data.csv"
)


# Cargar los datos y eliminar filas incompletas
datos = pd.read_excel(ruta_entrada)

columnas_necesarias = ["HECHOS", "CANTIDAD", "MES", "AÑO"]
datos_limpios = datos[columnas_necesarias].dropna().copy()


# Seleccionar los hechos relacionados con inundaciones
categorias_inundaciones = [
    "inundaciones",
    "inundaciones urbanas",
    "desbordamientos de rios",
    "desbordamientos de ríos",
    "desbordamiento de rio",
    "crecida de río",
    "aumento de cauce",
]

equivalencias_categorias = {
    "desbordamientos de rios": "desbordamientos de ríos",
    "desbordamiento de rio": "desbordamientos de ríos",
}

datos_limpios["HECHOS"] = datos_limpios["HECHOS"].str.strip().str.lower()

datos_inundaciones = datos_limpios[
    datos_limpios["HECHOS"].isin(categorias_inundaciones)
].copy()

# Unificar los nombres de las categorías
datos_inundaciones["Categoria Eventos"] = (
    datos_inundaciones["HECHOS"].replace(equivalencias_categorias)
)


# Trabajar únicamente con los registros de 2018 a 2025
datos_inundaciones["AÑO"] = pd.to_numeric(
    datos_inundaciones["AÑO"], errors="coerce"
)

datos_periodo = datos_inundaciones[
    datos_inundaciones["AÑO"].between(2018, 2025)
].copy()

datos_periodo["AÑO"] = datos_periodo["AÑO"].astype(int)


# Convertir los meses a números
meses = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

datos_periodo["MES"] = (
    datos_periodo["MES"].str.strip().str.lower().map(meses)
)

datos_periodo["CANTIDAD"] = pd.to_numeric(
    datos_periodo["CANTIDAD"], errors="coerce"
)


# Comprobar que los meses y las cantidades sean válidos
assert datos_periodo["MES"].notna().all(), "Hay meses no válidos."
assert datos_periodo["CANTIDAD"].notna().all(), "Hay cantidades no válidas."
assert (datos_periodo["CANTIDAD"] >= 0).all(), "Hay cantidades negativas."

datos_periodo["MES"] = datos_periodo["MES"].astype(int)


# Corregir tres registros de septiembre que parecen pertenecer a 2023
# Esta corrección es provisional y está pendiente de confirmar con la fuente
indices_corregidos = [904, 908, 912]

for indice in indices_corregidos:
    assert indice in datos_periodo.index, (
        f"No se encontró el registro {indice}."
    )

    assert (
        datos_periodo.loc[indice, "AÑO"] == 2024
        and datos_periodo.loc[indice, "MES"] == 9
    ), f"Revisar el registro {indice} antes de corregirlo."

datos_periodo.loc[indices_corregidos, "AÑO"] = 2023


# Agrupar las cantidades por año, mes y categoría
total_original = datos_periodo["CANTIDAD"].sum()

datos_agrupados = (
    datos_periodo.groupby(["AÑO", "MES", "Categoria Eventos"])["CANTIDAD"]
    .sum()
    .reset_index()
    .sort_values(["AÑO", "MES", "Categoria Eventos"])
)


# Revisar que los totales coincidan y no existan grupos duplicados
total_agrupado = datos_agrupados["CANTIDAD"].sum()

assert total_original == total_agrupado, (
    "Los totales no coinciden después de agrupar."
)

duplicados = datos_agrupados.duplicated(
    subset=["AÑO", "MES", "Categoria Eventos"]
)

assert not duplicados.any(), "Se encontraron grupos duplicados."


# Guardar el CSV que usaremos en los análisis
ruta_salida.parent.mkdir(parents=True, exist_ok=True)

datos_agrupados.to_csv(
    ruta_salida,
    index=False,
    encoding="utf-8"
)

print("¡Validación completada correctamente!")
print(f"Total de reportes: {total_agrupado}")
print(f"Cantidad de filas: {len(datos_agrupados)}")
print(f"CSV generado correctamente en: {ruta_salida}")
