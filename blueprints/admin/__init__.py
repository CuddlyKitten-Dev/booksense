from flask import Blueprint

adminis = Blueprint(
    "adminis",
    __name__,
    template_folder="templates",
    static_folder="static",
    url_prefix="/admin"
)

from . import routes