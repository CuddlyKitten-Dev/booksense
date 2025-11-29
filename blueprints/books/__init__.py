from flask import Blueprint

books = Blueprint(
    "books",
    __name__,
    template_folder="templates",
    static_folder = "static",
    url_prefix="/books"
)
from . import routes