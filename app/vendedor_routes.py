# app/vendedor_routes.py

from flask import Blueprint, request, render_template, redirect, url_for
from .services import VendedorService

bp_vendedores = Blueprint('vendedores', __name__, url_prefix='/vendedores')
service = VendedorService()

@bp_vendedores.route('/')
def listar_vendedores_html():
    vendedores, erro = service.listar_todos_vendedores()
    if erro: return "Erro: " + erro, 500
    return render_template('vendedores/lista.html', vendedores=vendedores)

@bp_vendedores.route('/novo', methods=['GET', 'POST'])
def adicionar_vendedor():
    if request.method == 'POST':
        dados = request.form.to_dict()
        _, erro = service.inserir_vendedor(dados)
        if erro:
            return render_template('vendedores/formulario.html', erro=erro, vendedor=dados)
        return redirect(url_for('vendedores.listar_vendedores_html'))
    return render_template('vendedores/formulario.html')

@bp_vendedores.route('/<int:id>/alterar', methods=['GET', 'POST'])
def alterar_vendedor(id):
    if request.method == 'POST':
        dados = request.form.to_dict()
        _, erro = service.alterar_vendedor(id, dados)
        if erro:
            dados['id'] = id
            return render_template('vendedores/formulario.html', erro=erro, vendedor=dados)
        return redirect(url_for('vendedores.listar_vendedores_html'))
    
    vendedor, erro = service.buscar_vendedor_por_id(id)
    if erro: return "Erro: " + erro, 500
    if not vendedor: return "Vendedor não encontrado", 404
    return render_template('vendedores/formulario.html', vendedor=vendedor)

@bp_vendedores.route('/<int:id>/remover', methods=['POST'])
def remover_vendedor(id):
    sucesso, msg = service.remover_vendedor(id)
    if not sucesso: return "Erro: " + msg, 500
    return redirect(url_for('vendedores.listar_vendedores_html'))