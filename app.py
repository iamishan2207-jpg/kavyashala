import hmac
import os
import sqlite3
from flask import Flask, request, redirect, url_for, render_template_string, abort

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "writings.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
CATEGORIES = {
    "Hindi": ["Nazm", "Ghazal", "Chand", "Kavita", "Sher", "Kahani"],
    "English": ["Poetry", "Story", "Stanza", "Article"],
}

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
.excerpt{white-space:pre-line;font-style:italic;max-height:3.4em;overflow:hidden}
.text{white-space:pre-wrap;background:#fff;border-radius:18px;padding:22px;box-shadow:0 10px 28px #4d14591f}
input,select,textarea,button{width:100%;box-sizing:border-box;margin:7px 0;padding:12px;font:inherit;border:1px solid #e3b7cf;border-radius:12px;background:#fff}
button{background:#8d1f63;color:#fff;border:0;cursor:pointer}
a:focus-visible,button:focus-visible{outline:3px solid #ffb347}
footer{text-align:center;border-top:1px dashed #c98aad;margin-top:30px}
</style>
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
<p>by {{p.writer}} <small>{{p.category}} {{p.sub}}</small></p></article>
{% else %}<p>No writings here yet. Be the first to write one.</p>{% endfor %}
"""

WRITE = TOP + """
<form method="post">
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
<details><summary>Admin: delete this writing</summary>
<form method="post" action="/delete/{{p.id}}">
<input type="password" name="password" placeholder="Admin password" required>
<button>Delete</button>
</form></details>
"""

FOOT = """
<footer><p>Created by Ishan Srivastava<br>
Gmail: <a href="mailto:iamishan2207@gmail.com">iamishan2207@gmail.com</a></p></footer></div>
"""
HOME, WRITE, POST = HOME + FOOT, WRITE + FOOT, POST + FOOT

@app.route("/")
def home():
    cat = request.args.get("category", "")
    sub = request.args.get("sub", "")
    posts = query("""SELECT * FROM posts WHERE (?='' OR category=?)
        AND (?='' OR sub=?) ORDER BY id DESC""", (cat, cat, sub, sub))
    return render_template_string(HOME, posts=posts, categories=CATEGORIES)

@app.route("/write", methods=["GET", "POST"])
def write():
    if request.method == "POST":
        writer = request.form.get("writer", "").strip()
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        cat, _, sub = request.form.get("kind", "").partition("|")
        if not (writer and title and body) or sub not in CATEGORIES.get(cat, []):
            abort(400, "Please fill in every field.")
        query("INSERT INTO posts (writer,title,category,sub,body) VALUES (?,?,?,?,?)",
              (writer, title, cat, sub, body))
        return redirect(url_for("home"))
    return render_template_string(WRITE, categories=CATEGORIES)

@app.route("/post/<int:post_id>")
def post(post_id):
    rows = query("SELECT * FROM posts WHERE id=?", (post_id,))
    if not rows:
        abort(404)
    return render_template_string(POST, p=rows[0])

@app.route("/delete/<int:post_id>", methods=["POST"])
def delete(post_id):
    given = request.form.get("password", "")
    if not ADMIN_PASSWORD or not hmac.compare_digest(given.encode(), ADMIN_PASSWORD.encode()):
        abort(403)
    query("DELETE FROM posts WHERE id=?", (post_id,))
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run()
