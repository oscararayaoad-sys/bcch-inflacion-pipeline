"""
Etapa 2 - TRANSFORM
Limpieza y trabajo de series temporales con pandas:
datetime index, resample() para alinear frecuencias (IPC mensual + UF diaria),
variacion interanual (pct_change) y media movil (rolling).
"""

import pandas as pd
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

def procesar_series(df_ipc, df_uf):
    """
<<<<<<< HEAD
    Alinea IPC y UF a frecuencia mensual y calcula índices en base 100
    junto con la variación interanual del IPC.

    Parámetros:
        df_ipc (pd.DataFrame): IPC (serie cruda), columnas ['fecha', 'valor'] (mensual).
        df_uf (pd.DataFrame): UF (serie cruda), columnas ['fecha', 'valor'] (diaria).

    Devuelve:
        pd.DataFrame con ['mes', 'ipc_valor', 'uf_valor', 'indice_ipc', 'indice_uf', 'ipc_var_anual'].
    """
    for nombre, df_in in [("df_ipc", df_ipc), ("df_uf", df_uf)]:
        faltantes = {"fecha", "valor"} - set(df_in.columns)
        if faltantes:
            raise ValueError(f"Faltan columnas en {nombre}: {sorted(faltantes)}")
        if df_in.empty:
            raise ValueError(f"{nombre} está vacío; no es posible transformar.")

    ipc = df_ipc.copy()
    uf = df_uf.copy()

    ipc["fecha"] = pd.to_datetime(ipc["fecha"])
    uf["fecha"] = pd.to_datetime(uf["fecha"])

    assert (ipc["valor"] > 0).all(), "Los valores de IPC deben ser positivos."
    assert (uf["valor"] > 0).all(), "Los valores de UF deben ser positivos."

    # UF diaria a mensual (último valor de cada mes).
    uf_mensual = uf.set_index("fecha")["valor"].resample("ME").last().reset_index()
    uf_mensual.columns = ["fecha", "uf_valor"]

    # Alineación por período mensual.
    ipc["mes"] = ipc["fecha"].dt.to_period("M")
    uf_mensual["mes"] = uf_mensual["fecha"].dt.to_period("M")

    # Merge.
    df_final = ipc.merge(uf_mensual, on="mes", how="inner")
    df_final = df_final.rename(columns={"valor": "ipc_valor"})
    df_final = df_final[["mes", "ipc_valor", "uf_valor"]].sort_values("mes").reset_index(drop=True)

    assert not df_final.empty, "El cruce entre IPC y UF no produjo filas."
    assert df_final["mes"].is_unique, "Se detectaron meses duplicados tras la alineación."

    # Índice en base 100 (respecto al primer mes de la serie alineada).
=======
    Alinea IPC y UF a frecuencua mensual y calcula indice en base a 100
    
    Parametros:
        df_ipc(pd.DataFrame): IPC (serie cruda), columnas ['fecha', 'valor'] (mensual).
        df_uf (pd.DataFrame): UF (serie cruda), columnas ['fecha', 'valor'] (diaria).
    Devuelve:
        pd.DataFrame con ['mes', 'ipc_valor', 'uf_valor', 'indice_ipc', 'indice_uf'].
    """

    #UF diaria a mensual (ultimo valor de cada mes).
    uf_mensual = df_uf.set_index("fecha")["valor"].resample("ME").last()
    uf_mensual = uf_mensual.reset_index()
    uf_mensual.columns = ["fecha", "uf_valor"]

    #Formateamos columnas de fechas.
    df_ipc["mes"] = df_ipc["fecha"].dt.to_period("M")
    uf_mensual["mes"] = uf_mensual["fecha"].dt.to_period("M")

    #Merge.
    df_final = df_ipc.merge(uf_mensual, on="mes", how="inner", suffixes=("_ipc", "_uf"))
    df_final = df_final.rename(columns={"valor": "ipc_valor"})
    df_final = df_final[["mes", "ipc_valor", "uf_valor"]]

    #Indice en base a 100 (¿Cuanto vale hoy lo que valia 100 al inicio?)
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
    base_ipc = df_final["ipc_valor"].iloc[0]
    base_uf = df_final["uf_valor"].iloc[0]
    df_final["indice_ipc"] = (df_final["ipc_valor"] / base_ipc) * 100
    df_final["indice_uf"] = (df_final["uf_valor"] / base_uf) * 100

<<<<<<< HEAD
    # Variación interanual IPC (%).
    df_final["ipc_var_anual"] = df_final["ipc_valor"].pct_change(periods=12) * 100

    # Convertir período a fecha de inicio de mes y normalizar nulos a None.
    df_final["mes"] = df_final["mes"].dt.to_timestamp().dt.date
    df_final = df_final.astype(object).where(pd.notnull(df_final), None)

    columnas_finales = [
        "mes",
        "ipc_valor",
        "uf_valor",
        "indice_ipc",
        "indice_uf",
        "ipc_var_anual",
    ]
=======
    #Variacion interanual IPC
    df_final["ipc_var_anual"] = df_final["ipc_valor"].pct_change(periods=12) * 100
    #Correccion de error posterior (transformacion involuntaria de fechas)
    df_final["mes"] = df_final["mes"].dt.to_timestamp().dt.date
    df_final = df_final.where(pd.notnull(df_final), None)
    columnas_finales = ["mes", "ipc_valor", "uf_valor", "indice_ipc", "indice_uf", "ipc_var_anual"]
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
    return df_final[columnas_finales]

if __name__ == "__main__":
    #Bloque no ejecutable sin 'python transform.py'; se ignora al importar.
    df_ipc = pd.read_csv(RAIZ / "data" / "raw" / "ipc_raw.csv", parse_dates=["fecha"])
    df_uf = pd.read_csv(RAIZ / "data" / "raw" / "uf_raw.csv", parse_dates=["fecha"])

    df_final = procesar_series(df_ipc, df_uf)

    df_final.to_csv(RAIZ / "data" / "processed" / "inflacion_procesada.csv", index=False)
    print(f"Procesado: {df_final.shape}, guardado en data/processed/inflacion_procesada.csv")