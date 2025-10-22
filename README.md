# Sistema de Gerenciamento de Concessionária 

Este projeto é um sistema web completo para a simulação de uma concessionária de veículos, desenvolvido em Python com o framework Flask e um banco de dados PostgreSQL. A aplicação permite o gerenciamento de estoque, clientes, vendedores e um fluxo de venda transacional.

O projeto foi desenvolvido como parte da disciplina de Banco de Dados, focando na aplicação de conceitos avançados como `Stored Procedures`, `Views`, `Indexes` e `Integridade Referencial`.

## Funcionalidades Principais

* **CRUD de Veículos:** Gerenciamento completo do estoque, incluindo cadastro, edição, remoção e visualização de detalhes.
* **CRUD de Clientes:** Gerenciamento da carteira de clientes.
* **CRUD de Vendedores:** Gerenciamento da equipe de vendas.
* **Filtros Avançados de Estoque:**
    * Busca por nome, categoria ou faixa de preço.
    * Filtro por local de fabricação (ex: "Mari").
    * Filtro de status: Apenas Disponíveis (Estoque > 0), Apenas Vendidos (Estoque = 0) ou Estoque Baixo (< 5).
* **Fluxo de Venda Transacional:**
    * Sistema de venda que garante a consistência dos dados (`COMMIT`/`ROLLBACK`).
    * Baixa automática do estoque do veículo (`quantidade_estoque - 1`) ao finalizar a venda.
    * Cálculo automático de desconto (regra de negócio via `FUNCTION` no DB).
* **Relatórios e Visualizações:**
    * **Relatório de Estoque:** Visão geral do valor total do estoque, preço médio, etc. (considerando apenas veículos disponíveis).
    * **Relatório Mensal de Vendas:** Ranking de vendedores por número de vendas e valor total arrecadado em um determinado mês/ano.
    * **Perfil do Cliente:** Exibição do histórico completo de pedidos de cada cliente, com detalhes de descontos e valores.

---

## Como Rodar o Projeto

Siga os passos abaixo para executar a aplicação localmente.

### Pré-requisitos

* [Git](https://git-scm.com/downloads)
* [Python 3.10+](https://www.python.org/downloads/)
* [Docker](https://www.docker.com/products/docker-desktop/) (Docker Desktop precisa estar rodando)

---

### Instruções de Instalação

**1. Clonar o Repositório**
**2. Configurar o Ambiente Python:**
Recomenda-se o uso de um ambiente virtual (`venv`).
```bash
# Criar o ambiente virtual
python3 -m venv venv

# Ativar o ambiente
# No Windows (PowerShell):
.\venv\Scripts\activate
# No macOS/Linux:
source venv/bin/activate
```

**3. Instalar as Dependências:**
Com o ambiente ativado, instale as bibliotecas Python necessárias.
```bash
pip install -r requirements.txt
```

**4. Subir o Banco de Dados (Docker):**
Este comando irá criar e rodar o container do PostgreSQL em segundo plano.
```bash
docker-compose up -d
```
*(Aguarde alguns segundos para o banco de dados iniciar completamente)*

**5. Inicializar o Banco de Dados:**
Este script Python irá executar o arquivo `sql/01_schema.sql` para criar todas as tabelas, a VIEW, a FUNCTION e os índices.
```bash
python init_db.py
```
*(Se tudo der certo, você verá a mensagem "Tabelas e funções criadas com sucesso!")*

**6. Rodar a Aplicação Flask:**
```bash
python run.py
```

**7. Acessar a Aplicação:**
Abra seu navegador e acesse:
[http://127.0.0.1:5000/](http://127.0.0.1:5000/)

---

## Análise da Arquitetura e Conceitos de Banco de Dados

Esta seção detalha as decisões de design e como os requisitos avançados de banco de dados foram implementados.

### 1. O Modelo Relacional (As Tabelas)

O banco é composto por 5 tabelas principais que modelam o negócio:

* **Entidades Principais:** `veiculos`, `clientes`, `vendedores`. Elas representam os "atores" do nosso sistema.
* **Tabelas Transacionais:** `pedidos` e `itens_pedido`. Elas registram as ações que conectam as entidades.

#### A Importância da Tabela `itens_pedido`

A tabela `itens_pedido` é a **"cola"** que resolve o relacionamento "Muitos-para-Muitos" (N-N) entre `pedidos` e `veiculos`.

* **O Problema:** Um `pedido` pode ter vários `veiculos`, e um mesmo modelo de `veiculo` pode estar em vários `pedidos`.
* **A Solução:** `itens_pedido` é uma tabela de junção. Cada linha nela conecta um `id_pedido` a um `id_veiculo`, especificando a quantidade e o preço daquele item dentro daquela venda.
* **Onde é Usada:**
    1.  **Ao Salvar uma Venda:** Em `PedidoService.processar_venda`, após criar um `pedido`, nós imediatamente criamos um `itens_pedido` para ligar o carro àquela transação.
    2.  **Ao Ler Relatórios:** Na nossa `VIEW`, ela é a ponte que nos permite saber *quais carros* foram vendidos em *cada pedido*.

### 2. Integridade Referencial (FOREIGN KEY)

**O que é?** É a "cola" que garante a **consistência** dos nossos dados. Ela é uma regra do banco que impede a criação de dados "órfãos".

**Como usamos?** Através de `CONSTRAINT FOREIGN KEY`.

* **Exemplo Prático:** `CONSTRAINT fk_cliente FOREIGN KEY(id_cliente) REFERENCES clientes(id)` na tabela `pedidos`.
* **O que ela faz?** Garante que é **impossível** criar um pedido para um `id_cliente` que não exista na tabela `clientes`.
* **Benefício (Demonstrado por Erro):** Isso também nos protege. Ao tentar deletar um cliente que já fez um pedido, o banco de dados **bloqueia a ação** e retorna o erro `violates foreign key constraint "fk_cliente"`. Isso não é um bug do sistema, mas sim a **prova** de que nossa integridade referencial está funcionando, protegendo o histórico de vendas contra exclusão acidental.

### 3. Otimização de Performance (INDEX)

**O que são?** São como o **índice de um livro**. Eles são uma estrutura de dados extra que o banco de dados usa para encontrar informações muito mais rápido, sem precisar ler a tabela inteira (o "Full Table Scan").

**Como usamos?** O `INDEX` não é "usado" diretamente no código Python. Nós o **criamos** no `schema.sql`, e o otimizador de queries do PostgreSQL o **usa automaticamente** para acelerar nossas buscas.

* **Exemplo 1:** `CREATE INDEX idx_veiculos_marca_modelo ON veiculos (marca, modelo);`
    * **Onde é usado:** Automaticamente, sempre que o usuário usa a **barra de busca** da tela de Estoque. A query `WHERE marca ILIKE ...` se torna quase instantânea.
* **Exemplo 2:** `CREATE INDEX idx_pedidos_id_cliente ON pedidos (id_cliente);`
    * **Onde é usado:** Automaticamente, quando consultamos a `VIEW` ou buscamos o **Histórico de Pedidos** de um cliente. A operação de `JOIN` entre `pedidos` e `clientes` é drasticamente acelerada.

### 4. Funcionalidades Avançadas (VIEW e FUNCTION)

#### 4.1. A `VIEW`: `vw_vendas_detalhadas`

* **O que é?** É uma **"Tabela Virtual"**. É um `SELECT` complexo (com 5 `JOIN`s) que fica salvo no banco de dados como se fosse uma tabela normal.
* **Propósito:** Simplificar o código Python. Em vez de escrever uma query gigante e complexa na aplicação, nós centralizamos essa complexidade no banco.
* **Onde é Usada:** No método `listar_pedidos_por_cliente` (em `PedidoService`). Nosso código Python faz uma consulta simples e limpa:
    ```sql
    SELECT ... FROM vw_vendas_detalhadas WHERE cliente_id = %s;
    ```

#### 4.2. A `FUNCTION`: `calcular_desconto_cliente` (Stored Procedure)

* **O que é?** É um **"mini-programa"** que mora dentro do banco de dados. Ela pode ter lógica (`IF/THEN`), variáveis e retornar um valor.
* **Propósito:** Isolar e centralizar a **regra de negócio** do desconto (se o cliente é de Sousa, assiste One Piece, etc.).
* **Onde é Usada:** No método `processar_venda` (em `PedidoService`). Nosso código Python não sabe *como* o desconto é calculado; ele apenas confia no banco:
    ```python
    # 1. Pergunta ao banco qual o desconto
    cur.execute("SELECT calcular_desconto_cliente(%s);", (id_cliente,))
    # 2. Pega a resposta (ex: 0.10)
    percentual_desconto = cur.fetchone()[0]
    ```
* **Benefício:** Se a regra do desconto mudar, alteramos apenas a função no banco, sem tocar na aplicação.

### 5. Padrões de Código (Python + SQL)

#### 5.1. `RETURNING id` e `fetchone()[0]`

* **O que é?** Ao fazer um `INSERT`, usamos a cláusula `RETURNING id`. Isso faz com que o PostgreSQL, na mesma operação, já nos devolva o novo `id` que ele acabou de gerar.
* **Por que `fetchone()[0]`?** A biblioteca Python (`psycopg2`) retorna esse ID como uma tupla, por exemplo `(25,)`. O `fetchone()` pega a tupla, e o `[0]` extrai o valor de dentro dela.
* **Onde Usamos?**
    1.  **Ao criar um veículo:** Para poder redirecionar o usuário para a página de detalhes do carro recém-criado.
    2.  **Ao criar uma venda (Crucial):** Nós pegamos o `id_pedido_novo` para usá-lo imediatamente ao inserir o `itens_pedido`, criando a ligação correta entre as tabelas.

#### 5.2. Tratamento de Erros (ex: `errors.UniqueViolation`)

* **O que é?** No `services.py`, usamos blocos `try...except` para capturar erros específicos do banco de dados.
* **Propósito:** Converter erros técnicos do banco (como `UniqueViolation` quando um chassi é duplicado) em mensagens amigáveis para o usuário (ex: "Erro: Já existe um veículo cadastrado com este chassi.").

## Estrutura do Projeto

```
.
├── app/                  # Contém toda a lógica da aplicação Flask
│   ├── templates/        # Arquivos HTML (divididos por módulo)
│   ├── __init__.py       # Factory da aplicação (create_app)
│   ├── cliente_routes.py # Rotas para o módulo de Clientes
│   ├── db.py             # Lógica de conexão com o DB
│   ├── pedido_routes.py  # Rotas para o módulo de Vendas
│   ├── routes.py         # Rotas para o módulo de Veículos (Estoque)
│   ├── services.py       # Lógica de negócio (Classes de Serviço)
│   └── vendedor_routes.py# Rotas para o módulo de Vendedores
├── sql/                  # Scripts SQL
│   └── 01_schema.sql     # Schema completo (Tabelas, View, Function, Indices)
├── .gitignore            # Arquivos a serem ignorados pelo Git
├── docker-compose.yml    # Configuração do container PostgreSQL
├── init_db.py            # Script para inicializar o banco de dados
├── README.md             # Este arquivo
├── requirements.txt      # Dependências Python
└── run.py                # Ponto de entrada para rodar a aplicação
```