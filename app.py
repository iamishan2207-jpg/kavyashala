import hmac
import os
import secrets
import sqlite3
from flask import Flask, request, redirect, url_for, render_template_string, abort, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "writings.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
CATEGORIES = {
    "Hindi": ["Nazm", "Ghazal", "Chand", "Kavita", "Sher", "Kahani"],
    "English": ["Poetry", "Story", "Stanza", "Article"],
}

KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "secret.key")
if not os.path.exists(KEY_FILE):
    with open(KEY_FILE, "w") as f:
        f.write(secrets.token_hex(32))
with open(KEY_FILE) as f:
    app.secret_key = f.read()
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

def query(sql, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    with con:
        rows = con.execute(sql, args).fetchall()
    con.close()
    return rows

query("""CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY, writer TEXT, title TEXT,
    category TEXT, sub TEXT, body TEXT)""")

query("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)")
query("CREATE TABLE IF NOT EXISTS likes (user_id INTEGER, post_id INTEGER, PRIMARY KEY (user_id, post_id))")
if "user_id" not in [c["name"] for c in query("PRAGMA table_info(posts)")]:
    query("ALTER TABLE posts ADD COLUMN user_id INTEGER")

def csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]
app.jinja_env.globals["csrf"] = csrf

@app.before_request
def check_csrf():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf", ""):
        abort(400, "The page expired. Go back, refresh and try again.")
    if request.method == "POST" and "csrf" not in session:
        abort(400, "Please refresh the page and try again.")

TOP = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kavyashala</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rozha+One&family=Tiro+Devanagari+Hindi:ital@0;1&display=swap">
<style>
body{margin:0;background:#fff7ec;color:#2a1533;font:18px/1.7 "Tiro Devanagari Hindi",Georgia,serif}
a{color:#8d1f63}
.wrap{max-width:760px;margin:auto;padding:0 16px 24px}
header{position:relative;overflow:hidden;text-align:center;color:#fff;padding:36px 16px 70px;background:radial-gradient(circle at 92% 12%,#ffd27a 0 20px,#ffb3472e 22px 42px,transparent 44px),linear-gradient(160deg,#160b35,#4d1459 55%,#b3346c)}
header svg{position:absolute;left:0;bottom:-1px;width:100%;height:50px}
header a{color:#fff;text-decoration:none;font:54px/1.3 "Rozha One",Georgia,serif;display:block;position:relative}
header p{margin:0;position:relative;font-size:20px}
.write{display:block;max-width:280px;margin:4px auto 20px;text-align:center;background:linear-gradient(90deg,#ffb347,#ff7a59);color:#2a1533;font-weight:bold;padding:12px;border-radius:40px;text-decoration:none;box-shadow:0 8px 20px #ff7a5955}
nav{margin:10px 0;text-align:center}
nav a{display:inline-block;margin:4px 2px;padding:2px 15px;background:#fff;border:1px solid #e3b7cf;border-radius:30px;text-decoration:none}
nav b a{background:#4d1459;color:#fff;border-color:#4d1459}
article{background:#fff;border-radius:18px;padding:12px 22px;margin:20px 0;border-top:6px solid #ff7a59;box-shadow:0 10px 28px #4d14591f}
article.English{border-top-color:#2a9d8f}
article h2{margin:6px 0;font-family:"Rozha One",Georgia,serif;font-weight:400}
article small{background:#fdebd8;border-radius:20px;padding:2px 12px}
.excerpt{white-space:pre-line;font-style:italic;max-height:13.6em;overflow:hidden}
.text{white-space:pre-wrap;background:#fff;border-radius:18px;padding:22px;box-shadow:0 10px 28px #4d14591f}
input,select,textarea,button{width:100%;box-sizing:border-box;margin:7px 0;padding:12px;font:inherit;border:1px solid #e3b7cf;border-radius:12px;background:#fff}
button{background:#8d1f63;color:#fff;border:0;cursor:pointer}
a:focus-visible,button:focus-visible{outline:3px solid #ffb347}
footer{text-align:center;border-top:1px dashed #c98aad;margin-top:30px}
.bar{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;justify-content:center;gap:2px 6px;padding:8px;background:#160b35}
.bar a{color:#fff;text-decoration:none;padding:4px 12px;border-radius:20px}
.bar a:hover{background:#ffb347;color:#2a1533}
.bar form{display:flex;gap:6px;order:9;flex-basis:100%;max-width:420px}
.bar input{margin:0;padding:4px 12px}
.bar button{width:auto;margin:0;padding:4px 14px;background:#ffb347;color:#2a1533}
</style>
<div class="bar">
<a href="/">Home</a>
<a href="/write">Write</a>
<form action="/search" role="search"><input type="search" name="q" placeholder="Search writer or title" maxlength="60" value="{{request.args.get('q','')}}" required><button>Search</button></form>
{% if session.user %}<a href="/account">My account</a><a href="/logout">Log out</a>
{% else %}<a href="/login">Log in</a><a href="/signup">Create account</a>{% endif %}
</div>
<header><a href="/">काव्यशाला</a><p>Kavyashala: where your words find readers</p>
<svg viewBox="0 0 600 50" preserveAspectRatio="none" aria-hidden="true"><path fill="#fff7ec" d="M0 30Q150 0 300 28T600 20V50H0Z"/></svg></header>
<div class="wrap">
<a class="write" href="/write">Write something</a>
"""

HOME = TOP + """
{% for cat, subs in categories.items() %}
<nav><b><a href="/?category={{cat}}">{{cat}}</a></b>
{% for s in subs %}<a href="/?category={{cat}}&sub={{s}}">{{s}}</a>{% endfor %}</nav>
{% endfor %}
{% for p in posts %}
<article class="{{p.category}}"><h2><a href="/post/{{p.id}}">{{p.title}}</a></h2>
<div class="excerpt">{{p.body}}</div>
<p>by {{p.writer}} <small>{{p.category}} {{p.sub}}</small> &#9829; {{p.likes}}</p></article>
{% else %}<p>No writings here yet. Be the first to write one.</p>{% endfor %}
"""

WRITE = TOP + """
<form method="post">
<input type="hidden" name="csrf" value="{{csrf()}}">
<input name="writer" placeholder="Writer's name" maxlength="60" required>
<input name="title" placeholder="Title" maxlength="120" required>
<select name="kind" required>
<option value="">Choose a category</option>
{% for cat, subs in categories.items() %}<optgroup label="{{cat}}">
{% for s in subs %}<option value="{{cat}}|{{s}}">{{cat}}: {{s}}</option>{% endfor %}
</optgroup>{% endfor %}
</select>
<textarea name="body" rows="12" placeholder="Your writing" maxlength="20000" required></textarea>
<button>Publish</button>
</form>
"""

POST = TOP + """
<h2>{{p.title}}</h2>
<p>by {{p.writer}}, {{p.category}} {{p.sub}}</p>
<div class="text">{{p.body}}</div>
{% if session.user_id %}<form method="post" action="/like/{{p.id}}">
<input type="hidden" name="csrf" value="{{csrf()}}">
<button>{% if liked %}&#9829; Liked{% else %}&#9825; Like{% endif %} ({{likes}})</button></form>
{% else %}<p>&#9829; {{likes}} &middot; <a href="/login">Log in to like</a></p>{% endif %}
<details><summary>Admin: delete this writing</summary>
<form method="post" action="/delete/{{p.id}}">
<input type="hidden" name="csrf" value="{{csrf()}}">
<input type="password" name="password" placeholder="Admin password" required>
<button>Delete</button>
</form></details>
"""

AUTH = TOP + """
<h2>{{heading}}</h2>
{% if error %}<p role="alert"><b>{{error}}</b></p>{% endif %}
<form method="post">
<input type="hidden" name="csrf" value="{{csrf()}}">
<input name="username" placeholder="Username" maxlength="30" required>
<input type="password" name="password" placeholder="Password (at least 6 characters)" required>
<button>{{heading}}</button>
</form>
"""

ACCOUNT = TOP + """
<h2>{{session.user}}</h2>
<p>Total likes: <b>&#9829; {{posts|sum(attribute="likes")}}</b></p>
{% for p in posts %}<article class="{{p.category}}"><h2><a href="/post/{{p.id}}">{{p.title}}</a></h2>
<p>&#9829; {{p.likes}} likes</p></article>
{% else %}<p>You haven't written anything yet.</p>{% endfor %}
"""

SEARCH = TOP + """
<h2>Writers</h2>
<nav>{% for w in writers %}<a href="{{url_for('writer', name=w.writer)}}">{{w.writer}} ({{w.n}})</a>
{% else %}<p>No writer found.</p>{% endfor %}</nav>
<h2>Writings</h2>
{% for p in posts %}<article class="{{p.category}}"><h2><a href="/post/{{p.id}}">{{p.title}}</a></h2>
<p>by <a href="{{url_for('writer', name=p.writer)}}">{{p.writer}}</a> <small>{{p.category}} {{p.sub}}</small></p></article>
{% else %}<p>No writing found with that title.</p>{% endfor %}
"""

WRITER = TOP + """
<h2>{{name}}</h2>
{% for p in posts %}<article class="{{p.category}}"><h2><a href="/post/{{p.id}}">{{p.title}}</a></h2>
<div class="excerpt">{{p.body}}</div>
<p><small>{{p.category}} {{p.sub}}</small> &#9829; {{p.likes}}</p></article>
{% else %}<p>No writings by this writer.</p>{% endfor %}
"""

FOOT = """
<footer><p>Created by Ishan Srivastava<br>
Gmail: <a href="mailto:iamishan2207@gmail.com">iamishan2207@gmail.com</a></p></footer></div>
"""
HOME, WRITE, POST = HOME + FOOT, WRITE + FOOT, POST + FOOT
AUTH, ACCOUNT = AUTH + FOOT, ACCOUNT + FOOT
SEARCH, WRITER = SEARCH + FOOT, WRITER + FOOT

COUNT = "(SELECT COUNT(*) FROM likes WHERE post_id=posts.id) AS likes"

def log_in(user_id, name):
    session.clear()
    session["user_id"], session["user"] = user_id, name
    return redirect(url_for("home"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = ""
    if request.method == "POST":
        name = request.form.get("username", "").strip()
        pw = request.form.get("password", "")
        if not name or len(name) > 30 or len(pw) < 6:
            error = "Enter a username and a password of at least 6 characters."
        elif query("SELECT 1 FROM users WHERE lower(username)=lower(?)", (name,)):
            error = "That username is taken."
        else:
            query("INSERT INTO users (username,password) VALUES (?,?)", (name, generate_password_hash(pw)))
            row = query("SELECT id FROM users WHERE username=?", (name,))[0]
            return log_in(row["id"], name)
    return render_template_string(AUTH, heading="Create account", error=error)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        rows = query("SELECT * FROM users WHERE lower(username)=lower(?)",
                     (request.form.get("username", "").strip(),))
        if rows and check_password_hash(rows[0]["password"], request.form.get("password", "")):
            return log_in(rows[0]["id"], rows[0]["username"])
        error = "Wrong username or password."
    return render_template_string(AUTH, heading="Log in", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return redirect(url_for("home"))
    writers = query("""SELECT writer, COUNT(*) AS n FROM posts WHERE instr(lower(writer), lower(?))
        GROUP BY lower(writer) ORDER BY writer""", (q,))
    posts = query("SELECT * FROM posts WHERE instr(lower(title), lower(?)) ORDER BY id DESC", (q,))
    return render_template_string(SEARCH, writers=writers, posts=posts)

@app.route("/writer")
def writer():
    name = request.args.get("name", "")
    posts = query("""SELECT *, (SELECT COUNT(*) FROM likes WHERE post_id=posts.id) AS likes
        FROM posts WHERE lower(writer)=lower(?) ORDER BY id DESC""", (name,))
    return render_template_string(WRITER, name=name, posts=posts)

@app.route("/account")
def account():
    if "user_id" not in session:
        return redirect(url_for("login"))
    posts = query(f"SELECT *, {COUNT} FROM posts WHERE user_id=? ORDER BY id DESC", (session["user_id"],))
    return render_template_string(ACCOUNT, posts=posts)

@app.route("/like/<int:post_id>", methods=["POST"])
def like(post_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    if not query("SELECT 1 FROM posts WHERE id=?", (post_id,)):
        abort(404)
    key = (session["user_id"], post_id)
    if query("SELECT 1 FROM likes WHERE user_id=? AND post_id=?", key):
        query("DELETE FROM likes WHERE user_id=? AND post_id=?", key)
    else:
        query("INSERT OR IGNORE INTO likes VALUES (?,?)", key)
    return redirect(url_for("post", post_id=post_id))

@app.route("/")
def home():
    cat = request.args.get("category", "")
    sub = request.args.get("sub", "")
    posts = query("""SELECT *, (SELECT COUNT(*) FROM likes WHERE post_id=posts.id) AS likes FROM posts WHERE (?='' OR category=?)
        AND (?='' OR sub=?) ORDER BY id DESC""", (cat, cat, sub, sub))
    return render_template_string(HOME, posts=posts, categories=CATEGORIES)

@app.route("/write", methods=["GET", "POST"])
def write():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        writer = request.form.get("writer", "").strip()
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        cat, _, sub = request.form.get("kind", "").partition("|")
        if not (writer and title and body) or sub not in CATEGORIES.get(cat, []):
            abort(400, "Please fill in every field.")
        query("INSERT INTO posts (writer,title,category,sub,body,user_id) VALUES (?,?,?,?,?,?)",
              (writer, title, cat, sub, body, session["user_id"]))
        return redirect(url_for("home"))
    return render_template_string(WRITE, categories=CATEGORIES)

@app.route("/post/<int:post_id>")
def post(post_id):
    rows = query("SELECT * FROM posts WHERE id=?", (post_id,))
    if not rows:
        abort(404)
    likes = query("SELECT COUNT(*) AS n FROM likes WHERE post_id=?", (post_id,))[0]["n"]
    liked = query("SELECT 1 FROM likes WHERE user_id=? AND post_id=?", (session.get("user_id"), post_id))
    return render_template_string(POST, p=rows[0], likes=likes, liked=liked)

@app.route("/delete/<int:post_id>", methods=["POST"])
def delete(post_id):
    given = request.form.get("password", "")
    if not ADMIN_PASSWORD or not hmac.compare_digest(given.encode(), ADMIN_PASSWORD.encode()):
        abort(403)
    query("DELETE FROM posts WHERE id=?", (post_id,))
    query("DELETE FROM likes WHERE post_id=?", (post_id,))
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run()
