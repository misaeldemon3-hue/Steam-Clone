from flask import Flask, render_template, request, redirect, session
import sqlite3
import requests
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "clave_secreta"

API_KEY = "ffb9012df5a848d8a09b53075603aa72"


# ===== CONEXIÓN DB =====
def conectar():
    return sqlite3.connect("database.db")


# ===== CREAR TABLAS =====
def crear_db():
    con = conectar()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS juegos(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        genero TEXT,
        calificacion INTEGER,
        imagen TEXT,
        link TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS usuarios(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT UNIQUE,
        password TEXT
    )
    """)

    con.commit()
    con.close()

crear_db()


# ===== LOGIN =====
@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        user = request.form["user"]
        password = request.form["password"]

        con = conectar()
        cur = con.cursor()
        cur.execute("SELECT * FROM usuarios WHERE user=?", (user,))
        data = cur.fetchone()
        con.close()

        if data and check_password_hash(data[2], password):
            session["user"] = user
            return redirect("/home")
        else:
            error = "❌ Usuario o contraseña incorrectos"

    return render_template("login.html", error=error)


# ===== REGISTRO =====
@app.route("/registro", methods=["GET", "POST"])
def registro():
    error = None

    if request.method == "POST":
        user = request.form["user"]
        password = generate_password_hash(request.form["password"])

        try:
            con = conectar()
            cur = con.cursor()
            cur.execute("INSERT INTO usuarios(user,password) VALUES(?,?)",
                        (user, password))
            con.commit()
            con.close()
            return redirect("/")
        except:
            error = "⚠️ El usuario ya existe"

    return render_template("registro.html", error=error)


# ===== HOME =====
@app.route("/home", methods=["GET", "POST"])
def home():
    if "user" not in session:
        return redirect("/")

    con = conectar()
    cur = con.cursor()

    # AGREGAR JUEGO
    if request.method == "POST":
        nombre = request.form["nombre"]
        genero = request.form["genero"]
        calificacion = request.form["calificacion"]

        imagen = request.form.get("imagen")
        link = request.form.get("link")

        # 🔥 IMAGEN + LINK AUTOMÁTICO
        if not imagen or imagen.strip() == "":
            try:
                url = f"https://api.rawg.io/api/games?key=ffb9012df5a848d8a09b53075603aa72&search={nombre}"
                respuesta = requests.get(url).json()

                if "results" in respuesta and len(respuesta["results"]) > 0:
                    juego_api = respuesta["results"][0]

                    # 🎮 Imagen real
                    imagen = juego_api["background_image"]

                    # 🔗 Link automático
                    if juego_api["website"]:
                        link = juego_api["website"]
                    else:
                        link = f"https://pivigames.blog/?s={nombre}"

                else:
                    imagen = "https://via.placeholder.com/300x200?text=No+Game"
                    link = f"https://pivigames.blog/?s={nombre}"

            except:
                imagen = "https://via.placeholder.com/300x200?text=Error"
                link = f"https://pivigames.blog/?s={nombre}"

        # 💾 GUARDAR EN DB
        cur.execute(
            "INSERT INTO juegos(nombre,genero,calificacion,imagen,link) VALUES(?,?,?,?,?)",
            (nombre, genero, calificacion, imagen, link)
        )
        con.commit()

    # BUSCADOR
    buscar = request.args.get("buscar")

    if buscar:
        cur.execute(
            "SELECT * FROM juegos WHERE nombre LIKE ?",
            ('%' + buscar + '%',)
        )
    else:
        cur.execute("SELECT * FROM juegos")

    juegos = cur.fetchall()
    con.close()

    return render_template("index.html", juegos=juegos)


# ===== ELIMINAR =====
@app.route("/eliminar/<int:id>")
def eliminar(id):
    con = conectar()
    cur = con.cursor()
    cur.execute("DELETE FROM juegos WHERE id=?", (id,))
    con.commit()
    con.close()
    return redirect("/home")


# ===== LOGOUT =====
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ===== RUN (PARA LOCAL Y RENDER) =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=5000, debug=True)