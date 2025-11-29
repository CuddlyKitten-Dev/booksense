from flask import abort, render_template, request, session, redirect, url_for
from . import books
from ..api.db import db

# aqui sera a parte de pegar e renderizar os livros


@books.route("/book/<int:livro_id>")
def book_view(livro_id):
    cursor = db.cursor(dictionary=True)
    
    # Buscar dados do livro
    cursor.execute("""
    SELECT l.*,
       GROUP_CONCAT(DISTINCT a.nome) as autores,
       GROUP_CONCAT(DISTINCT g.nome) as generos,
       GROUP_CONCAT(DISTINCT app.nome) as apps
    FROM livros l
    LEFT JOIN autor_has_livros ahl ON l.id = ahl.livros_id
    LEFT JOIN autor a ON ahl.autor_id = a.id
    LEFT JOIN genero_has_livros ghl ON l.id = ghl.livros_id
    LEFT JOIN genero g ON ghl.genero_id = g.id
    LEFT JOIN app_has_livros appl ON l.id = appl.livros_id
    LEFT JOIN app ON appl.app_id = app.id
    WHERE l.id = %s
    GROUP BY l.id;
    """, (livro_id,))

    livro = cursor.fetchone()

    if not livro:
        return abort(404)

    # Buscar reviews do livro
    cursor.execute("""
    SELECT r.*, u.nome as usuario_nome 
    FROM review r 
    JOIN usuario u ON r.usuario_id = u.id 
    WHERE r.livros_id = %s 
    ORDER BY r.dtcria DESC
    """, (livro_id,))
    
    reviews = cursor.fetchall()
    cursor.close()

    return render_template("book_view.html", livro=livro, reviews=reviews)
    
    # tem pegar nome do autor, generos, reviews, e outros 
@books.route("/sandreview", methods=["POST"])
def sandreview():
    # Verificar se usuário está logado
    if not session.get("user"):
        return redirect(url_for("auth.login"))
    
    # Pegar dados do formulário
    estrelas = request.form.get("stars")
    review_texto = request.form.get("review-text")
    livro_id = request.form.get("id_livro")  # ← IMPORTANTE: id do livro
    
    # Validar dados
    if not all([estrelas, review_texto, livro_id]):
        return "Dados incompletos", 400
    
    cursor = db.cursor()
    
    try:
        # 1. Buscar o ID do usuário pelo email da sessão
        cursor.execute("SELECT id FROM usuario WHERE email=%s", (session["user"],))
        usuario = cursor.fetchone()
        
        if not usuario:
            return "Usuário não encontrado", 400
            
        usuario_id = usuario[0]
        
        # 2. Inserir a review
        from datetime import date
        hoje = date.today()
        
        cursor.execute("""
            INSERT INTO review (texto, estrela, dtcria, livros_id, usuario_id) 
            VALUES (%s, %s, %s, %s, %s)
        """, (review_texto, estrelas, hoje, livro_id, usuario_id))
        
        db.commit()
        cursor.close()
        
        # Redirecionar de volta para a página do livro
        return redirect(url_for('books.book_view', livro_id=livro_id))
        
    except Exception as e:
        db.rollback()
        cursor.close()
        return f"Erro ao enviar review: {str(e)}", 500



