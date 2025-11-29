from . import adminis
import os
from werkzeug.utils import secure_filename
from flask import request, render_template, session, redirect, url_for
from ..api.db import db
from ..api.decorators import admin_access

@adminis.route("/")
@adminis.route("/dashboard")
@admin_access
def admin_menu():
    return render_template("dashboard.html")

# region autores

@adminis.route("/autores")
@admin_access
def autores():
    busca = request.args.get("search", "")  # pega ?q=alguma_coisa
    cun = db.cursor(dictionary=True)

    if busca:
        cun.execute("SELECT * FROM autor WHERE nome LIKE %s", (f"%{busca}%",))
    else:
        cun.execute("SELECT * FROM autor")

    aut = cun.fetchall()
    cun.close()

    return render_template("actors.html", autores=aut, busca=busca)


@adminis.route("/autores/criar", methods=["POST"])
@admin_access
def criar_autor():
    nome = request.form.get("nome")

    if not nome:
        return redirect(url_for("adminis.autores"))

    cun = db.cursor()
    cun.execute("INSERT INTO autor (nome) VALUES (%s);", (nome,))
    db.commit()
    cun.close()

    return redirect(url_for("adminis.autores"))

@adminis.route("/autores/<int:id>/delete", methods=["POST"])
@admin_access
def delete_actor(id):
    cun = db.cursor()
    cun.execute("DELETE FROM autor WHERE id=%s", (id,))
    db.commit()
    cun.close()
    return redirect(url_for("adminis.autores"))


# endregion

# region Livros
@adminis.route("/livros")
@admin_access
def livros():
    search = request.args.get('search', '')
    
    cursor = db.cursor(dictionary=True)
    
    query = """
        SELECT l.id, l.nome, l.image_path,
        GROUP_CONCAT(DISTINCT a.nome) as autores
        FROM livros l
        LEFT JOIN autor_has_livros ahl ON l.id = ahl.livros_id
        LEFT JOIN autor a ON ahl.autor_id = a.id
        WHERE 1=1
    """
    params = []
    
    # Aplicar filtro de busca se existir
    if search:
        query += " AND l.nome LIKE %s"
        params.append(f'%{search}%')
    
    query += " GROUP BY l.id"  # ← ADICIONAR GROUP BY
    
    cursor.execute(query, params)
    livros = cursor.fetchall()
    cursor.close()
    
    return render_template("book_admin.html", livros=livros)

@adminis.route("/livros/delete/<int:idbook>")
@admin_access
def delete_book(idbook):
    cursor = db.cursor(dictionary=True)
    
    try:
        cursor.execute("START TRANSACTION")
        
        # Verificar se livro existe
        cursor.execute("SELECT id FROM livros WHERE id=%s", (idbook,))
        livro = cursor.fetchone()
        
        if not livro:
            cursor.close()
            return redirect(url_for('adminis.livros'))
        
        # Deletar todas as relações
        tabelas_relacao = [
            "autor_has_livros",
            "genero_has_livros", 
            "app_has_livros",
            "review"  # se existir
        ]
        
        for tabela in tabelas_relacao:
            # Tenta deletar, mas não dá erro se a tabela não existir
            try:
                if tabela == "review":
                    cursor.execute(f"DELETE FROM {tabela} WHERE livro_id=%s", (idbook,))
                else:
                    cursor.execute(f"DELETE FROM {tabela} WHERE livros_id=%s", (idbook,))
            except:
                pass  # Tabela pode não existir
        
        # Deletar o livro
        cursor.execute("DELETE FROM livros WHERE id=%s", (idbook,))
        
        db.commit()
        cursor.close()
        
        return redirect(url_for('adminis.livros'))
        
    except Exception as e:
        db.rollback()
        cursor.close()
        return f"Erro ao deletar livro: {str(e)}", 500



@adminis.route("/livros/create")
@admin_access
def create_book():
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
    cursor.execute("SELECT id, nome FROM autor")
    autores = cursor.fetchall()
    cursor.execute("SELECT id, nome FROM app")
    apps = cursor.fetchall()

    return render_template("create_book.html",autores=autores,apps=apps,subgenero=subgeneros, genero=genero)

@adminis.route("/cbook", methods=["POST"])
@admin_access
def cbook():
    cursor = None
    try:
        # Coletar dados do formulário
        nome = request.form.get("nome")
        sinopse = request.form.get("sinopse")
        dataPubli = request.form.get("dataPubli")
        autores_ids = request.form.getlist("autores")
        generos_ids = request.form.getlist("generos")
        subgeneros_ids = request.form.getlist("subgeneros")
        apps_ids = request.form.getlist("apps")
        audiobook = 1 if request.form.get("audiobook") else 0
        libras = 1 if request.form.get("libras") else 0

        # Validações
        if not all([nome, sinopse, dataPubli]):
            return "Preencha todos os campos obrigatórios", 400

        file = request.files.get("file")
        if not file or file.filename == '':
            return "Selecione uma capa para o livro", 400

        # Processar arquivo
        filename = secure_filename(file.filename)
        file.save(os.path.join('static/capes', filename))

        cursor = db.cursor()
        
        # Iniciar transação
        cursor.execute("START TRANSACTION")

        # 1. Inserir livro principal
        cursor.execute(
            "INSERT INTO livros (nome, sinopse, dataPubli, image_path, audiobook, libras) VALUES (%s, %s, %s, %s, %s, %s)",
            (nome, sinopse, dataPubli, filename, audiobook, libras)
        )
        livro_id = cursor.lastrowid

        # 2. Função auxiliar para inserir relações N:N
        def inserir_relacoes(tabela:str, campo_id:str, ids:list):
            if ids:
                valores = [(id, livro_id) for id in ids if id]
                placeholders = ', '.join(['(%s, %s)'] * len(valores))
                flattened = [item for sublist in valores for item in sublist]
                if flattened:
                    cursor.execute(
                        f"INSERT INTO {tabela} ({campo_id}, livros_id) VALUES {placeholders}",
                        flattened
                    )

        # Inserir todas as relações
        inserir_relacoes("autor_has_livros", "autor_id", autores_ids)
        inserir_relacoes("genero_has_livros", "genero_id", generos_ids)
        inserir_relacoes("genero_has_livros", "genero_id", subgeneros_ids)
        inserir_relacoes("app_has_livros", "app_id", apps_ids)

        # Confirmar transação
        db.commit()
        cursor.close()
        
        return redirect(url_for('adminis.livros'))

    except Exception as e:
        if cursor:
            db.rollback()
            cursor.close()
        return f"Erro ao criar livro: {str(e)}", 500

# endregion

# region genero

@adminis.route("/generos")
@admin_access
def generos():
    busca = request.args.get("search", "")
    cursor = db.cursor(dictionary=True)

    if busca:
        cursor.execute("SELECT * FROM genero WHERE nome LIKE %s", (f"%{busca}%",))
    else:
        cursor.execute("SELECT * FROM genero")

    generos = cursor.fetchall()
    
    # Buscar apenas gêneros principais para o select
    cursor.execute("SELECT * FROM genero WHERE genero_id IS NULL")
    generos_principais = cursor.fetchall()
    
    cursor.close()

    return render_template("genero.html", generos=generos, generos_principais=generos_principais, busca=busca)

@adminis.route("/generos/criar", methods=["POST"])
@admin_access
def criar_genero():
    nome = request.form.get("nome")
    genero_pai = request.form.get("genero_pai") or None

    if not nome:
        return redirect(url_for("adminis.generos"))

    cursor = db.cursor()
    cursor.execute("INSERT INTO genero (nome, genero_id) VALUES (%s, %s)", (nome, genero_pai))
    db.commit()
    cursor.close()

    return redirect(url_for("adminis.generos"))

@adminis.route("/generos/<int:id>/delete", methods=["POST"])
@admin_access
def delete_genero(id):
    cursor = db.cursor()
    cursor.execute("DELETE FROM genero WHERE id=%s", (id,))
    db.commit()
    cursor.close()
    return redirect(url_for("adminis.generos"))

# endregion

# region app

@adminis.route("/apps")
@admin_access
def apps():
    busca = request.args.get("search", "")
    cursor = db.cursor(dictionary=True)

    if busca:
        cursor.execute("SELECT * FROM app WHERE nome LIKE %s", (f"%{busca}%",))
    else:
        cursor.execute("SELECT * FROM app")

    apps = cursor.fetchall()
    cursor.close()

    return render_template("app.html", apps=apps, busca=busca)

@adminis.route("/apps/criar", methods=["POST"])
@admin_access
def criar_app():
    nome = request.form.get("nome")
    url = request.form.get("url")

    if not nome:
        return redirect(url_for("adminis.apps"))

    cursor = db.cursor()
    cursor.execute("INSERT INTO app (nome, url) VALUES (%s, %s)", (nome, url))
    db.commit()
    cursor.close()

    return redirect(url_for("adminis.apps"))

@adminis.route("/apps/<int:id>/delete", methods=["POST"])
@admin_access
def delete_app(id):
    cursor = db.cursor()
    cursor.execute("DELETE FROM app WHERE id=%s", (id,))
    db.commit()
    cursor.close()
    return redirect(url_for("adminis.apps"))

# endregion

