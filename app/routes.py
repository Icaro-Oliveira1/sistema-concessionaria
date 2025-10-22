# app/routes.py

from flask import Blueprint, jsonify, request, render_template, redirect, url_for
from .services import FrotaService

bp = Blueprint('api', __name__, url_prefix='/')
service = FrotaService()

# --- ROTAS DA INTERFACE WEB (VEÍCULOS) ---

@bp.route('/')
def index():
    return redirect(url_for('api.listar_veiculos_html'))

@bp.route('/estoque', methods=['GET'])
def listar_veiculos_html():
    filtros = {
        'busca': request.args.get('busca'),
        'categoria': request.args.get('categoria'),
        'local_fabricacao': request.args.get('local_fabricacao'),
        'preco_min': request.args.get('preco_min', type=float),
        'preco_max': request.args.get('preco_max', type=float),
        'status_estoque': request.args.get('status_estoque') # Novo filtro
    }
    veiculos, erro = service.listar_todos_veiculos(**filtros)
    if erro:
        return "Ocorreu um erro ao buscar os veículos: " + erro, 500
    return render_template('estoque.html', veiculos=veiculos, **filtros)

@bp.route('/veiculos/novo', methods=['GET', 'POST'])
def adicionar_veiculo():
    if request.method == 'POST':
        dados_formulario = request.form.to_dict()
        try:
            dados_formulario['ano_fabricacao'] = int(dados_formulario['ano_fabricacao'])
            dados_formulario['ano_modelo'] = int(dados_formulario['ano_modelo'])
            dados_formulario['preco_venda'] = float(dados_formulario['preco_venda'])
            dados_formulario['quilometragem'] = int(dados_formulario.get('quilometragem', 0))
        except (ValueError, TypeError):
            return render_template('formulario_veiculo.html', erro="Erro: campos de ano, preço e KM devem ser numéricos.", veiculo=dados_formulario)
        
        _, erro = service.inserir_veiculo(dados_formulario)
        if erro:
            return render_template('formulario_veiculo.html', erro=erro, veiculo=dados_formulario)
        return redirect(url_for('api.listar_veiculos_html'))
    return render_template('formulario_veiculo.html')

@bp.route('/veiculos/<int:id>')
def detalhes_veiculo(id):
    veiculo, erro = service.buscar_veiculo_por_id(id)
    if erro: return "Ocorreu um erro: " + erro, 500
    if not veiculo: return "Veículo não encontrado", 404
    return render_template('detalhes_veiculo.html', veiculo=veiculo)

@bp.route('/veiculos/<int:id>/alterar', methods=['GET', 'POST'])
def alterar_veiculo(id):
    if request.method == 'POST':
        dados_formulario = request.form.to_dict()
        try:
            dados_formulario['ano_fabricacao'] = int(dados_formulario['ano_fabricacao'])
            dados_formulario['ano_modelo'] = int(dados_formulario['ano_modelo'])
            dados_formulario['preco_venda'] = float(dados_formulario['preco_venda'])
            dados_formulario['quilometragem'] = int(dados_formulario.get('quilometragem', 0))
        except (ValueError, TypeError):
            dados_formulario['id'] = id
            return render_template('formulario_veiculo.html', erro="Erro: campos de ano, preço e KM devem ser numéricos.", veiculo=dados_formulario)

        _, erro = service.alterar_veiculo(id, dados_formulario)
        if erro:
            dados_formulario['id'] = id
            return render_template('formulario_veiculo.html', erro=erro, veiculo=dados_formulario)
        return redirect(url_for('api.listar_veiculos_html'))
    
    veiculo, erro = service.buscar_veiculo_por_id(id)
    if erro: return "Erro ao buscar veículo: " + erro, 500
    if not veiculo: return "Veículo não encontrado", 404
    return render_template('formulario_veiculo.html', veiculo=veiculo)

@bp.route('/veiculos/<int:id>/remover', methods=['POST'])
def remover_veiculo(id):
    sucesso, mensagem = service.remover_veiculo(id)
    if not sucesso:
        return "Erro ao remover veículo: " + mensagem, 500
    return redirect(url_for('api.listar_veiculos_html'))

@bp.route('/estoque/relatorio')
def relatorio_estoque():
    relatorio_dados, erro = service.gerar_relatorio_estoque()
    if erro:
        return "Ocorreu um erro ao gerar o relatório: " + erro, 500
    return render_template('relatorio.html', relatorio=relatorio_dados)

# --- ROTAS DA API (PARA PROGRAMAS, USANDO JSON) ---
@bp.route('/api/veiculos', methods=['GET'])
def listar_veiculos_api():
    veiculos, erro = service.listar_todos_veiculos()
    if erro: return jsonify({"erro": erro}), 500
    return jsonify(veiculos)