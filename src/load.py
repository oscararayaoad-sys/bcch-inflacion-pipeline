"""
Etapa 3 - LOAD
Carga idempotente a PostgreSQL (INSERT ... ON CONFLICT) y carga incremental.
Usa SQLAlchemy para la conexion.
"""
import pandas as pd
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

def crear_engine():
    """
    Crea el engine de conexión a PostgreSQL usando credenciales del .env.

    Devuelve:
        sqlalchemy.Engine: motor listo para abrir conexiones.
    """
    pg_user = os.getenv("PG_USER")
    pg_password = os.getenv("PG_PASSWORD")
    pg_host = os.getenv("PG_HOST")
    pg_port = os.getenv("PG_PORT")
    pg_db = os.getenv("PG_DATABASE")

    required_vars = {
    "PG_USER": pg_user,
    "PG_PASSWORD": pg_password,
    "PG_HOST": pg_host,
    "PG_PORT": pg_port,
    "PG_DATABASE": pg_db,
    }
    faltantes = [k for k, v in required_vars.items() if not v]
    if faltantes:
        raise EnvironmentError(
            f"Faltan variables de entorno de PostgreSQL: {', '.join(faltantes)}"
        )

    connection_string = (
        f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
    )
    return create_engine(connection_string)

def cargar_a_postgres(df, engine):
    """
    Carga idempotente del DataFrame a la tabla inflacion_mensual. Actualiza meses pre-existentes
    
    Parametros:
        df (pd.DataFrame): tabla procesada con las 6 columnas del pipeline.
        engine (sqlalchemy.Engine): conexion creada por crear_engine().
        
    Devuelve:
        int: cantidad de registros cargados o actualizados.
    """
    upsert_query = text("""
        INSERT INTO inflacion_mensual (mes, ipc_valor, uf_valor, indice_ipc, indice_uf, ipc_var_anual)
        VALUES (:mes, :ipc_valor, :uf_valor, :indice_ipc, :indice_uf, :ipc_var_anual)
        ON CONFLICT (mes)
        DO UPDATE SET
            ipc_valor = EXCLUDED.ipc_valor,
            uf_valor = EXCLUDED.uf_valor,
            indice_ipc = EXCLUDED.indice_ipc,
            indice_uf = EXCLUDED.indice_uf,
            ipc_var_anual = EXCLUDED.ipc_var_anual,
            fecha_actualizacion = NOW()      
""")
    df_limpio = df.astype(object).where(pd.notnull(df), None)
    registros = df_limpio.to_dict(orient="records")

    with engine.connect() as conn:
        conn.execute(upsert_query, registros)
        conn.commit()
    
    return len(registros)


if __name__ == "__main__":
    from pathlib import Path

    # Bloque no ejecutable sin 'python load.py'; se ignora al importar.
    raiz = Path(__file__).resolve().parent.parent
    processed_path = raiz / "data" / "processed" / "inflacion_procesada.csv"

    df_final = pd.read_csv(processed_path, parse_dates=["mes"])

    engine = crear_engine()
    n = cargar_a_postgres(df_final, engine)

    print(f"Cargados/actualizados {n} registros en inflacion_mensual.")