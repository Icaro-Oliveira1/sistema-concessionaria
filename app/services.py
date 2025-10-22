# app/services.py
from psycopg2 import errors
from .db import get_db_connection

# --- SERVIÇO PARA GERENCIAR VEÍCULOS ---
class FrotaService:
    def listar_todos_veiculos(self, busca=None, categoria=None, local_fabricacao=None, preco_min=None, preco_max=None, status_estoque=None):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = "SELECT id, marca, modelo, ano_fabricacao, ano_modelo, cor, quilometragem, preco_venda, categoria, local_fabricacao, quantidade_estoque FROM veiculos"
            conditions = []
            params = []

            # Filtros de Texto
            if busca:
                conditions.append("(marca ILIKE %s OR modelo ILIKE %s)")
                params.extend([f"%{busca}%", f"%{busca}%"])
            if categoria:
                conditions.append("categoria ILIKE %s")
                params.append(f"%{categoria}%")
            if local_fabricacao:
                conditions.append("local_fabricacao ILIKE %s")
                params.append(f"%{local_fabricacao}%")

            # Filtros de Preço
            if preco_min is not None:
                conditions.append("preco_venda >= %s")
                params.append(preco_min)
            if preco_max is not None:
                conditions.append("preco_venda <= %s")
                params.append(preco_max)

            # NOVO FILTRO DE ESTOQUE
            if status_estoque == 'disponivel':
                conditions.append("quantidade_estoque > 0")
            elif status_estoque == 'vendido':
                conditions.append("quantidade_estoque = 0")
            elif status_estoque == 'baixo':
                conditions.append("quantidade_estoque > 0 AND quantidade_estoque < 5")

            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            
            sql += " ORDER BY id;"
            cur.execute(sql, params)
            
            colunas = [desc[0] for desc in cur.description]
            veiculos_lista = [dict(zip(colunas, row)) for row in cur.fetchall()]
            cur.close()
            return veiculos_lista, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()
    
    # ... O RESTO DOS MÉTODOS DA FROTASERVICE CONTINUAM IGUAIS ...
    def inserir_veiculo(self, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = """INSERT INTO veiculos (chassi, marca, modelo, ano_fabricacao, ano_modelo, quilometragem, cor, preco_venda, categoria, quantidade_estoque, local_fabricacao)
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;"""
            cur.execute(sql, (dados['chassi'], dados['marca'], dados['modelo'], dados['ano_fabricacao'], dados['ano_modelo'], dados.get('quilometragem', 0), dados.get('cor'), dados['preco_venda'], dados.get('categoria'), dados.get('quantidade_estoque', 1), dados.get('local_fabricacao')))
            novo_id = cur.fetchone()[0]
            conn.commit()
            cur.close()
            return {**dados, 'id': novo_id}, None
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe um veículo cadastrado com este chassi."
        except Exception as e:
            if conn: conn.rollback()
            return None, f"Ocorreu um erro inesperado: {e}"
        finally:
            if conn: conn.close()

    def buscar_veiculo_por_id(self, veiculo_id):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM veiculos WHERE id = %s;", (veiculo_id,))
            veiculo_tupla = cur.fetchone()
            if veiculo_tupla:
                colunas = [desc[0] for desc in cur.description]
                cur.close()
                return dict(zip(colunas, veiculo_tupla)), None
            cur.close()
            return None, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def alterar_veiculo(self, veiculo_id, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = """UPDATE veiculos SET chassi=%s, marca=%s, modelo=%s, ano_fabricacao=%s, 
                         ano_modelo=%s, preco_venda=%s, cor=%s, quilometragem=%s, categoria=%s, local_fabricacao=%s 
                     WHERE id = %s;"""
            cur.execute(sql, (dados['chassi'], dados['marca'], dados['modelo'], dados['ano_fabricacao'], dados['ano_modelo'], dados['preco_venda'], dados.get('cor'), dados['quilometragem'], dados.get('categoria'), dados.get('local_fabricacao'), veiculo_id))
            conn.commit()
            cur.close()
            return self.buscar_veiculo_por_id(veiculo_id)
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe outro veículo cadastrado com este chassi."
        except Exception as e:
            if conn: conn.rollback()
            return None, f"Ocorreu um erro inesperado: {e}"
        finally:
            if conn: conn.close()

    def remover_veiculo(self, veiculo_id):
        conn = get_db_connection()
        if not conn: return False, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM veiculos WHERE id = %s;", (veiculo_id,))
            if cur.rowcount == 0: return False, "Veículo não encontrado"
            conn.commit()
            cur.close()
            return True, "Veículo removido com sucesso"
        except Exception as e:
            if conn: conn.rollback()
            return False, str(e)
        finally:
            if conn: conn.close()

    def gerar_relatorio_estoque(self):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = """
                SELECT 
                    COUNT(*) AS total_veiculos, 
                    SUM(preco_venda * quantidade_estoque) AS valor_total_estoque,
                    AVG(preco_venda) AS preco_medio, 
                    MAX(preco_venda) AS veiculo_mais_caro,
                    MIN(preco_venda) AS veiculo_mais_barato, 
                    AVG(quilometragem) AS media_km 
                FROM veiculos
                WHERE quantidade_estoque > 0;
            """
            cur.execute(sql)
            dados = cur.fetchone()
            relatorio = {}
            if dados and dados[0] > 0: # Verifica se há algum resultado
                relatorio = {
                    "total_veiculos": dados[0], "valor_total_estoque": dados[1] or 0, 
                    "preco_medio": dados[2] or 0, "veiculo_mais_caro": dados[3] or 0, 
                    "veiculo_mais_barato": dados[4] or 0, "media_km": dados[5] or 0
                }
            cur.close()
            return relatorio, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

# --- SERVIÇO PARA GERENCIAR CLIENTES ---
class ClienteService:
    # ... A CLASSE ClienteService CONTINUA AQUI, SEM ALTERAÇÕES ...
    def listar_todos_clientes(self, busca=None):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        clientes = []
        try:
            cur = conn.cursor()
            sql = "SELECT id, nome, email, telefone FROM clientes"
            params = []
            if busca:
                sql += " WHERE nome ILIKE %s OR email ILIKE %s"
                params.extend([f"%{busca}%", f"%{busca}%"])
            sql += " ORDER BY nome;"
            cur.execute(sql, params)
            for row in cur.fetchall():
                clientes.append({"id": row[0], "nome": row[1], "email": row[2], "telefone": row[3]})
            cur.close()
            return clientes, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def inserir_cliente(self, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = """INSERT INTO clientes (nome, email, telefone, time_futebol, assiste_one_piece, cidade_origem) 
                     VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;"""
            cur.execute(sql, (dados['nome'], dados['email'], dados.get('telefone'), dados.get('time_futebol'), dados.get('assiste_one_piece') == 'on', dados.get('cidade_origem')))
            novo_id = cur.fetchone()[0]
            conn.commit()
            cur.close()
            return {**dados, 'id': novo_id}, None
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe um cliente cadastrado com este e-mail."
        except Exception as e:
            if conn: conn.rollback()
            return None, str(e)
        finally:
            if conn: conn.close()

    def buscar_cliente_por_id(self, cliente_id):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM clientes WHERE id = %s;", (cliente_id,))
            cliente_tupla = cur.fetchone()
            if cliente_tupla:
                colunas = [desc[0] for desc in cur.description]
                cur.close()
                return dict(zip(colunas, cliente_tupla)), None
            cur.close()
            return None, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def alterar_cliente(self, cliente_id, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = """UPDATE clientes SET nome=%s, email=%s, telefone=%s, time_futebol=%s, 
                         assiste_one_piece=%s, cidade_origem=%s WHERE id = %s;"""
            cur.execute(sql, (dados['nome'], dados['email'], dados.get('telefone'), dados.get('time_futebol'), dados.get('assiste_one_piece') == 'on', dados.get('cidade_origem'), cliente_id))
            conn.commit()
            cur.close()
            return self.buscar_cliente_por_id(cliente_id)
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe outro cliente cadastrado com este e-mail."
        except Exception as e:
            if conn: conn.rollback()
            return None, str(e)
        finally:
            if conn: conn.close()

    def remover_cliente(self, cliente_id):
        conn = get_db_connection()
        if not conn: return False, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM clientes WHERE id = %s;", (cliente_id,))
            if cur.rowcount == 0: return False, "Cliente não encontrado"
            conn.commit()
            cur.close()
            return True, "Cliente removido com sucesso"
        except Exception as e:
            if conn: conn.rollback()
            return False, str(e)
        finally:
            if conn: conn.close()

# --- SERVIÇO PARA GERENCIAR VENDEDORES ---
class VendedorService:
    def listar_todos_vendedores(self, busca=None):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        vendedores = []
        try:
            cur = conn.cursor()
            sql = "SELECT id, nome, matricula FROM vendedores"
            params = []
            if busca:
                sql += " WHERE nome ILIKE %s OR matricula ILIKE %s"
                params.extend([f"%{busca}%", f"%{busca}%"])
            sql += " ORDER BY nome;"
            cur.execute(sql, params)
            for row in cur.fetchall():
                vendedores.append({"id": row[0], "nome": row[1], "matricula": row[2]})
            cur.close()
            return vendedores, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def inserir_vendedor(self, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = "INSERT INTO vendedores (nome, matricula) VALUES (%s, %s) RETURNING id;"
            cur.execute(sql, (dados['nome'], dados['matricula']))
            novo_id = cur.fetchone()[0]
            conn.commit()
            cur.close()
            return {**dados, 'id': novo_id}, None
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe um vendedor cadastrado com esta matrícula."
        except Exception as e:
            if conn: conn.rollback()
            return None, str(e)
        finally:
            if conn: conn.close()
    
    def buscar_vendedor_por_id(self, vendedor_id):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM vendedores WHERE id = %s;", (vendedor_id,))
            vendedor_tupla = cur.fetchone()
            if vendedor_tupla:
                colunas = [desc[0] for desc in cur.description]
                cur.close()
                return dict(zip(colunas, vendedor_tupla)), None
            cur.close()
            return None, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def alterar_vendedor(self, vendedor_id, dados):
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        try:
            cur = conn.cursor()
            sql = "UPDATE vendedores SET nome=%s, matricula=%s WHERE id = %s;"
            cur.execute(sql, (dados['nome'], dados['matricula'], vendedor_id))
            conn.commit()
            cur.close()
            return self.buscar_vendedor_por_id(vendedor_id)
        except errors.UniqueViolation:
            if conn: conn.rollback()
            return None, "Erro: Já existe um vendedor cadastrado com esta matrícula."
        except Exception as e:
            if conn: conn.rollback()
            return None, str(e)
        finally:
            if conn: conn.close()

    def remover_vendedor(self, vendedor_id):
        conn = get_db_connection()
        if not conn: return False, "Erro de conexão"
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM vendedores WHERE id = %s;", (vendedor_id,))
            if cur.rowcount == 0: return False, "Vendedor não encontrado"
            conn.commit()
            cur.close()
            return True, "Vendedor removido com sucesso"
        except Exception as e:
            if conn: conn.rollback()
            return False, str(e)
        finally:
            if conn: conn.close()

# --- SERVIÇO PARA GERENCIAR PEDIDOS (VENDAS) ---
class PedidoService:
    def processar_venda(self, dados_venda):
        """
        Executa a lógica de negócio para uma nova venda dentro de uma única transação.
        1. Verifica o estoque do veículo.
        2. Calcula o desconto do cliente.
        3. Cria o registro do pedido.
        4. Cria o item do pedido.
        5. Atualiza (diminui) o estoque do veículo.
        Se qualquer passo falhar, desfaz tudo (rollback).
        """
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"

        try:
            cur = conn.cursor()
            
            # Converte os IDs para inteiros
            id_cliente = int(dados_venda['id_cliente'])
            id_vendedor = int(dados_venda['id_vendedor'])
            id_veiculo = int(dados_venda['id_veiculo'])

            # 1. VERIFICA ESTOQUE (com bloqueio de linha para segurança)
            cur.execute("SELECT preco_venda, quantidade_estoque FROM veiculos WHERE id = %s FOR UPDATE;", (id_veiculo,))
            veiculo = cur.fetchone()
            if not veiculo or veiculo[1] <= 0:
                raise Exception("Veículo não encontrado ou sem estoque.")
            
            preco_original = veiculo[0]

            # 2. CALCULA DESCONTO (usando a função do PostgreSQL)
            cur.execute("SELECT calcular_desconto_cliente(%s);", (id_cliente,))
            percentual_desconto = cur.fetchone()[0]
            valor_desconto = preco_original * percentual_desconto
            valor_final = preco_original - valor_desconto

            # 3. CRIA O PEDIDO
            sql_pedido = """
                INSERT INTO pedidos (id_cliente, id_vendedor, valor_total, desconto_aplicado, forma_pagamento)
                VALUES (%s, %s, %s, %s, %s) RETURNING id;
            """
            cur.execute(sql_pedido, (id_cliente, id_vendedor, valor_final, valor_desconto, dados_venda['forma_pagamento']))
            id_pedido_novo = cur.fetchone()[0]

            # 4. CRIA O ITEM DO PEDIDO
            sql_item_pedido = """
                INSERT INTO itens_pedido (id_pedido, id_veiculo, quantidade, preco_unitario)
                VALUES (%s, %s, %s, %s);
            """
            cur.execute(sql_item_pedido, (id_pedido_novo, id_veiculo, 1, preco_original))

            # 5. ATUALIZA (BAIXA) O ESTOQUE
            sql_update_estoque = "UPDATE veiculos SET quantidade_estoque = quantidade_estoque - 1 WHERE id = %s;"
            cur.execute(sql_update_estoque, (id_veiculo,))

            # Se tudo deu certo até aqui, confirma a transação
            conn.commit()
            cur.close()
            return {"id_pedido": id_pedido_novo}, None

        except Exception as e:
            # Se qualquer erro ocorreu, desfaz todas as operações
            if conn: conn.rollback()
            return None, f"Erro ao processar a venda: {e}"
        finally:
            if conn: conn.close()

    def listar_pedidos_por_cliente(self, id_cliente):
        """Busca todos os pedidos de um cliente específico usando a VIEW."""
        conn = get_db_connection()
        if not conn: return None, "Erro de conexão"
        pedidos = []
        try:
            cur = conn.cursor()
            
            
            sql = """
                SELECT pedido_id, data_pedido, vendedor_nome, marca, modelo, 
                       quantidade, subtotal, desconto_aplicado, valor_total
                FROM vw_vendas_detalhadas 
                WHERE cliente_id = %s
                ORDER BY data_pedido DESC;
            """
            
            
            cur.execute(sql, (id_cliente,))
            
            colunas = [desc[0] for desc in cur.description]
            for row in cur.fetchall():
                pedidos.append(dict(zip(colunas, row)))

            cur.close()
            return pedidos, None
        except Exception as e:
            return None, str(e)
        finally:
            if conn: conn.close()

    def gerar_relatorio_vendas_vendedor(self, mes, ano):
            """
            Gera um relatório de vendas agrupado por vendedor para um determinado mês e ano.
            """
            conn = get_db_connection()
            if not conn: return None, "Erro de conexão"
            relatorio = []
            try:
                cur = conn.cursor()
                # Esta query usa JOIN para conectar vendedores a pedidos,
                # EXTRACT para filtrar por mês e ano,
                # GROUP BY para agrupar os resultados por vendedor,
                # e funções de agregação (COUNT, SUM) para calcular os totais.
                sql = """
                    SELECT 
                        v.nome AS vendedor_nome,
                        COUNT(p.id) AS total_vendas,
                        SUM(p.valor_total) AS valor_arrecadado
                    FROM vendedores v
                    JOIN pedidos p ON v.id = p.id_vendedor
                    WHERE 
                        EXTRACT(MONTH FROM p.data_pedido) = %s AND 
                        EXTRACT(YEAR FROM p.data_pedido) = %s
                    GROUP BY v.nome
                    ORDER BY valor_arrecadado DESC;
                """
                cur.execute(sql, (mes, ano))
                
                colunas = [desc[0] for desc in cur.description]
                for row in cur.fetchall():
                    relatorio.append(dict(zip(colunas, row)))

                cur.close()
                return relatorio, None
            except Exception as e:
                return None, str(e)
            finally:
                if conn: conn.close()
