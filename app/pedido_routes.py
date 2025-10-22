# app/pedido_routes.py

from flask import Blueprint, render_template, request, flash, redirect, url_for
from .services import ClienteService, VendedorService, FrotaService, PedidoService

import datetime


bp_pedidos = Blueprint('pedidos', __name__, url_prefix='/vendas')

cliente_service = ClienteService()
vendedor_service = VendedorService()
frota_service = FrotaService()
pedido_service = PedidoService() # Instanciamos o novo serviço

@bp_pedidos.route('/novo', methods=['GET'])
def nova_venda_form():
    id_veiculo = request.args.get('id_veiculo', type=int)
    veiculo_selecionado = None
    erro_veiculo = None
    if id_veiculo:
        veiculo_selecionado, erro = frota_service.buscar_veiculo_por_id(id_veiculo)
        if erro or not veiculo_selecionado:
            erro_veiculo = "Veículo não encontrado ou erro ao buscar."
        elif veiculo_selecionado['quantidade_estoque'] <= 0:
            erro_veiculo = f"O veículo '{veiculo_selecionado['marca']} {veiculo_selecionado['modelo']}' não tem estoque."
            veiculo_selecionado = None
    
    clientes, _ = cliente_service.listar_todos_clientes()
    vendedores, _ = vendedor_service.listar_todos_vendedores()

    return render_template(
        'pedidos/formulario.html', 
        clientes=clientes, 
        vendedores=vendedores, 
        veiculo=veiculo_selecionado,
        erro_veiculo=erro_veiculo
    )

# --- NOVA ROTA PARA PROCESSAR A VENDA ---
@bp_pedidos.route('/novo', methods=['POST'])
def processar_nova_venda():
    dados_formulario = request.form.to_dict()
    
    novo_pedido, erro = pedido_service.processar_venda(dados_formulario)

    if erro:
        # Se der erro, exibe uma mensagem de erro e redireciona de volta ao estoque
        flash(f"Falha na venda: {erro}", "danger")
        return redirect(url_for('api.listar_veiculos_html'))

    # Se der certo, exibe uma mensagem de sucesso
    flash(f"Venda #{novo_pedido['id_pedido']} registrada com sucesso!", "success")
    return redirect(url_for('api.listar_veiculos_html'))

@bp_pedidos.route('/relatorio/vendedor')
def relatorio_vendas_vendedor():
    # Pega o mês e o ano da URL, se existirem
    mes = request.args.get('mes', type=int)
    ano = request.args.get('ano', type=int)
    
    dados_relatorio = None
    erro = None

    if mes and ano:
        dados_relatorio, erro = pedido_service.gerar_relatorio_vendas_vendedor(mes, ano)
    
    # Gera dados para os formulários
    ano_atual = datetime.datetime.now().year
    anos_disponiveis = range(ano_atual, ano_atual - 5, -1)
    meses = [
        {"val": 1, "nome": "Janeiro"}, {"val": 2, "nome": "Fevereiro"},
        {"val": 3, "nome": "Março"}, {"val": 4, "nome": "Abril"},
        {"val": 5, "nome": "Maio"}, {"val": 6, "nome": "Junho"},
        {"val": 7, "nome": "Julho"}, {"val": 8, "nome": "Agosto"},
        {"val": 9, "nome": "Setembro"}, {"val": 10, "nome": "Outubro"},
        {"val": 11, "nome": "Novembro"}, {"val": 12, "nome": "Dezembro"}
    ]

    return render_template(
        'pedidos/relatorio_vendedor.html',
        relatorio=dados_relatorio,
        erro=erro,
        meses=meses,
        anos=anos_disponiveis,
        mes_selecionado=mes,
        ano_selecionado=ano
    )