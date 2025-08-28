from flask import Flask, render_template, request, redirect, url_for, session, flash, g
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# ================== CONFIG ==================
app = Flask(__name__)
app.secret_key = "ALLAHDIDIT17"
DATABASE = "todo.db"

# ================== DB CONNECTION ==================
def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row  # access rows like dicts
        g.db = conn
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    db.commit()

# ================== ROUTES ==================
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("todo"))
    return redirect(url_for("login"))

# ---------- REGISTER ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if not username or not password:
            flash("Username and password required", "error")
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(password)

        db = get_db()
        try:
            db.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_pw))
            db.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already taken", "error")

    return render_template("register.html")

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Welcome, {username}!", "success")
            return redirect(url_for("todo"))
        else:
            flash("Invalid username or password", "error")

    return render_template("login.html")

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ---------- TODO ----------
@app.route("/todo", methods=["GET", "POST"])
def todo():
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()

    if request.method == "POST":
        task = request.form["task"]
        if task:
            db.execute("INSERT INTO todos (user_id, task) VALUES (?, ?)", (session["user_id"], task))
            db.commit()
            flash("Task added!", "success")
        return redirect(url_for("todo"))

    todos = db.execute("SELECT * FROM todos WHERE user_id = ?", (session["user_id"],)).fetchall()
    pending = db.execute("SELECT * FROM todos WHERE user_id = ? AND completed = 0", (session["user_id"],)).fetchall()
    completed = db.execute("SELECT * FROM todos WHERE user_id = ? AND completed = 1", (session["user_id"],)).fetchall()

    return render_template("todo.html", todos=todos, pending=pending, completed=completed)

# ---------- COMPLETE ----------
@app.route("/complete/<int:id>")
def complete(id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()
    db.execute("UPDATE todos SET completed = 1 WHERE id = ? AND user_id = ?", (id, session["user_id"]))
    db.commit()
    flash("Task marked as complete!", "success")
    return redirect(url_for("todo"))

# ---------- DELETE ----------
@app.route("/delete/<int:id>")
def delete(id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()
    db.execute("DELETE FROM todos WHERE id = ? AND user_id = ?", (id, session["user_id"]))
    db.commit()
    flash("Task deleted.", "info")
    return redirect(url_for("todo"))

# ================== MAIN ==================
if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)
