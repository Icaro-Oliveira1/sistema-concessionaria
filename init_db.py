# init_db.py

import os
import psycopg2
import time


DB_NAME = "concessionaria_db"
DB_USER = "postgres"
DB_PASS = "minhasenhaforte"
DB_HOST = "localhost"
DB_PORT = "5432"

def inicializar_banco():
    """Conecta ao banco e executa os scripts SQL para criar a estrutura."""
    conn = None
    tentativas = 5
    while tentativas > 0:
        try:
            print("Tentando conectar ao banco de dados PostgreSQL...")
            conn = psycopg2.connect(
                dbname=DB_NAME, user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT
            )
            print("Conexão bem-sucedida!")
            break
        except psycopg2.OperationalError:
            tentativas -= 1
            print(f"Não foi possível conectar. O container pode estar iniciando. Tentando novamente em 5 segundos... ({tentativas} restantes)")
            time.sleep(5)
    
    if conn is None:
        print("Falha ao conectar ao banco de dados após várias tentativas.")
        return

    try:
        cur = conn.cursor()
        sql_folder_path = os.path.join(os.path.dirname(__file__), 'sql')
        scripts = sorted([f for f in os.listdir(sql_folder_path) if f.endswith('.sql')])

        for script_name in scripts:
            print(f"Executando script: {script_name}...")
            with open(os.path.join(sql_folder_path, script_name), 'r', encoding='utf-8') as f:
                sql_content = f.read()
                cur.execute(sql_content)

        conn.commit()
        cur.close()
        print("Banco de dados inicializado com sucesso!")

    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Erro ao inicializar o banco de dados: {error}")
    finally:
        if conn is not None:
            conn.close()
            print("Conexão com o banco fechada.")

if __name__ == '__main__':
    inicializar_banco()