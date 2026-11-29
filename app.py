import os
import sqlite3
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "lsr_technology.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("LSR_SECRET_KEY", "CHANGE-ME-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

ROLES = {
    "admin": "Administration",
    "teacher": "Enseignant",
    "student": "Élève",
    "parent": "Parent"
}

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','teacher','student','parent')),
        created_at TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        author_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(author_id) REFERENCES users(id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        details TEXT DEFAULT '',
        due_date TEXT DEFAULT '',
        author_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(author_id) REFERENCES users(id)
    )""")
    db.commit()
    db.close()

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Connecte-toi pour accéder à cet espace.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

@app.context_processor
def inject_globals():
    return {"school_name": "LSR TECHNOLOGY", "motto": "DISCIPLINE • TRAVAIL • EXCELLENCE",
            "roles": ROLES, "year": datetime.now().year}

@app.route("/")
def home():
    db = get_db()
    announcements = db.execute(
        "SELECT a.*, u.full_name FROM announcements a JOIN users u ON u.id=a.author_id ORDER BY a.id DESC LIMIT 4"
    ).fetchall()
    return render_template("home.html", announcements=announcements)

@app.route("/connexion", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            flash("Connexion réussie. Bienvenue !", "success")
            return redirect(url_for("dashboard"))
        flash("Identifiants incorrects.", "danger")
    return render_template("login.html")

@app.route("/deconnexion")
def logout():
    session.clear()
    flash("Tu es maintenant déconnecté.", "info")
    return redirect(url_for("home"))

@app.route("/tableau-de-bord")
@login_required
def dashboard():
    db = get_db()
    announcements = db.execute(
        "SELECT a.*, u.full_name FROM announcements a JOIN users u ON u.id=a.author_id ORDER BY a.id DESC LIMIT 5"
    ).fetchall()
    tasks = db.execute(
        "SELECT t.*, u.full_name FROM tasks t JOIN users u ON u.id=t.author_id ORDER BY t.id DESC LIMIT 6"
    ).fetchall()
    counts = {
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "announcements": db.execute("SELECT COUNT(*) FROM announcements").fetchone()[0],
        "tasks": db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    }
    return render_template("dashboard.html", announcements=announcements, tasks=tasks, counts=counts)

@app.route("/actualites", methods=["GET", "POST"])
def news():
    db = get_db()
    if request.method == "POST":
        if session.get("role") not in ("admin", "teacher"):
            abort(403)
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if title and body:
            db.execute("INSERT INTO announcements(title,body,author_id,created_at) VALUES(?,?,?,?)",
                       (title, body, session["user_id"], datetime.now().isoformat(timespec="minutes")))
            db.commit()
            flash("Actualité publiée.", "success")
            return redirect(url_for("news"))
        flash("Remplis le titre et le contenu.", "warning")
    announcements = db.execute(
        "SELECT a.*,u.full_name FROM announcements a JOIN users u ON u.id=a.author_id ORDER BY a.id DESC"
    ).fetchall()
    return render_template("news.html", announcements=announcements)

@app.route("/travail", methods=["GET", "POST"])
@login_required
def work():
    db = get_db()
    if request.method == "POST":
        if session.get("role") not in ("admin", "teacher"):
            abort(403)
        title = request.form.get("title", "").strip()
        details = request.form.get("details", "").strip()
        due_date = request.form.get("due_date", "").strip()
        if title:
            db.execute("INSERT INTO tasks(title,details,due_date,author_id,created_at) VALUES(?,?,?,?,?)",
                       (title, details, due_date, session["user_id"], datetime.now().isoformat(timespec="minutes")))
            db.commit()
            flash("Travail ajouté.", "success")
            return redirect(url_for("work"))
        flash("Le titre est obligatoire.", "warning")
    tasks = db.execute(
        "SELECT t.*,u.full_name FROM tasks t JOIN users u ON u.id=t.author_id ORDER BY t.id DESC"
    ).fetchall()
    return render_template("work.html", tasks=tasks)

@app.route("/gestion-comptes", methods=["GET", "POST"])
@roles_required("admin")
def accounts():
    db = get_db()
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "")
        if not full_name or not username or len(password) < 10 or role not in ROLES:
            flash("Vérifie les champs. Le mot de passe doit contenir au moins 10 caractères.", "warning")
        else:
            try:
                db.execute(
                    "INSERT INTO users(full_name,username,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                    (full_name, username, generate_password_hash(password), role,
                     datetime.now().isoformat(timespec="minutes"))
                )
                db.commit()
                flash("Compte créé avec succès.", "success")
            except sqlite3.IntegrityError:
                flash("Ce nom d'utilisateur existe déjà.", "danger")
    users = db.execute("SELECT id,full_name,username,role,created_at FROM users ORDER BY id DESC").fetchall()
    return render_template("accounts.html", users=users)

@app.route("/laboratoire")
def lab():
    return render_template("lab.html")

@app.errorhandler(403)
def forbidden(error):
    return render_template("message.html", title="Accès refusé",
                           message="Ton compte ne dispose pas des autorisations nécessaires."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("message.html", title="Page introuvable",
                           message="Cette page n'existe pas ou a été déplacée."), 404

@app.cli.command("init-db")
def init_db_command():
    init_db()
    print("Base de données initialisée.")

@app.cli.command("create-admin")
def create_admin_command():
    import getpass
    init_db()
    name = input("Nom complet : ").strip()
    username = input("Nom d'utilisateur : ").strip()
    password = getpass.getpass("Mot de passe (10 caractères minimum) : ")
    if len(password) < 10:
        print("Mot de passe trop court.")
        return
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("INSERT INTO users(full_name,username,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                   (name, username, generate_password_hash(password), "admin",
                    datetime.now().isoformat(timespec="minutes")))
        db.commit()
        print("Compte administrateur créé.")
    except sqlite3.IntegrityError:
        print("Ce nom d'utilisateur existe déjà.")
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    app.run(debug=False) 