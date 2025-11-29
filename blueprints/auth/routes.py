from . import auth
import os
import random
from flask import request, redirect,session,render_template
from ..api.db import db

cursor = db.cursor()


@auth.route("/log", methods=["POST"])
def log():
    email = request.form["email"]
    senha = request.form["password"]

    # CORREÇÃO: Remover "nome" depois de user_image
    cursor.execute("SELECT id, password, isAdmin, nome, user_image FROM usuario WHERE email=%s", (email,))
    user = cursor.fetchone()

    if not user:
        return render_template("login.html", error="Conta não encontrada.")

    if user[1] != senha:
        return render_template("login.html", error="Senha incorreta.")

    # Login válido
    session["user"] = email
    session["user_name"] = user[3]  # nome
    session["auth"] = True
    session["user_image"] = user[4]  # user_image
    session["isAdmin"] = bool(user[2])
    
    if user[2] == 1:
        return redirect("/admin/dashboard")
    return redirect("/menu")


import os
import random

def get_random_user_image():
    """Retorna o nome de uma imagem aleatória da pasta icons"""
    try:
        icons_path = os.path.join(os.path.dirname(__file__), '..', 'static', 'icons')
        if os.path.exists(icons_path):
            images = [f for f in os.listdir(icons_path) 
                     if os.path.isfile(os.path.join(icons_path, f)) and
                     f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))]
            
            if images:
                return random.choice(images)
        
        return "default-user.jpg"
    except:
        return "default-user.jpg"

@auth.route("/sing", methods=["POST"])
def sing():
    nome = request.form["name"]
    email = request.form["email"]
    senha = request.form["password"]
    bday = request.form["bday"]

    # Verifica se já existe
    cursor.execute("SELECT id FROM usuario WHERE email=%s", (email,))
    user = cursor.fetchone()

    if user:
        return redirect("/singup")

    # Obtém imagem aleatória
    user_image = get_random_user_image()
    
    print(f"Usuário {nome} criado com imagem: {user_image}")  # Para debug

    # Cria novo usuário
    cursor.execute(
        "INSERT INTO usuario (nome, email, password, datanasc, user_image) VALUES (%s, %s, %s, %s, %s)",
        (nome, email, senha, bday, user_image)
    )
    db.commit()

    return redirect("/login")



@auth.route("/logout") #Aqui é a função de terminar sessão
def logout():
    session.clear()
    return redirect("/login")

# region Paginas
@auth.route("/login")
def login():
    if session.get("auth"):
        logout()
    return render_template("login.html")

@auth.route("/singup")
def singup():
    if session.get("auth"):
        logout()
    return render_template("singup.html")
# endregion