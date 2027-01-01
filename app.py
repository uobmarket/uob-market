import os
from flask import Flask, request, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "monuob-secret")

def db():
    return psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)

def init():
    c = db(); cur = c.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS mu_users(id SERIAL PRIMARY KEY,nom TEXT,email TEXT UNIQUE,mdp TEXT,whatsapp TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS mu_posts(id SERIAL PRIMARY KEY,kind TEXT,titre TEXT,description TEXT,prix TEXT,categorie TEXT,whatsapp TEXT,user_id INT,created TIMESTAMP DEFAULT NOW())")
    cur.execute("CREATE TABLE IF NOT EXISTS mu_notifs(id SERIAL PRIMARY KEY,user_id INT,message TEXT,created TIMESTAMP DEFAULT NOW())")
    c.commit(); c.close()

try:
    init()
except Exception as e:
    print("init:", e)

STYLE = """<style>
body{font-family:Arial,sans-serif;margin:0;background:#f6f6f2;color:#222}
header{background:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #f2b705}
.logo{font-size:28px;font-weight:900;color:#009e60;text-decoration:none}
.logo span{color:#f2b705}
nav a{margin:0 7px;color:#333;text-decoration:none;font-weight:bold}
main{max-width:900px;margin:20px auto;padding:0 14px}
.card{background:#fff;border-radius:14px;padding:16px;margin:12px 0;box-shadow:0 2px 8px #0001}
input,textarea,select{width:100%;padding:12px;margin:7px 0;border:1px solid #ccc;border-radius:10px;box-sizing:border-box}
button,.btn{background:#009e60;color:#fff;border:0;padding:12px 18px;border-radius:10px;font-weight:bold;text-decoration:none;display:inline-block;cursor:pointer}
.prix{color:#009e60;font-weight:900}
small{color:#777}
</style>"""

def user():
    if "uid" not in session:
        return None
    c = db(); cur = c.cursor()
    cur.execute("SELECT * FROM mu_users WHERE id=%s", (session["uid"],))
    u = cur.fetchone(); c.close()
    return u

def page(contenu):
    u = user()
    compte = f'<a href="/notifications">Notifications</a><a href="/deconnexion">Déconnexion ({u["nom"]})</a>' if u else '<a href="/connexion">Connexion</a><a href="/inscription">Inscription</a>'
    return STYLE + f"""<header><a class="logo" href="/">Mon <span>UOB</span></a>
    <nav><a href="/">Accueil</a><a href="/fil">Fil</a><a href="/campus">Campus</a>
    <a href="/services">Services</a><a href="/cours">Cours</a><a href="/publier">Publier</a>{compte}</nav></header>
    <main>{contenu}</main>"""

def liste(kind, titre):
    c = db(); cur = c.cursor()
    if kind:
        cur.execute("SELECT p.*,u.nom FROM mu_posts p LEFT JOIN mu_users u ON u.id=p.user_id WHERE kind=%s ORDER BY p.id DESC", (kind,))
    else:
        cur.execute("SELECT p.*,u.nom FROM mu_posts p LEFT JOIN mu_users u ON u.id=p.user_id ORDER BY p.id DESC")
    rows = cur.fetchall(); c.close()
    html = f"<h1>{titre}</h1>"
    if not rows:
        html += '<div class="card">Rien pour le moment. <a href="/publier">Publie la première annonce</a>.</div>'
    for r in rows:
        wa = f'<p><a class="btn" href="https://wa.me/{r["whatsapp"]}">WhatsApp</a></p>' if r["whatsapp"] else ""
        html += f"""<div class="card"><small>{r['categorie'] or r['kind']} · par {r['nom'] or 'Anonyme'}</small>
        <h3>{r['titre']}</h3><p>{r['description']}</p>
        <p class="prix">{r['prix'] or ''}</p>{wa}</div>"""
    return page(html)

@app.route("/")
def accueil():
    return liste(None, "Bienvenue sur Mon UOB")

@app.route("/fil")
def fil():
    return liste("fil", "Fil du campus")

@app.route("/campus")
def campus():
    return liste("campus", "Vie du campus")

@app.route("/services")
def services():
    return liste("service", "Services étudiants")

@app.route("/cours")
def cours():
    return liste("cours", "Cours et entraide")

@app.route("/inscription", methods=["GET", "POST"])
def inscription():
    if request.method == "POST":
        f = request.form
        c = db(); cur = c.cursor()
        try:
            cur.execute("INSERT INTO mu_users(nom,email,mdp,whatsapp) VALUES(%s,%s,%s,%s) RETURNING id",
                        (f["nom"], f["email"].lower(), generate_password_hash(f["mdp"]), f.get("whatsapp", "")))
            session["uid"] = cur.fetchone()["id"]; c.commit()
        except Exception:
            c.rollback(); c.close()
            return page('<div class="card">Email déjà utilisé. <a href="/connexion">Connecte-toi</a>.</div>')
        c.close()
        return redirect("/")
    return page("""<div class="card"><h1>Inscription</h1><form method="post">
    <input name="nom" placeholder="Nom" required>
    <input name="email" type="email" placeholder="Email" required>
    <input name="whatsapp" placeholder="WhatsApp (ex: 24106000000)">
    <input name="mdp" type="password" placeholder="Mot de passe" required>
    <button>Créer mon compte</button></form></div>""")

@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        f = request.form
        c = db(); cur = c.cursor()
        cur.execute("SELECT * FROM mu_users WHERE email=%s", (f["email"].lower(),))
        u = cur.fetchone(); c.close()
        if u and check_password_hash(u["mdp"], f["mdp"]):
            session["uid"] = u["id"]
            return redirect("/")
        return page('<div class="card">Email ou mot de passe incorrect.</div>')
    return page("""<div class="card"><h1>Connexion</h1><form method="post">
    <input name="email" type="email" placeholder="Email" required>
    <input name="mdp" type="password" placeholder="Mot de passe" required>
    <button>Se connecter</button></form></div>""")

@app.route("/deconnexion")
def deconnexion():
    session.clear()
    return redirect("/")

@app.route("/publier", methods=["GET", "POST"])
def publier():
    u = user()
    if not u:
        return redirect("/connexion")
    if request.method == "POST":
        f = request.form
        c = db(); cur = c.cursor()
        cur.execute("INSERT INTO mu_posts(kind,titre,description,prix,categorie,whatsapp,user_id) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                    (f["kind"], f["titre"], f["description"], f.get("prix", ""), f.get("categorie", ""), f.get("whatsapp") or u["whatsapp"], u["id"]))
        cur.execute("INSERT INTO mu_notifs(user_id,message) VALUES(%s,%s)", (u["id"], "Ton annonce « " + f["titre"] + " » est publiée."))
        c.commit(); c.close()
        return redirect("/")
    return page("""<div class="card"><h1>Publier</h1><form method="post">
    <select name="kind">
    <option value="annonce">Annonce</option><option value="fil">Fil</option>
    <option value="campus">Campus</option><option value="service">Service</option>
    <option value="cours">Cours</option></select>
    <input name="titre" placeholder="Titre" required>
    <input name="categorie" placeholder="Catégorie (ex: Lessive, Question, Info...)">
    <textarea name="description" placeholder="Description" required></textarea>
    <input name="prix" placeholder="Prix (ex: 2000 FCFA)">
    <input name="whatsapp" placeholder="WhatsApp (laisser vide = celui du compte)">
    <button>Publier</button></form></div>""")

@app.route("/notifications")
def notifications():
    u = user()
    if not u:
        return redirect("/connexion")
    c = db(); cur = c.cursor()
    cur.execute("SELECT * FROM mu_notifs WHERE user_id=%s ORDER BY id DESC", (u["id"],))
    rows = cur.fetchall(); c.close()
    html = "<h1>Notifications</h1>"
    for r in rows:
        html += f'<div class="card">{r["message"]}<br><small>{r["created"]}</small></div>'
    return page(html or "<h1>Notifications</h1>")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
