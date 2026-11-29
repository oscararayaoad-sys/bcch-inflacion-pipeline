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
    
<<<<<<< HEAD
    Parámetros:
=======
    Parametros:
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
        codigo(str): seriesId del BCCh
        desde(str): fecha inicial (YYYY-MM-DD)
        hasta(str): fecha final (YYYY-MM-DD)
    Devuelve:
        pd.DataFrame con ["fecha", "valor"], raw sin procesar.
    Lanza:
<<<<<<< HEAD
        ValueError si la API rechaza la petición (Codigo != 0).
    """
    usuario = os.getenv("BCCH_USER")
    password = os.getenv("BCCH_PASS")
    if not usuario or not password:
        raise EnvironmentError(
            "Faltan las variables de entorno BCCH_USER o BCCH_PASS."
        )

    url = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
=======
        ValueError si la API rechaza la peticion (Codigo != 0).
    """
    usuario = os.getenv("BCCH_USER")
    password = os.getenv("BCCH_PASS") 

    url =  "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
    params = {
        "user": usuario,
        "pass": password,
        "function": "GetSeries",
        "timeseries": codigo,
        "firstdate": desde,
        "lastdate": hasta,
    }

    respuesta = requests.get(url, params=params, timeout=30)
<<<<<<< HEAD
    respuesta.raise_for_status()
    datos = respuesta.json()

    #Chequeo explícito
=======
    datos = respuesta.json()

    #Chequeo explicito
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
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
<<<<<<< HEAD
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
=======
    #Bloque no ejecutable sin 'python extract.py'; se ignora al importar.
    df_ipc = get_series("G073.IPC.IND.2023.M")
    df_uf = get_series("F073.UFF.PRE.Z.D")

    df_ipc.to_csv("C:/Users/OAD/Documents/bcentral-inflacion/bcch-inflacion-pipeline/data/raw/ipc_raw.csv", index=False)
    df_uf.to_csv("C:/Users/OAD/Documents/bcentral-inflacion/bcch-inflacion-pipeline/data/raw/uf_raw.csv", index=False)
    
    print(f"IPC extraido: {df_ipc.shape}, guardado en data/raw/ipc_raw.csv")
    print(f"UF extraido: {df_uf.shape}, guardado en data/raw/uf_raw.csv")
>>>>>>> 0a767d3590f324cc772793d148cbe1f3da08d965
