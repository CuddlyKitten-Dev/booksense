from flask import jsonify
from . import api_bp
from db import db

cursor = db.cursor()

@api_bp.route("/")
def test():
    pass


