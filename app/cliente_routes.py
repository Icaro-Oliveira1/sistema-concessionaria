from flask import Blueprint, request, render_template, redirect, url_for
from .services import ClienteService, PedidoService

# Cria o Blueprint para agrupar as rotas de clientes
bp_clientes = Blueprint('clientes', __name__, url_prefix='/clientes')

# Instancia os serviços que esta seção da aplicação vai usar
cliente_service = ClienteService()
pedido_service = PedidoService()

@bp_clientes.route('/')
def listar_clientes_html():
    """Rota para listar todos os clientes, com busca opcional."""
    termo_busca = request.args.get('busca', None)
    clientes, erro = cliente_service.listar_todos_clientes(busca=termo_busca)
    if erro:
        return "Ocorreu um erro ao buscar os clientes: " + erro, 500
    return render_template('clientes/lista.html', clientes=clientes, busca=termo_busca)

@bp_clientes.route('/novo', methods=['GET', 'POST'])
def adicionar_cliente():
    """Rota para exibir o formulário de novo cliente (GET) e processá-lo (POST)."""
    if request.method == 'POST':
        dados_formulario = request.form.to_dict()
        _, erro = cliente_service.inserir_cliente(dados_formulario)
        if erro:
            return render_template('clientes/formulario.html', erro=erro, cliente=dados_formulario)
        return redirect(url_for('clientes.listar_clientes_html'))
    return render_template('clientes/formulario.html')

@bp_clientes.route('/<int:id>')
def detalhes_cliente(id):
    """Rota para exibir os detalhes de um cliente e seu histórico de pedidos."""
    # 1. Busca os dados do cliente
    cliente, erro_c = cliente_service.buscar_cliente_por_id(id)
    if erro_c: 
        return "Ocorreu um erro ao buscar o cliente: " + erro_c, 500
    if not cliente: 
        return "Cliente não encontrado", 404
    
    # 2. Busca o histórico de pedidos deste cliente
    pedidos_cliente, erro_p = pedido_service.listar_pedidos_por_cliente(id)
    if erro_p: 
        return "Ocorreu um erro ao buscar o histórico de pedidos: " + erro_p, 500

    # 3. Renderiza o template, passando ambos os conjuntos de dados
    return render_template('clientes/detalhes.html', cliente=cliente, pedidos=pedidos_cliente)

@bp_clientes.route('/<int:id>/alterar', methods=['GET', 'POST'])
def alterar_cliente(id):
    """Rota para exibir o formulário de edição (GET) e processá-lo (POST)."""
    if request.method == 'POST':
        dados_formulario = request.form.to_dict()
        _, erro = cliente_service.alterar_cliente(id, dados_formulario)
        if erro:
            dados_formulario['id'] = id
            return render_template('clientes/formulario.html', erro=erro, cliente=dados_formulario)
        return redirect(url_for('clientes.listar_clientes_html'))
    
    cliente, erro = cliente_service.buscar_cliente_por_id(id)
    if erro: 
        return "Erro ao buscar cliente: " + erro, 500
    if not cliente: 
        return "Cliente não encontrado", 404
    return render_template('clientes/formulario.html', cliente=cliente)

@bp_clientes.route('/<int:id>/remover', methods=['POST'])
def remover_cliente(id):
    """Rota para processar a remoção de um cliente."""
    sucesso, mensagem = cliente_service.remover_cliente(id)
    if not sucesso:
        return "Erro ao remover cliente: " + mensagem, 500
    return redirect(url_for('clientes.listar_clientes_html'))