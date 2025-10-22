-- Limpa o banco de dados (se já existir) para garantir um estado limpo
DROP TABLE IF EXISTS itens_pedido CASCADE;
DROP TABLE IF EXISTS pedidos CASCADE;
DROP TABLE IF EXISTS veiculos CASCADE;
DROP TABLE IF EXISTS clientes CASCADE;
DROP TABLE IF EXISTS vendedores CASCADE;
DROP VIEW IF EXISTS vw_vendas_detalhadas;
DROP FUNCTION IF EXISTS calcular_desconto_cliente(INTEGER);

-- Tabela de Veículos
CREATE TABLE veiculos (
    id SERIAL PRIMARY KEY,
    chassi VARCHAR(17) NOT NULL UNIQUE,
    marca VARCHAR(100) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    categoria VARCHAR(50),
    ano_fabricacao INTEGER NOT NULL,
    ano_modelo INTEGER NOT NULL,
    quilometragem INTEGER NOT NULL DEFAULT 0 CHECK (quilometragem >= 0),
    cor VARCHAR(50),
    preco_venda NUMERIC(10, 2) NOT NULL CHECK (preco_venda >= 0),
    quantidade_estoque INTEGER NOT NULL DEFAULT 1 CHECK (quantidade_estoque >= 0),
    local_fabricacao VARCHAR(100), 
    data_entrada_estoque TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    data_atualizacao TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Tabela de Clientes
CREATE TABLE clientes (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    telefone VARCHAR(20),
    time_futebol VARCHAR(100),
    assiste_one_piece BOOLEAN DEFAULT FALSE,
    cidade_origem VARCHAR(100)
);

-- Tabela de Vendedores
CREATE TABLE vendedores (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    matricula VARCHAR(50) NOT NULL UNIQUE
);

-- Tabela de Pedidos
CREATE TABLE pedidos (
    id SERIAL PRIMARY KEY,
    data_pedido TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    valor_total NUMERIC(10, 2) NOT NULL,
    desconto_aplicado NUMERIC(10, 2) DEFAULT 0,
    forma_pagamento VARCHAR(50),
    status_pagamento VARCHAR(50) DEFAULT 'pendente',
    id_cliente INTEGER NOT NULL,
    id_vendedor INTEGER NOT NULL,
    CONSTRAINT fk_cliente FOREIGN KEY(id_cliente) REFERENCES clientes(id),
    CONSTRAINT fk_vendedor FOREIGN KEY(id_vendedor) REFERENCES vendedores(id)
);

-- Tabela de Itens do Pedido
CREATE TABLE itens_pedido (
    id SERIAL PRIMARY KEY,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(10, 2) NOT NULL,
    id_pedido INTEGER NOT NULL,
    id_veiculo INTEGER NOT NULL,
    CONSTRAINT fk_pedido FOREIGN KEY(id_pedido) REFERENCES pedidos(id) ON DELETE CASCADE,
    CONSTRAINT fk_veiculo FOREIGN KEY(id_veiculo) REFERENCES veiculos(id)
);

--- CRIAÇÃO DE ÍNDICES PARA PERFORMANCE ---
CREATE INDEX idx_veiculos_marca_modelo ON veiculos (marca, modelo);
CREATE INDEX idx_pedidos_id_cliente ON pedidos (id_cliente);
CREATE INDEX idx_pedidos_id_vendedor ON pedidos (id_vendedor);
CREATE INDEX idx_itens_pedido_id_pedido ON itens_pedido (id_pedido);
CREATE INDEX idx_itens_pedido_id_veiculo ON itens_pedido (id_veiculo);


--- CRIAÇÃO DA VIEW ---
CREATE VIEW vw_vendas_detalhadas AS
SELECT 
    p.id AS pedido_id,
    p.data_pedido,
    c.id AS cliente_id,
    c.nome AS cliente_nome,
    v.nome AS vendedor_nome,
    ve.marca,
    ve.modelo,
    ip.quantidade,
    ip.preco_unitario,
    (ip.quantidade * ip.preco_unitario) as subtotal,
    p.desconto_aplicado, 
    p.valor_total        
FROM pedidos p
JOIN clientes c ON p.id_cliente = c.id
JOIN vendedores v ON p.id_vendedor = v.id
JOIN itens_pedido ip ON p.id = ip.id_pedido
JOIN veiculos ve ON ip.id_veiculo = ve.id;


--- CRIAÇÃO DA FUNÇÃO (STORED PROCEDURE) ---
CREATE OR REPLACE FUNCTION calcular_desconto_cliente(p_id_cliente INTEGER)
RETURNS NUMERIC AS $$
DECLARE
    percentual_desconto NUMERIC := 0.0;
    cliente_rec RECORD;
BEGIN
    SELECT time_futebol, assiste_one_piece, cidade_origem
    INTO cliente_rec
    FROM clientes
    WHERE id = p_id_cliente;

    IF cliente_rec.time_futebol ILIKE 'Flamengo' OR 
       cliente_rec.assiste_one_piece = TRUE OR 
       cliente_rec.cidade_origem ILIKE 'Sousa' THEN
        percentual_desconto := 0.10; -- 10% de desconto
    END IF;

    RETURN percentual_desconto;
END;
$$ LANGUAGE plpgsql;