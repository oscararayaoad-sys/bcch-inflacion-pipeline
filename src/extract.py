"""
Etapa 1 - EXTRACT
Extraccion de series desde la API REST de la BDE del Banco Central de Chile.
"""
import pandas as pd
import requests
import os
from dotenv import load_dotenv

load_dotenv()

def get_series(codigo, desde="2015-01-01", hasta="2025-12-31"):
    """
    Extrae una serie temporal desde la API del Banco central de Chile.
    
    Parámetros:
        codigo(str): seriesId del BCCh
        desde(str): fecha inicial (YYYY-MM-DD)
        hasta(str): fecha final (YYYY-MM-DD)
    Devuelve:
        pd.DataFrame con ["fecha", "valor"], raw sin procesar.
    Lanza:
        ValueError si la API rechaza la petición (Codigo != 0).
    """
    usuario = os.getenv("BCCH_USER")
    password = os.getenv("BCCH_PASS")
    if not usuario or not password:
        raise EnvironmentError(
            "Faltan las variables de entorno BCCH_USER o BCCH_PASS."
        )

    url = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
    params = {
        "user": usuario,
        "pass": password,
        "function": "GetSeries",
        "timeseries": codigo,
        "firstdate": desde,
        "lastdate": hasta,
    }

    respuesta = requests.get(url, params=params, timeout=30)
    respuesta.raise_for_status()
    datos = respuesta.json()

    #Chequeo explícito
    if datos.get("Codigo") != 0:
        raise ValueError(
            f"La API del BCCh rechazo la serie '{codigo}': {datos.get('Descripcion')}"
        )

    observaciones = datos["Series"]["Obs"]
    df = pd.DataFrame(observaciones)
    df["fecha"] = pd.to_datetime(df["indexDateString"], format="%d-%m-%Y")
    df["valor"] = df["value"].astype(float)
    df = df [["fecha", "valor"]].sort_values("fecha").reset_index(drop=True)

    return df

if __name__ == "__main__":
    from pathlib import Path

    # Bloque no ejecutable sin 'python extract.py'; se ignora al importar.
    raiz = Path(__file__).resolve().parent.parent
    raw_dir = raiz / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    df_ipc = get_series("G073.IPC.IND.2023.M")
    df_uf = get_series("F073.UFF.PRE.Z.D")

    ipc_path = raw_dir / "ipc_raw.csv"
    uf_path = raw_dir / "uf_raw.csv"

    df_ipc.to_csv(ipc_path, index=False)
    df_uf.to_csv(uf_path, index=False)

    print(f"IPC extraído: {df_ipc.shape}, guardado en {ipc_path}")
    print(f"UF extraído: {df_uf.shape}, guardado en {uf_path}")