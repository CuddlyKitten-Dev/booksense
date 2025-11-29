from flask import jsonify
from . import flerror

@flerror.errorhandler(404)
def er404(error):
    return "Erro 404: Página não encontrada", 404

@flerror.errorhandler(500)
def erserver(error):
    return "Erro 500: Problemas no servidor, volte mais tarde...", 500