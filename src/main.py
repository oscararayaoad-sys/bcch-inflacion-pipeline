"""
MAIN - Orquestador del pipeline de inflacion BCCh.
Ejecuta extract -> transform -> load en secuencia, con logging y reintentos.
"""
import sys
import time
import logging
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

LOG_DIR = RAIZ / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

from extract import get_series
from transform import procesar_series
from load import crear_engine, cargar_a_postgres
# Configuramos el logging.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

#Series
SERIE_IPC = "G073.IPC.IND.2023.M"
SERIE_UF = "F073.UFF.PRE.Z.D"

def extraer_con_reintentos(codigo, nombre, intentos=3, espera=5):
    """
    Llama a get_series con reintentos entre fallos transitorios.
    
    Parametros:
        codigo (str): seriesId del BCCh.
        nombre (str): nombre legible de la serie, para los logs.
        intentos (int): cuantas veces intentar antes de rendirse.
        espera (int): segundos de pausa entre intentos.
    Devuelve:
        pd.DataFrame con la serie extraida.

    Lanza:
        La ultima excepcion si se agotan todos los intentos.
    """
    for intento in range(1, intentos + 1):
        try:
            df = get_series(codigo)
            logger.info(f"Extraccion de {nombre} completada: {df.shape[0]} filas")
            return df
        except Exception as e:
            logger.warning(f"Fallo al extraer {nombre} (intento {intento} de {intentos}): {e}")
            if intento < intentos:
                time.sleep(espera)
            else: 
                logger.error(f"Extraccion de {nombre} fallo tras {intentos} intentos")
                raise

                
def main():
    """
    Ejecuta el pipeline completo de principio a fin.
    """
    logger.info("=== Pipeline iniciado ===")

    try:
        #1. Extract
        df_ipc = extraer_con_reintentos(SERIE_IPC, "IPC")
        df_uf = extraer_con_reintentos(SERIE_UF, "UF")

        # 2. Transform
        df_final = procesar_series(df_ipc, df_uf)
        logger.info(f"Transformacion completada: {df_final.shape}")

        processed_dir = RAIZ / "data" / "processed"
        processed_dir.mkdir(parents=True, exist_ok=True)
        df_final.to_csv(processed_dir / "inflacion_procesada.csv", index=False)
        logger.info("CSV procesado guardado en disco.")
        
        #3. Load
        engine = crear_engine()
        n = cargar_a_postgres(df_final, engine)
        logger.info(f"Carga completada: {n} registros en inflacion_mensual")

        logger.info("=== Pipeline finalizado con exito ===")

    except Exception as e:
        logger.error(f"Pipeline abortado por un error: {e}")
        raise


if __name__ == "__main__":
    main()