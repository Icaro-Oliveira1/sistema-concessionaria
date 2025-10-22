# app/db.py

import psycopg2
import os

# Pega as configurações do banco a partir de variáveis de ambiente
# ou usa valores padrão.
DB_NAME = os.getenv("DB_NAME", "concessionaria_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "minhasenhaforte")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

def get_db_connection():
    """Função auxiliar para criar e retornar a conexão com o banco."""
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME, user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return None