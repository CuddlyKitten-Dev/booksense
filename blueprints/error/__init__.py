from flask import Blueprint

flerror = Blueprint(
    "error",
    __name__,
    template_folder="templates"
)

from . import routes