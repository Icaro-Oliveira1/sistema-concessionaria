# app/__init__.py
from flask import Flask

def create_app():
    app = Flask(__name__, template_folder='templates')
    app.config['SECRET_KEY'] = 'uma-chave-secreta-muito-forte'

    from . import routes
    app.register_blueprint(routes.bp)

    from . import cliente_routes
    app.register_blueprint(cliente_routes.bp_clientes)

    from . import vendedor_routes
    app.register_blueprint(vendedor_routes.bp_vendedores)

    from . import pedido_routes
    app.register_blueprint(pedido_routes.bp_pedidos)

    return app