import json
from flask import Flask, render_template, url_for, session, redirect, request
from blueprints.api import api_bp
from blueprints.auth import auth
from blueprints.error import flerror
from blueprints.admin import adminis
from blueprints.books import books
from blueprints.api.db import db #Banco de Dados

app = Flask(__name__)
app.secret_key = "IGA12*2"

# region Blueprints
app.register_blueprint(auth)
app.register_blueprint(api_bp)
app.register_blueprint(flerror)
app.register_blueprint(adminis)
app.register_blueprint(books)
# endregion


@app.route("/")
@app.route("/menu")
def index():
    if not session.get("auth"):
        return redirect("/login")
    
    genero_id = request.args.get('genero')
    subgenero_id = request.args.get('subgenero') 
    search_term = request.args.get('search')

    # region G e S generos
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM genero")
    generos = cursor.fetchall()
    genero = []
    subgeneros = []
    for g in generos:
        if g["genero_id"] is None or g["genero_id"] == "NULL":
            genero.append(g)
        else:
            subgeneros.append(g)
    # endregion

    # Query dos livros COM FILTROS
    query = """
    SELECT l.id, l.nome, l.image_path,
    GROUP_CONCAT(DISTINCT a.nome) as autores
    FROM livros l
    LEFT JOIN autor_has_livros ahl ON l.id = ahl.livros_id
    LEFT JOIN autor a ON ahl.autor_id = a.id
    """
    
    params = []
    
    # Aplicar filtros
    where_conditions = []
    
    if search_term:
        where_conditions.append("(l.nome LIKE %s OR a.nome LIKE %s)")
        params.extend([f'%{search_term}%', f'%{search_term}%'])
    
    if genero_id:
        where_conditions.append("""
            l.id IN (
                SELECT livros_id FROM genero_has_livros 
                WHERE genero_id = %s
            )
        """)
        params.append(genero_id)
    
    if subgenero_id:
        where_conditions.append("""
            l.id IN (
                SELECT livros_id FROM genero_has_livros 
                WHERE genero_id = %s
            )
        """)
        params.append(subgenero_id)
    
    # Adicionar WHERE se houver filtros
    if where_conditions:
        query += " WHERE " + " AND ".join(where_conditions)
    
    query += " GROUP BY l.id"
    
    cursor.execute(query, params)
    livrosfeed = cursor.fetchall()

    cursor.close()

    return render_template("menu.html", 
                         livros=livrosfeed, 
                         genero=genero, 
                         subgenero=subgeneros,
                         genero_selecionado=genero_id,
                         subgenero_selecionado=subgenero_id,
                         search_selecionado=search_term)


@app.route("/about")
def about():
    if not session.get("auth"):
        return redirect("/login")
    
    with open("static/data/credits.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    return render_template("about.html", pessoas=data["pessoas"])



if __name__ == "__main__":
    app.run(port=8080,debug=True)