from flask import Flask, request, redirect, session, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os, random
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cle-locale-dev")
MOT_DE_PASSE_ADMIN = os.environ.get("ADMIN_PASSWORD", "uob2026")
DUREE_ANNONCE_JOURS = 30
PRIX_EPINGLE = 500

CATEGORIES = ["Livres", "Téléphones", "Vêtements", "Logement", "Électronique", "Beauté", "Services", "Autre"]
POINTS_RENCONTRE = ["Devant la BU", "Amphi principal", "Resto U", "Entrée principale UOB", "Arrêt de bus UOB"]

def base():
    conn = sqlite3.connect("uob_market.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_base():
    conn = base()
    conn.execute("""CREATE TABLE IF NOT EXISTS utilisateurs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT, numero_etudiant TEXT UNIQUE,
        whatsapp TEXT, mot_de_passe TEXT, date_inscription TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS annonces (
        id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT, description TEXT, prix TEXT,
        quartier TEXT, whatsapp TEXT, photo TEXT, statut TEXT DEFAULT 'en_attente',
        date_depot TEXT, categorie TEXT DEFAULT 'Autre', type_offre TEXT DEFAULT 'Vente',
        echange TEXT DEFAULT '', verifie INTEGER DEFAULT 0, signalements INTEGER DEFAULT 0,
        vues INTEGER DEFAULT 0, user_id INTEGER, date_expiration TEXT,
        epingle_jusqua TEXT, demande_epingle INTEGER DEFAULT 0)""")
    for colonne, type_col in [("categorie","TEXT DEFAULT 'Autre'"),("type_offre","TEXT DEFAULT 'Vente'"),
                              ("echange","TEXT DEFAULT ''"),("verifie","INTEGER DEFAULT 0"),
                              ("signalements","INTEGER DEFAULT 0"),("vues","INTEGER DEFAULT 0"),
                              ("user_id","INTEGER"),("date_expiration","TEXT"),
                              ("epingle_jusqua","TEXT"),("demande_epingle","INTEGER DEFAULT 0")]:
        try:
            conn.execute(f"ALTER TABLE annonces ADD COLUMN {colonne} {type_col}")
        except sqlite3.OperationalError:
            pass
    conn.execute("""CREATE TABLE IF NOT EXISTS photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, annonce_id INTEGER, fichier TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS demandes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT, budget TEXT, whatsapp TEXT,
        statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS perdus (
        id INTEGER PRIMARY KEY AUTOINCREMENT, objet TEXT, lieu TEXT, type_objet TEXT,
        whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS trajets (
        id INTEGER PRIMARY KEY AUTOINCREMENT, depart TEXT, arrivee TEXT, heure TEXT,
        prix TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)""")
    for table in ["demandes", "perdus", "trajets"]:
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
        except sqlite3.OperationalError:
            pass
    conn.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, whatsapp TEXT, note INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, message TEXT,
        lu INTEGER DEFAULT 0, date_envoi TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS alertes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, mot_cle TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS commentaires (
        id INTEGER PRIMARY KEY AUTOINCREMENT, annonce_id INTEGER, user_id INTEGER,
        nom TEXT, texte TEXT, date_envoi TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS pubs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT, texte TEXT, whatsapp TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS resets (
        id INTEGER PRIMARY KEY AUTOINCREMENT, numero_etudiant TEXT, code TEXT, date_demande TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS cours (
        id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT, matiere TEXT, filiere TEXT,
        niveau TEXT, type_doc TEXT, fichier TEXT, lien TEXT, statut TEXT DEFAULT 'en_attente',
        date_depot TEXT, user_id INTEGER, telechargements INTEGER DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS impressions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, quartier TEXT, prix_page TEXT, couleur TEXT,
        details TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente',
        date_depot TEXT, user_id INTEGER)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS menus_cnou (
    id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT, description TEXT,
    prix TEXT, moment TEXT, date_menu TEXT, photo TEXT, date_depot TEXT)""")
    conn.commit()
    conn.close()

init_base()

style = """
<!DOCTYPE html><html lang="fr"><head>
<meta charset="utf-8">
<meta name="google-site-verification" content="dtaJIV2SBTtpLh6VrpTDdtaBrXVpioQpBqwQMRuX6xM" />
<title>UOB MARKET - Le marché des étudiants de l'UOB</title>
<meta name="description" content="UOB MARKET : achète et vends entre étudiants de l'Université Omar Bongo à Libreville. Livres, téléphones, vêtements, logement, covoiturage, cours PDF, impression et objets perdus.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#202124">
<script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}</script>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&display=swap" rel="stylesheet">
<style>
body { background:#202124; color:white; font-family:Arial; text-align:center; margin:0; padding:25px 15px 60px; }
h1 { color:white; font-size:38px; }
.logo { font-family:'Fredoka',Arial; font-size:42px; font-weight:600; margin:55px 0 8px; letter-spacing:1px; }
.logo-icon { background:#f9ab00; border-radius:50%; padding:10px 13px; font-size:30px; vertical-align:middle; margin-right:8px; }
.logo b { color:#f9ab00; font-weight:600; }
.slogan { color:#bdc1c6; font-size:17px; margin:0 0 28px; }
p { font-size:17px; }
a { background:#303134; color:#e8eaed; padding:10px 16px; margin:4px; text-decoration:none; font-size:14px; border-radius:25px; display:inline-block; }
a:hover { background:#3c4043; }
.annonce { background:#303134; border-radius:20px; padding:18px; margin:15px auto; max-width:620px; text-align:left; }
.annonce img { max-width:100%; height:auto; border-radius:12px; }
.pub { background:#f9ab00; color:black; border-radius:20px; padding:15px; margin:15px auto; max-width:620px; }
.pub a { background:black; color:white; }
input, select { background:#303134; color:white; border:1px solid #5f6368; padding:12px 16px; border-radius:25px; margin:4px; font-size:15px; }
input::placeholder { color:#9aa0a6; }
.recherche { max-width:680px; margin:0 auto 18px; background:#303134; border:1px solid #5f6368; border-radius:30px; padding:6px 8px 6px 20px; display:flex; align-items:center; }
.recherche:hover { box-shadow:0 1px 6px rgba(0,0,0,.5); }
.recherche input { flex:1; background:none; border:0; margin:0; padding:10px 0; outline:none; font-size:16px; }
.recherche button { background:none; border:0; font-size:20px; padding:8px 14px; }
button { background:#303134; color:white; border:1px solid #5f6368; padding:11px 22px; border-radius:25px; font-size:15px; cursor:pointer; }
button:hover { background:#3c4043; }
@media(max-width:600px){ .logo{font-size:34px; margin-top:45px;} .logo-icon{font-size:24px; padding:8px 10px;} }
</style>
</head><body>
"""

@app.route("/manifest.json")
def manifest():
    return jsonify({"name": "UOB MARKET", "short_name": "UOB MARKET", "start_url": "/",
                    "display": "standalone", "background_color": "#202124", "theme_color": "#202124",
                    "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}]})

@app.route("/icon.svg")
def icon():
    return Response('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#f9ab00"/><text x="50" y="68" font-size="55" text-anchor="middle">🛍️</text></svg>', mimetype="image/svg+xml")

@app.route("/sw.js")
def sw():
    return Response("self.addEventListener('fetch', function(e){});", mimetype="application/javascript")

def maintenant():
    return datetime.now().strftime("%d/%m/%Y à %H:%M")

def utilisateur_connecte():
    if not session.get("user_id"):
        return None
    conn = base()
    u = conn.execute("SELECT * FROM utilisateurs WHERE id=?", (session["user_id"],)).fetchone()
    conn.close()
    return u

def menu():
    html = """<a href="/">🛒 Accueil</a><a href="/publier">Publier</a><a href="/cours">📚 Cours</a><a href="/impression">🖨️ Impression</a><a href="/je-cherche">🔎 Je cherche</a><a href="/resto-cnou">🍽️ Resto CNOU</a>
    <a href="/perdus">🎒 Perdus/Trouvés</a><a href="/covoiturage">🚗 Covoiturage</a>
    <a href="/favoris">❤️ Favoris</a><a href="/suivi">Suivi</a>"""
    u = utilisateur_connecte()
    if u:
        conn = base()
        nb = conn.execute("SELECT COUNT(*) as n FROM notifications WHERE user_id=? AND lu=0", (u["id"],)).fetchone()["n"]
        conn.close()
        html += f'<a href="/mes-annonces">📦 Mes annonces</a><a href="/alertes">🔔 Alertes</a><a href="/notifications">📩 ({nb})</a>'
        html += f'<a href="/deconnexion">Déconnexion ({u["nom"]})</a>'
    else:
        html += '<a href="/inscription">📝 Inscription</a><a href="/connexion">🔑 Connexion</a>'
    return html + '<a href="/a-propos">À propos</a><a href="/regles">📜 Règles</a>'

def notifier(user_id, message):
    if not user_id:
        return
    conn = base()
    conn.execute("INSERT INTO notifications (user_id, message, date_envoi) VALUES (?, ?, ?)", (user_id, message, maintenant()))
    conn.commit()
    conn.close()

def expirer_annonces():
    conn = base()
    conn.execute("UPDATE annonces SET statut='expiree' WHERE statut='validee' AND date_expiration IS NOT NULL AND date_expiration < ?", (datetime.now().isoformat(),))
    conn.commit()
    conn.close()

def est_epinglee(a):
    return a["epingle_jusqua"] and a["epingle_jusqua"] > datetime.now().isoformat()

def note_vendeur(whatsapp):
    conn = base()
    r = conn.execute("SELECT AVG(note) as moyenne, COUNT(*) as total FROM notes WHERE whatsapp=?", (whatsapp,)).fetchone()
    conn.close()
    return "Pas encore noté" if r["total"] == 0 else f"⭐ {r['moyenne']:.1f}/5 ({r['total']} avis)"

def photos_annonce(a):
    conn = base()
    photos = conn.execute("SELECT fichier FROM photos WHERE annonce_id=?", (a["id"],)).fetchall()
    conn.close()
    fichiers = [p["fichier"] for p in photos]
    if not fichiers and a["photo"]:
        fichiers = [a["photo"]]
    return "".join([f'<img src="/static/uploads/{f}" width="200" style="margin:4px;border-radius:10px">' for f in fichiers])

def afficher(a, admin=False, mienne=False):
    badge = " ✅ Vendeur vérifié" if a["verifie"] else ""
    epingle = " 📌 Épinglée" if est_epinglee(a) else ""
    troc = f'<p>💱 Échange accepté contre : {a["echange"]}</p>' if a["echange"] else ""
    html = f'''<div class="annonce">{photos_annonce(a)}<h3>{a["titre"]}{epingle}</h3>
    <p>{a["categorie"]} | {a["type_offre"]} | 👁 {a["vues"]} vues</p>
    <p>{a["description"]}</p>{troc}
    <p><b>{a["prix"]} FCFA</b> - {a["quartier"]}</p><p>{badge} {note_vendeur(a["whatsapp"])}</p>'''
    if admin:
        demande = " | 📌 DEMANDE ÉPINGLAGE !" if a["demande_epingle"] else ""
        html += f'<p>N° {a["id"]} | {a["statut"]} | {a["date_depot"]} | {a["whatsapp"]} | 🚨 {a["signalements"]}{demande}</p>'
        html += f'<a href="/admin/annonces/valider/{a["id"]}">✅ Valider</a><a href="/admin/annonces/rejeter/{a["id"]}">❌ Rejeter</a>'
        html += f'<a href="/admin/verifier/{a["id"]}">⭐ Vérifier</a><a href="/admin/epingler/{a["id"]}">📌 Épingler 7 jours</a><a href="/admin/annonces/supprimer/{a["id"]}">🗑 Supprimer</a>'
    elif mienne:
        etats = {"en_attente": "⏳ En attente", "validee": "✅ En ligne", "rejetee": "❌ Rejetée", "expiree": "⏰ Expirée"}
        html += f'<p>Statut : {etats.get(a["statut"], a["statut"])}</p>'
        html += f'<a href="/modifier/{a["id"]}">✏️ Modifier</a><a href="/supprimer/{a["id"]}">🗑 Supprimer</a>'
        if a["statut"] == "expiree":
            html += f'<a href="/republier/{a["id"]}">🔄 Republier</a>'
        if a["statut"] == "validee" and not est_epinglee(a):
            html += f'<a href="/demander-epingle/{a["id"]}">📌 Épingler ({PRIX_EPINGLE} FCFA)</a>'
    else:
        lien = request.url_root + f"annonce/{a['id']}"
        html += f'<a href="/annonce/{a["id"]}">Voir</a><a href="/favori/{a["id"]}">❤️</a><a href="/signaler/{a["id"]}">🚨</a>'
        html += f'<a href="https://wa.me/?text={a["titre"]}%20-%20{a["prix"]}%20FCFA%20sur%20UOB%20MARKET%20:%20{lien}" target="_blank">📤 Partager WhatsApp</a>'
    return html + "</div>"

@app.route("/inscription", methods=["GET", "POST"])
def inscription():
    if request.method == "POST":
        conn = base()
        existe = conn.execute("SELECT id FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone()
        if existe:
            conn.close()
            return style + "<h1>⚠️ Numéro étudiant déjà inscrit</h1>" + menu()
        conn.execute("INSERT INTO utilisateurs (nom, numero_etudiant, whatsapp, mot_de_passe, date_inscription) VALUES (?, ?, ?, ?, ?)",
                     (request.form["nom"], request.form["numero_etudiant"], request.form["whatsapp"], generate_password_hash(request.form["mot_de_passe"]), maintenant()))
        conn.commit()
        conn.close()
        return redirect("/connexion")
    return style + "<h1>📝 Inscription</h1>" + menu() + """
    <form method="post">
        <p><input name="nom" placeholder="Ton nom complet" size="40" required></p>
        <p><input name="numero_etudiant" placeholder="Numéro étudiant, ex: 2023-12345" size="40" required></p>
        <p><input name="whatsapp" placeholder="WhatsApp, ex: 241074000000" size="40" required></p>
        <p><input type="password" name="mot_de_passe" placeholder="Mot de passe" size="40" required></p>
        <p><label><input type="checkbox" required> J'ai lu et j'accepte les <a href="/regles" target="_blank">règles du site</a></label></p>
        <p><button>S'inscrire</button></p>
    </form>"""

@app.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        conn = base()
        u = conn.execute("SELECT * FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone()
        conn.close()
        if u and check_password_hash(u["mot_de_passe"], request.form["mot_de_passe"]):
            session["user_id"] = u["id"]
            return redirect("/")
        return style + "<h1>❌ Numéro étudiant ou mot de passe incorrect</h1>" + menu()
    return style + "<h1>🔑 Connexion</h1>" + menu() + """
    <form method="post">
        <p><input name="numero_etudiant" placeholder="Numéro étudiant" size="40" required></p>
        <p><input type="password" name="mot_de_passe" placeholder="Mot de passe" size="40" required></p>
        <p><button>Se connecter</button></p>
    </form><a href="/inscription">S'inscrire</a> <a href="/mot-de-passe-oublie">Mot de passe oublié ?</a>"""

@app.route("/mot-de-passe-oublie", methods=["GET", "POST"])
def mot_de_passe_oublie():
    if request.method == "POST":
        conn = base()
        u = conn.execute("SELECT id FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone()
        if u:
            code = str(random.randint(100000, 999999))
            conn.execute("DELETE FROM resets WHERE numero_etudiant=?", (request.form["numero_etudiant"],))
            conn.execute("INSERT INTO resets (numero_etudiant, code, date_demande) VALUES (?, ?, ?)", (request.form["numero_etudiant"], code, maintenant()))
            conn.commit()
        conn.close()
        return style + """<h1>📩 Demande envoyée</h1>
        <p>Écris à l'admin sur WhatsApp avec ton numéro étudiant, elle te donnera ton code de réinitialisation.</p>
        <a href="https://wa.me/24162864028?text=Bonjour,%20j'ai%20oublié%20mon%20mot%20de%20passe%20UOB%20MARKET" target="_blank">💬 WhatsApp admin</a>
        """ + menu() + '<br><a href="/reinitialiser">J\'ai mon code</a>'
    return style + "<h1>🔑 Mot de passe oublié</h1>" + menu() + """
    <form method="post">
        <p><input name="numero_etudiant" placeholder="Ton numéro étudiant" size="40" required></p>
        <p><button>Demander un code</button></p>
    </form>"""

@app.route("/reinitialiser", methods=["GET", "POST"])
def reinitialiser():
    if request.method == "POST":
        conn = base()
        r = conn.execute("SELECT id FROM resets WHERE numero_etudiant=? AND code=?", (request.form["numero_etudiant"], request.form["code"])).fetchone()
        if not r:
            conn.close()
            return style + "<h1>❌ Code incorrect</h1>" + menu()
        conn.execute("UPDATE utilisateurs SET mot_de_passe=? WHERE numero_etudiant=?", (generate_password_hash(request.form["nouveau_mot_de_passe"]), request.form["numero_etudiant"]))
        conn.execute("DELETE FROM resets WHERE numero_etudiant=?", (request.form["numero_etudiant"],))
        conn.commit()
        conn.close()
        return redirect("/connexion")
    return style + "<h1>🔑 Nouveau mot de passe</h1>" + menu() + """
    <form method="post">
        <p><input name="numero_etudiant" placeholder="Numéro étudiant" size="40" required></p>
        <p><input name="code" placeholder="Code reçu de l'admin" size="40" required></p>
        <p><input type="password" name="nouveau_mot_de_passe" placeholder="Nouveau mot de passe" size="40" required></p>
        <p><button>Changer</button></p>
    </form>"""

@app.route("/deconnexion")
def deconnexion_user():
    session.pop("user_id", None)
    return redirect("/")

@app.route("/notifications")
def notifications():
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    conn = base()
    notifs = conn.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
    conn.execute("UPDATE notifications SET lu=1 WHERE user_id=?", (u["id"],))
    conn.commit()
    conn.close()
    html = style + "<h1>📩 Mes notifications</h1>" + menu()
    if not notifs:
        html += "<p>Aucune notification.</p>"
    for n in notifs:
        html += f'<div class="annonce"><p>{n["message"]}</p><p>{n["date_envoi"]}</p></div>'
    return html

@app.route("/alertes", methods=["GET", "POST"])
def alertes():
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    if request.method == "POST":
        conn = base()
        conn.execute("INSERT INTO alertes (user_id, mot_cle) VALUES (?, ?)", (u["id"], request.form["mot_cle"].lower()))
        conn.commit()
        conn.close()
        return redirect("/alertes")
    conn = base()
    mes_alertes = conn.execute("SELECT * FROM alertes WHERE user_id=?", (u["id"],)).fetchall()
    conn.close()
    html = style + "<h1>🔔 Mes alertes</h1>" + menu() + """
    <p>Préviens-moi quand une annonce contient ce mot :</p>
    <form method="post"><p><input name="mot_cle" placeholder="ex: livre de droit, iphone..." size="40" required></p>
    <p><button>Créer l'alerte</button></p></form>"""
    for al in mes_alertes:
        html += f'<div class="annonce"><p>🔔 {al["mot_cle"]}</p><a href="/alertes/supprimer/{al["id"]}">🗑 Supprimer</a></div>'
    return html

@app.route("/alertes/supprimer/<int:id>")
def supprimer_alerte(id):
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    conn = base()
    conn.execute("DELETE FROM alertes WHERE id=? AND user_id=?", (id, u["id"]))
    conn.commit()
    conn.close()
    return redirect("/alertes")

@app.route("/")
def accueil():
    expirer_annonces()
    q = request.args.get("q", "")
    categorie = request.args.get("categorie", "")
    tri = request.args.get("tri", "")
    requete = "SELECT * FROM annonces WHERE statut='validee'"
    params = []
    if q:
        requete += " AND (titre LIKE ? OR quartier LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if categorie:
        requete += " AND categorie=?"
        params.append(categorie)
    ordre = "CAST(REPLACE(prix, ' ', '') AS INTEGER) ASC" if tri == "prix_asc" else "CAST(REPLACE(prix, ' ', '') AS INTEGER) DESC" if tri == "prix_desc" else "vues DESC" if tri == "populaires" else "id DESC"
    requete += f" ORDER BY (epingle_jusqua IS NOT NULL AND epingle_jusqua > ?) DESC, {ordre}"
    params.append(datetime.now().isoformat())
    conn = base()
    annonces = conn.execute(requete, params).fetchall()
    pubs = conn.execute("SELECT * FROM pubs ORDER BY id DESC").fetchall()
    conn.close()
    options = "".join([f'<option {"selected" if c == categorie else ""}>{c}</option>' for c in CATEGORIES])
    html = style + '<h1 class="logo"><span class="logo-icon">🛍️</span>UOB <b>MARKET</b></h1><p class="slogan">Achète et vends entre étudiants de l\'UOB</p>'
    html += f"""
    <form class="recherche"><input name="q" placeholder="Chercher un téléphone, un livre, un quartier..." value="{q}">
    <button>🔍</button></form>
    <form><select name="categorie"><option value="">Toutes catégories</option>{options}</select>
    <select name="tri"><option value="">Plus récentes</option>
    <option value="prix_asc">Prix croissant</option><option value="prix_desc">Prix décroissant</option>
    <option value="populaires">Plus vues</option></select>
    <button>Filtrer</button></form>"""
    html += menu()
    for pub in pubs:
        html += f'<div class="pub"><h3>📢 {pub["titre"]}</h3><p>{pub["texte"]}</p><a href="https://wa.me/{pub["whatsapp"]}" target="_blank">💬 Contacter</a></div>'
    html += "<h2>Annonces validées</h2>"
    if not annonces:
        html += "<p>Aucune annonce. Publie la première !</p>"
    for a in annonces:
        html += afficher(a)
    return html

@app.route("/cours", methods=["GET", "POST"])
def cours():
    u = utilisateur_connecte()
    if request.method == "POST":
        if not u:
            return redirect("/connexion")
        fichier = request.files.get("fichier")
        nom_fichier = ""
        if fichier and fichier.filename:
            os.makedirs("static/cours", exist_ok=True)
            nom_fichier = fichier.filename.replace(" ", "_")
            fichier.save(os.path.join("static/cours", nom_fichier))
        if not nom_fichier and not request.form.get("lien"):
            return style + "<h1>⚠️ Ajoute un fichier PDF ou un lien</h1>" + menu()
        conn = base()
        conn.execute("INSERT INTO cours (titre, matiere, filiere, niveau, type_doc, fichier, lien, date_depot, user_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (request.form["titre"], request.form.get("matiere", ""), request.form.get("filiere", ""), request.form.get("niveau", ""), request.form.get("type_doc", "Cours"), nom_fichier, request.form.get("lien", ""), maintenant(), u["id"]))
        conn.commit()
        conn.close()
        return style + "<h1>✅ Cours reçu !</h1><p>⏳ En attente de validation par l'admin.</p>" + menu()
    q = request.args.get("q", "")
    conn = base()
    if q:
        liste = conn.execute("SELECT * FROM cours WHERE statut='validee' AND (titre LIKE ? OR matiere LIKE ? OR filiere LIKE ?) ORDER BY telechargements DESC, id DESC", (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    else:
        liste = conn.execute("SELECT * FROM cours WHERE statut='validee' ORDER BY telechargements DESC, id DESC").fetchall()
    conn.close()
    html = style + "<h1>📚 Cours, TD et sujets</h1>" + menu() + f"""
    <form class="recherche"><input name="q" placeholder="Chercher une matière, une filière..." value="{q}"><button>🔍</button></form>
    <h2>Partager un document</h2>
    <form method="post" enctype="multipart/form-data">
        <p><input name="titre" placeholder="Titre, ex: Droit constitutionnel chapitre 1" size="40" required></p>
        <p><input name="matiere" placeholder="Matière" size="40"></p>
        <p><input name="filiere" placeholder="Filière, ex: Droit, Économie, Lettres..." size="40"></p>
        <p><select name="niveau"><option>L1</option><option>L2</option><option>L3</option><option>M1</option><option>M2</option><option>Autre</option></select>
        <select name="type_doc"><option>Cours</option><option>TD corrigé</option><option>Ancien sujet</option><option>Résumé</option><option>Exposé</option></select></p>
        <p>📄 Fichier PDF : <input type="file" name="fichier" accept=".pdf,.doc,.docx,.ppt,.pptx"></p>
        <p><input name="lien" placeholder="Ou lien Google Drive du document" size="40"></p>
        <p><button>Partager</button></p>
    </form><h2>Documents disponibles</h2>"""
    if not liste:
        html += "<p>Aucun document pour le moment. Partage le premier !</p>"
    for c in liste:
        html += f'<div class="annonce"><h3>📚 {c["titre"]}</h3><p>{c["type_doc"]} | {c["matiere"]} | {c["filiere"]} | {c["niveau"]}</p><p>⬇️ {c["telechargements"]} téléchargements | {c["date_depot"]}</p><a href="/cours/telecharger/{c["id"]}" target="_blank">⬇️ Télécharger</a></div>'
    return html

@app.route("/cours/telecharger/<int:id>")
def telecharger_cours(id):
    conn = base()
    c = conn.execute("SELECT * FROM cours WHERE id=? AND statut='validee'", (id,)).fetchone()
    if c:
        conn.execute("UPDATE cours SET telechargements = telechargements + 1 WHERE id=?", (id,))
        conn.commit()
    conn.close()
    if not c:
        return style + "<h1>Document introuvable</h1>" + menu()
    if c["lien"]:
        return redirect(c["lien"])
    return redirect(f"/static/cours/{c['fichier']}")

@app.route("/impression", methods=["GET", "POST"])
def impression():
    u = utilisateur_connecte()
    if request.method == "POST":
        if not u:
            return redirect("/connexion")
        conn = base()
        conn.execute("INSERT INTO impressions (quartier, prix_page, couleur, details, whatsapp, date_depot, user_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (request.form["quartier"], request.form["prix_page"], request.form.get("couleur", "Noir et blanc"), request.form.get("details", ""), request.form["whatsapp"], maintenant(), u["id"]))
        conn.commit()
        conn.close()
        return style + "<h1>✅ Service reçu !</h1><p>⏳ En attente de validation par l'admin.</p>" + menu()
    conn = base()
    liste = conn.execute("SELECT * FROM impressions WHERE statut='validee' ORDER BY CAST(REPLACE(prix_page, ' ', '') AS INTEGER) ASC, id DESC").fetchall()
    conn.close()
    html = style + "<h1>🖨️ Impression entre étudiants</h1>" + menu() + f"""
    <p>Tu as une imprimante ? Propose ton service. Tu dois imprimer un exposé ? Contacte un étudiant près de chez toi.</p>
    <h2>Proposer mon imprimante</h2>
    <form method="post">
        <p><input name="quartier" placeholder="Quartier, ex: Akanda, PK8, Cité U..." size="40" required></p>
        <p><input name="prix_page" placeholder="Prix par page en FCFA, ex: 50" size="40" required></p>
        <p><select name="couleur"><option>Noir et blanc</option><option>Couleur</option><option>Noir et blanc + couleur</option></select></p>
        <p><input name="details" placeholder="Détails, ex: dispo jusqu'à 22h, reliure possible" size="40"></p>
        <p><input name="whatsapp" placeholder="Ton WhatsApp" size="40" value="{u['whatsapp'] if u else ''}" required></p>
        <p><button>Publier mon service</button></p>
    </form><h2>Imprimantes disponibles</h2>"""
    if not liste:
        html += "<p>Aucun service pour le moment. Propose le premier !</p>"
    for i in liste:
        html += f'<div class="annonce"><h3>🖨️ {i["quartier"]} - {i["prix_page"]} FCFA / page</h3><p>{i["couleur"]}</p><p>{i["details"]}</p><a href="https://wa.me/{i["whatsapp"]}?text=Bonjour,%20je%20veux%20imprimer%20un%20document%20via%20UOB%20MARKET" target="_blank">💬 Imprimer chez lui</a></div>'
    return html

@app.route("/resto-cnou", methods=["GET", "POST"])
def resto_cnou():
    if request.method == "POST":
        if not session.get("admin"):
            return redirect("/admin")
        photo = request.files.get("photo")
        nom_photo = ""
        if photo and photo.filename:
            os.makedirs("static/uploads", exist_ok=True)
            nom_photo = photo.filename.replace(" ", "_")
            photo.save(os.path.join("static/uploads", nom_photo))
        conn = base()
        conn.execute("INSERT INTO menus_cnou (titre, description, prix, moment, date_menu, photo, date_depot) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (request.form["titre"], request.form.get("description", ""), request.form.get("prix", ""), request.form.get("moment", "Midi"), request.form.get("date_menu", ""), nom_photo, maintenant()))
        conn.commit()
        conn.close()
        return redirect("/resto-cnou")
    conn = base()
    menus = conn.execute("SELECT * FROM menus_cnou ORDER BY date_menu DESC, id DESC").fetchall()
    conn.close()
    html = style + "<h1>🍽️ Resto CNOU</h1><p>Le menu du jour des Œuvres Universitaires</p>" + menu()
    if session.get("admin"):
        aujourd_hui = datetime.now().strftime("%Y-%m-%d")
        html += f"""
        <h2>👩‍🍳 Publier un plat / une annonce CNOU</h2>
        <form method="post" enctype="multipart/form-data">
            <p><input name="titre" placeholder="Plat, ex: Poulet braisé + riz" size="40" required></p>
            <p><input name="description" placeholder="Détails, ex: avec banane plantain" size="40"></p>
            <p><input name="prix" placeholder="Prix en FCFA, ex: 500" size="40"></p>
            <p><select name="moment"><option>Midi</option><option>Soir</option><option>Toute la journée</option><option>📢 Annonce CNOU</option></select>
            <input type="date" name="date_menu" value="{aujourd_hui}"></p>
            <p>📸 Photo du plat : <input type="file" name="photo" accept="image/*"></p>
            <p><button>Publier</button></p>
        </form>"""
    else:
        html += '<p><a href="/admin">🔐 Espace CNOU : se connecter pour publier</a></p>'
    html += "<h2>Menus et annonces</h2>"
    if not menus:
        html += "<p>Aucun menu publié pour le moment. Reviens bientôt !</p>"
    for m in menus:
        photo_html = f'<img src="/static/uploads/{m["photo"]}">' if m["photo"] else ""
        prix_html = f'<p><b>{m["prix"]} FCFA</b></p>' if m["prix"] else ""
        supprimer = f'<a href="/resto-cnou/supprimer/{m["id"]}">🗑 Supprimer</a>' if session.get("admin") else ""
        html += f'<div class="annonce">{photo_html}<h3>🍽️ {m["titre"]}</h3><p>{m["moment"]} | 📅 {m["date_menu"]}</p><p>{m["description"]}</p>{prix_html}{supprimer}</div>'
    return html

@app.route("/resto-cnou/supprimer/<int:id>")
def supprimer_menu_cnou(id):
    if session.get("admin"):
        conn = base()
        conn.execute("DELETE FROM menus_cnou WHERE id=?", (id,))
        conn.commit()
        conn.close()
    return redirect("/resto-cnou")

@app.route("/annonce/<int:id>", methods=["GET", "POST"])
def annonce(id):
    u = utilisateur_connecte()
    conn = base()
    if request.method == "POST":
        if not u:
            conn.close()
            return redirect("/connexion")
        conn.execute("INSERT INTO commentaires (annonce_id, user_id, nom, texte, date_envoi) VALUES (?, ?, ?, ?, ?)", (id, u["id"], u["nom"], request.form["texte"], maintenant()))
        conn.commit()
        a_tmp = conn.execute("SELECT user_id, titre FROM annonces WHERE id=?", (id,)).fetchone()
        conn.close()
        if a_tmp and a_tmp["user_id"] != u["id"]:
            notifier(a_tmp["user_id"], f"💬 {u['nom']} a commenté ton annonce « {a_tmp['titre']} »")
        return redirect(f"/annonce/{id}")
    conn.execute("UPDATE annonces SET vues = vues + 1 WHERE id=?", (id,))
    conn.commit()
    a = conn.execute("SELECT * FROM annonces WHERE id=?", (id,)).fetchone()
    commentaires = conn.execute("SELECT * FROM commentaires WHERE annonce_id=? ORDER BY id DESC", (id,)).fetchall()
    conn.close()
    if not a:
        return style + "<h1>Annonce introuvable</h1>" + menu()
    points = "".join([f"<p>🤝 {p}</p>" for p in POINTS_RENCONTRE])
    html = style + "<h1>Détail</h1>" + menu() + afficher(a) + f"""
    <div class="annonce"><h3>🤝 Points de rencontre sécurisés</h3>{points}
    <a href="https://wa.me/{a['whatsapp']}?text=Bonjour,%20je%20suis%20intéressé%20par%20{a['titre']}%20sur%20UOB%20MARKET.%20On%20se%20retrouve%20à%20l'UOB%20?" target="_blank">💬 Contacter le vendeur</a>
    <h3>⭐ Noter ce vendeur</h3>
    <form method="post" action="/noter/{a['id']}">
    <select name="note"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select>
    <button>Noter</button></form></div>
    <div class="annonce"><h3>💬 Commentaires</h3>"""
    if u:
        html += """<form method="post"><p><input name="texte" placeholder="C'est encore dispo ?" size="40" required></p>
        <p><button>Commenter</button></p></form>"""
    else:
        html += '<p>Connecte-toi pour commenter.</p><a href="/connexion">Connexion</a>'
    for c in commentaires:
        html += f'<p><b>{c["nom"]}</b> : {c["texte"]}<br><small>{c["date_envoi"]}</small></p>'
    return html + "</div>"

@app.route("/noter/<int:id>", methods=["POST"])
def noter(id):
    conn = base()
    a = conn.execute("SELECT whatsapp, user_id, titre FROM annonces WHERE id=?", (id,)).fetchone()
    if a:
        conn.execute("INSERT INTO notes (whatsapp, note) VALUES (?, ?)", (a["whatsapp"], int(request.form["note"])))
        conn.commit()
    conn.close()
    if a:
        notifier(a["user_id"], f"⭐ Tu as reçu une note de {request.form['note']}/5 pour « {a['titre']} »")
    return redirect(f"/annonce/{id}")

@app.route("/favori/<int:id>")
def favori(id):
    favoris = session.get("favoris", [])
    favoris.remove(id) if id in favoris else favoris.append(id)
    session["favoris"] = favoris
    return redirect("/favoris")

@app.route("/favoris")
def favoris():
    html = style + "<h1>❤️ Mes favoris</h1>" + menu()
    ids = session.get("favoris", [])
    if not ids:
        return html + "<p>Aucun favori pour le moment.</p>"
    conn = base()
    for id in ids:
        a = conn.execute("SELECT * FROM annonces WHERE id=? AND statut='validee'", (id,)).fetchone()
        if a:
            html += afficher(a)
    conn.close()
    return html

@app.route("/signaler/<int:id>")
def signaler(id):
    conn = base()
    conn.execute("UPDATE annonces SET signalements = signalements + 1 WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return style + "<h1>🚨 Merci, annonce signalée</h1>" + menu()

def formulaire_annonce(a=None, whatsapp=""):
    options = "".join([f'<option {"selected" if a and a["categorie"] == c else ""}>{c}</option>' for c in CATEGORIES])
    types = "".join([f'<option {"selected" if a and a["type_offre"] == t else ""}>{t}</option>' for t in ["Vente", "Location", "Troc"]])
    v = lambda champ: a[champ] if a else ""
    return f"""
    <form method="post" enctype="multipart/form-data">
        <p><input name="titre" placeholder="Produit, ex: Téléphone Samsung" size="40" value="{v('titre')}" required></p>
        <p><select name="categorie">{options}</select><select name="type_offre">{types}</select></p>
        <p><input name="description" placeholder="Description" size="40" value="{v('description')}"></p>
        <p><input name="prix" placeholder="Prix en FCFA, ex: 50000" size="40" value="{v('prix')}" required></p>
        <p><input name="echange" placeholder="💱 Échange accepté contre... (optionnel)" size="40" value="{v('echange')}"></p>
        <p><input name="quartier" placeholder="Quartier, ex: Akanda" size="40" value="{v('quartier')}"></p>
        <p><input name="whatsapp" placeholder="Ton WhatsApp" size="40" value="{v('whatsapp') or whatsapp}" required></p>
        <p>📸 Photos (plusieurs possibles) : <input type="file" name="photos" accept="image/*" multiple></p>
        <p><button type="submit">Enregistrer</button></p>
    </form>"""

def sauver_photos(annonce_id):
    fichiers = [f for f in request.files.getlist("photos") if f and f.filename]
    if not fichiers:
        return ""
    os.makedirs("static/uploads", exist_ok=True)
    conn = base()
    conn.execute("DELETE FROM photos WHERE annonce_id=?", (annonce_id,))
    for f in fichiers:
        f.save(os.path.join("static/uploads", f.filename))
        conn.execute("INSERT INTO photos (annonce_id, fichier) VALUES (?, ?)", (annonce_id, f.filename))
    conn.commit()
    conn.close()
    return fichiers[0].filename

@app.route("/publier", methods=["GET", "POST"])
def publier():
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    if request.method == "POST":
        expiration = (datetime.now() + timedelta(days=DUREE_ANNONCE_JOURS)).isoformat()
        conn = base()
        curseur = conn.execute(
            "INSERT INTO annonces (titre, description, prix, quartier, whatsapp, photo, date_depot, categorie, type_offre, echange, user_id, date_expiration) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (request.form["titre"], request.form.get("description", ""), request.form["prix"], request.form.get("quartier", ""), request.form["whatsapp"], "", maintenant(), request.form.get("categorie", "Autre"), request.form.get("type_offre", "Vente"), request.form.get("echange", ""), u["id"], expiration))
        conn.commit()
        numero = curseur.lastrowid
        conn.close()
        premiere = sauver_photos(numero)
        if premiere:
            conn = base()
            conn.execute("UPDATE annonces SET photo=? WHERE id=?", (premiere, numero))
            conn.commit()
            conn.close()
        return style + f"<h1>✅ Annonce reçue !</h1><p>Numéro de suivi : <b>{numero}</b></p><p>⏳ En attente de validation, tu recevras une 📩 notification.</p>" + menu()
    return style + "<h1>Publier une annonce</h1>" + menu() + formulaire_annonce(whatsapp=u["whatsapp"])

@app.route("/mes-annonces")
def mes_annonces():
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    expirer_annonces()
    conn = base()
    annonces = conn.execute("SELECT * FROM annonces WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
    conn.close()
    html = style + "<h1>📦 Mes annonces</h1>" + menu()
    if not annonces:
        html += "<p>Tu n'as encore rien publié.</p>"
    for a in annonces:
        html += afficher(a, mienne=True)
    return html

@app.route("/modifier/<int:id>", methods=["GET", "POST"])
def modifier(id):
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    conn = base()
    a = conn.execute("SELECT * FROM annonces WHERE id=? AND user_id=?", (id, u["id"])).fetchone()
    if not a:
        conn.close()
        return style + "<h1>⛔ Ce n'est pas ton annonce</h1>" + menu()
    if request.method == "POST":
        conn.execute("""UPDATE annonces SET titre=?, description=?, prix=?, quartier=?, whatsapp=?, categorie=?, type_offre=?, echange=?, statut='en_attente' WHERE id=?""",
                     (request.form["titre"], request.form.get("description", ""), request.form["prix"], request.form.get("quartier", ""), request.form["whatsapp"], request.form.get("categorie", "Autre"), request.form.get("type_offre", "Vente"), request.form.get("echange", ""), id))
        conn.commit()
        conn.close()
        premiere = sauver_photos(id)
        if premiere:
            conn = base()
            conn.execute("UPDATE annonces SET photo=? WHERE id=?", (premiere, id))
            conn.commit()
            conn.close()
        return style + "<h1>✏️ Annonce modifiée !</h1><p>⏳ Elle repasse en validation.</p>" + menu()
    conn.close()
    return style + "<h1>✏️ Modifier mon annonce</h1>" + menu() + formulaire_annonce(a)

@app.route("/supprimer/<int:id>")
def supprimer_mienne(id):
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    conn = base()
    conn.execute("DELETE FROM photos WHERE annonce_id IN (SELECT id FROM annonces WHERE id=? AND user_id=?)", (id, u["id"]))
    conn.execute("DELETE FROM annonces WHERE id=? AND user_id=?", (id, u["id"]))
    conn.commit()
    conn.close()
    return redirect("/mes-annonces")

@app.route("/republier/<int:id>")
def republier(id):
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    expiration = (datetime.now() + timedelta(days=DUREE_ANNONCE_JOURS)).isoformat()
    conn = base()
    conn.execute("UPDATE annonces SET statut='en_attente', date_expiration=? WHERE id=? AND user_id=?", (expiration, id, u["id"]))
    conn.commit()
    conn.close()
    return redirect("/mes-annonces")

@app.route("/demander-epingle/<int:id>")
def demander_epingle(id):
    u = utilisateur_connecte()
    if not u:
        return redirect("/connexion")
    conn = base()
    conn.execute("UPDATE annonces SET demande_epingle=1 WHERE id=? AND user_id=?", (id, u["id"]))
    conn.commit()
    conn.close()
    return style + f"""<h1>📌 Demande envoyée !</h1>
    <p>Envoie {PRIX_EPINGLE} FCFA à l'admin (Airtel/Moov Money), elle épinglera ton annonce 7 jours en haut de l'accueil.</p>
    <a href="https://wa.me/24162864028?text=Bonjour,%20je%20veux%20épingler%20mon%20annonce%20n°{id}%20sur%20UOB%20MARKET" target="_blank">💬 WhatsApp admin</a>
    """ + menu()

@app.route("/je-cherche", methods=["GET", "POST"])
def je_cherche():
    u = utilisateur_connecte()
    if request.method == "POST":
        if not u:
            return redirect("/connexion")
        conn = base()
        conn.execute("INSERT INTO demandes (titre, budget, whatsapp, date_depot, user_id) VALUES (?, ?, ?, ?, ?)", (request.form["titre"], request.form.get("budget", ""), request.form["whatsapp"], maintenant(), u["id"]))
        conn.commit()
        conn.close()
        return style + "<h1>✅ Demande reçue !</h1>" + menu()
    conn = base()
    demandes = conn.execute("SELECT * FROM demandes WHERE statut='validee' ORDER BY id DESC").fetchall()
    conn.close()
    html = style + "<h1>🔎 Je cherche</h1>" + menu() + f"""
    <form method="post">
        <p><input name="titre" placeholder="Je cherche... ex: livre de droit" size="40" required></p>
        <p><input name="budget" placeholder="Budget en FCFA" size="40"></p>
        <p><input name="whatsapp" placeholder="Ton WhatsApp" size="40" value="{u['whatsapp'] if u else ''}" required></p>
        <p><button>Publier ma demande</button></p>
    </form><h2>Demandes des étudiants</h2>"""
    for d in demandes:
        html += f'<div class="annonce"><h3>🔎 {d["titre"]}</h3><p>Budget : {d["budget"]} FCFA</p><a href="https://wa.me/{d["whatsapp"]}" target="_blank">💬 J\'ai ça !</a></div>'
    return html

@app.route("/perdus", methods=["GET", "POST"])
def perdus():
    u = utilisateur_connecte()
    if request.method == "POST":
        if not u:
            return redirect("/connexion")
        conn = base()
        conn.execute("INSERT INTO perdus (objet, lieu, type_objet, whatsapp, date_depot, user_id) VALUES (?, ?, ?, ?, ?, ?)", (request.form["objet"], request.form.get("lieu", ""), request.form["type_objet"], request.form["whatsapp"], maintenant(), u["id"]))
        conn.commit()
        conn.close()
        return style + "<h1>✅ Reçu !</h1>" + menu()
    conn = base()
    objets = conn.execute("SELECT * FROM perdus WHERE statut='validee' ORDER BY id DESC").fetchall()
    conn.close()
    html = style + "<h1>🎒 Objets perdus / trouvés</h1>" + menu() + f"""
    <form method="post">
        <p><select name="type_objet"><option>Perdu</option><option>Trouvé</option></select></p>
        <p><input name="objet" placeholder="Objet, ex: carte d'étudiant" size="40" required></p>
        <p><input name="lieu" placeholder="Lieu, ex: BU, amphi 2..." size="40"></p>
        <p><input name="whatsapp" placeholder="Ton WhatsApp" size="40" value="{u['whatsapp'] if u else ''}" required></p>
        <p><button>Publier</button></p>
    </form>"""
    for o in objets:
        emoji = "😢" if o["type_objet"] == "Perdu" else "🎉"
        html += f'<div class="annonce"><h3>{emoji} {o["type_objet"]} : {o["objet"]}</h3><p>📍 {o["lieu"]} | {o["date_depot"]}</p><a href="https://wa.me/{o["whatsapp"]}" target="_blank">💬 Contacter</a></div>'
    return html

@app.route("/covoiturage", methods=["GET", "POST"])
def covoiturage():
    u = utilisateur_connecte()
    if request.method == "POST":
        if not u:
            return redirect("/connexion")
        conn = base()
        conn.execute("INSERT INTO trajets (depart, arrivee, heure, prix, whatsapp, date_depot, user_id) VALUES (?, ?, ?, ?, ?, ?, ?)", (request.form["depart"], request.form["arrivee"], request.form.get("heure", ""), request.form.get("prix", ""), request.form["whatsapp"], maintenant(), u["id"]))
        conn.commit()
        conn.close()
        return style + "<h1>✅ Trajet reçu !</h1>" + menu()
    conn = base()
    trajets = conn.execute("SELECT * FROM trajets WHERE statut='validee' ORDER BY id DESC").fetchall()
    conn.close()
    html = style + "<h1>🚗 Covoiturage campus</h1>" + menu() + f"""
    <form method="post">
        <p><input name="depart" placeholder="Départ, ex: Akanda" size="40" required></p>
        <p><input name="arrivee" placeholder="Arrivée, ex: UOB" size="40" required></p>
        <p><input name="heure" placeholder="Heure, ex: 7h30" size="40"></p>
        <p><input name="prix" placeholder="Participation en FCFA" size="40"></p>
        <p><input name="whatsapp" placeholder="Ton WhatsApp" size="40" value="{u['whatsapp'] if u else ''}" required></p>
        <p><button>Proposer un trajet</button></p>
    </form>"""
    for t in trajets:
        html += f'<div class="annonce"><h3>🚗 {t["depart"]} → {t["arrivee"]}</h3><p>🕐 {t["heure"]} | {t["prix"]} FCFA</p><a href="https://wa.me/{t["whatsapp"]}" target="_blank">💬 Réserver</a></div>'
    return html

@app.route("/suivi", methods=["GET", "POST"])
def suivi():
    html = style + "<h1>🔎 Suivi de mon annonce</h1>" + menu() + """
    <form method="post"><p><input name="numero" placeholder="Ton numéro de suivi" size="40" required></p>
    <p><button>Vérifier</button></p></form>"""
    if request.method == "POST":
        expirer_annonces()
        conn = base()
        a = conn.execute("SELECT * FROM annonces WHERE id=?", (request.form["numero"],)).fetchone()
        conn.close()
        if not a:
            html += "<p>❓ Aucune annonce avec ce numéro.</p>"
        else:
            etats = {"en_attente": "⏳ En attente", "validee": "✅ Validée", "rejetee": "❌ Rejetée", "expiree": "⏰ Expirée"}
            html += f'<p><b>{a["titre"]}</b> : {etats.get(a["statut"], a["statut"])}</p><p>Déposée le {a["date_depot"]} | 👁 {a["vues"]} vues</p>'
    return html

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST" and "mot_de_passe" in request.form:
        if request.form["mot_de_passe"] == MOT_DE_PASSE_ADMIN:
            session["admin"] = True
            return redirect("/admin")
        return style + "<h1>❌ Mot de passe incorrect</h1>" + menu()
    if not session.get("admin"):
        return style + """<h1>🔐 Espace admin</h1>
        <form method="post"><p><input type="password" name="mot_de_passe" placeholder="Mot de passe" size="40" required></p>
        <p><button>Entrer</button></p></form>""" + menu()
    if request.method == "POST" and "pub_titre" in request.form:
        conn = base()
        conn.execute("INSERT INTO pubs (titre, texte, whatsapp) VALUES (?, ?, ?)", (request.form["pub_titre"], request.form.get("pub_texte", ""), request.form.get("pub_whatsapp", "")))
        conn.commit()
        conn.close()
        return redirect("/admin")
    expirer_annonces()
    conn = base()
    html = style + "<h1>🗂 Tableau de bord admin</h1>" + menu() + '<a href="/admin/deconnexion">Se déconnecter admin</a>'
       aujourd_hui = datetime.now().strftime("%Y-%m-%d")
    html += "<h2>🍽️ Resto CNOU : publier un menu</h2>"
    html += f"""
    <form method="post" action="/resto-cnou" enctype="multipart/form-data">
        <input type="hidden" name="retour" value="admin">
        <p><input name="titre" placeholder="Plat, ex: Poulet braisé + riz" size="40" required></p>
        <p><input name="description" placeholder="Détails, ex: avec banane plantain" size="40"></p>
        <p><input name="prix" placeholder="Prix en FCFA, ex: 500" size="40"></p>
        <p><select name="moment"><option>Midi</option><option>Soir</option><option>Toute la journée</option><option>📢 Annonce CNOU</option></select>
        <input type="date" name="date_menu" value="{aujourd_hui}"></p>
        <p>📸 Photo du plat : <input type="file" name="photo" accept="image/*"></p>
        <p><button>Publier le menu CNOU</button></p>
    </form>"""
    for m in conn.execute("SELECT * FROM menus_cnou ORDER BY date_menu DESC, id DESC").fetchall():
        html += f'<div class="annonce"><p>🍽️ {m["titre"]} | {m["moment"]} | {m["date_menu"]} | {m["prix"]} FCFA</p><a href="/resto-cnou/supprimer/{m["id"]}">🗑 Supprimer</a></div>'
    html += "<h2>📢 Publicités</h2>"
    html += """<form method="post">
        <p><input name="pub_titre" placeholder="Titre de la pub" size="40" required></p>
        <p><input name="pub_texte" placeholder="Texte de la pub" size="40"></p>
        <p><input name="pub_whatsapp" placeholder="WhatsApp de la boutique" size="40"></p>
        <p><button>Ajouter la pub</button></p></form>"""
    for pub in conn.execute("SELECT * FROM pubs ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>📢 {pub["titre"]} : {pub["texte"]}</p><a href="/admin/pub/supprimer/{pub["id"]}">🗑 Supprimer</a></div>'
    html += "<h2>🔑 Codes mot de passe oublié</h2>"
    for r in conn.execute("SELECT * FROM resets ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>N° étudiant : {r["numero_etudiant"]} | Code : <b>{r["code"]}</b> | {r["date_demande"]}</p></div>'
    html += "<h2>👥 Étudiants inscrits</h2>"
    for u in conn.execute("SELECT * FROM utilisateurs ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{u["nom"]} | N° étudiant : {u["numero_etudiant"]} | {u["whatsapp"]} | inscrit le {u["date_inscription"]}</p></div>'
    html += "<h2>🛒 Annonces</h2>"
    for a in conn.execute("SELECT * FROM annonces ORDER BY demande_epingle DESC, signalements DESC, id DESC").fetchall():
        html += afficher(a, admin=True)
    html += "<h2>📚 Cours, TD et sujets</h2>"
    for c in conn.execute("SELECT * FROM cours ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{c["titre"]} | {c["type_doc"]} | {c["matiere"]} | {c["filiere"]} {c["niveau"]} | {c["statut"]} | ⬇️ {c["telechargements"]}</p><a href="/admin/cours/valider/{c["id"]}">✅</a><a href="/admin/cours/rejeter/{c["id"]}">❌</a><a href="/admin/cours/supprimer/{c["id"]}">🗑</a></div>'
    html += "<h2>🖨️ Impression</h2>"
    for i in conn.execute("SELECT * FROM impressions ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{i["quartier"]} | {i["prix_page"]} FCFA/page | {i["couleur"]} | {i["statut"]} | {i["whatsapp"]}</p><a href="/admin/impressions/valider/{i["id"]}">✅</a><a href="/admin/impressions/rejeter/{i["id"]}">❌</a><a href="/admin/impressions/supprimer/{i["id"]}">🗑</a></div>'
    html += "<h2>💬 Commentaires récents</h2>"
    for c in conn.execute("SELECT * FROM commentaires ORDER BY id DESC LIMIT 20").fetchall():
        html += f'<div class="annonce"><p><b>{c["nom"]}</b> sur annonce n°{c["annonce_id"]} : {c["texte"]}</p><a href="/admin/commentaire/supprimer/{c["id"]}">🗑 Supprimer</a></div>'
    html += "<h2>🔎 Demandes Je cherche</h2>"
    for d in conn.execute("SELECT * FROM demandes ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{d["titre"]} | {d["budget"]} FCFA | {d["statut"]} | {d["whatsapp"]}</p><a href="/admin/demandes/valider/{d["id"]}">✅</a><a href="/admin/demandes/rejeter/{d["id"]}">❌</a><a href="/admin/demandes/supprimer/{d["id"]}">🗑</a></div>'
    html += "<h2>🎒 Perdus/Trouvés</h2>"
    for o in conn.execute("SELECT * FROM perdus ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{o["type_objet"]} : {o["objet"]} | {o["lieu"]} | {o["statut"]} | {o["whatsapp"]}</p><a href="/admin/perdus/valider/{o["id"]}">✅</a><a href="/admin/perdus/rejeter/{o["id"]}">❌</a><a href="/admin/perdus/supprimer/{o["id"]}">🗑</a></div>'
    html += "<h2>🚗 Covoiturage</h2>"
    for t in conn.execute("SELECT * FROM trajets ORDER BY id DESC").fetchall():
        html += f'<div class="annonce"><p>{t["depart"]} → {t["arrivee"]} | {t["heure"]} | {t["statut"]} | {t["whatsapp"]}</p><a href="/admin/trajets/valider/{t["id"]}">✅</a><a href="/admin/trajets/rejeter/{t["id"]}">❌</a><a href="/admin/trajets/supprimer/{t["id"]}">🗑</a></div>'
    conn.close()
    return html

@app.route("/admin/pub/supprimer/<int:id>")
def admin_supprimer_pub(id):
    if session.get("admin"):
        conn = base()
        conn.execute("DELETE FROM pubs WHERE id=?", (id,))
        conn.commit()
        conn.close()
    return redirect("/admin")

@app.route("/admin/commentaire/supprimer/<int:id>")
def admin_supprimer_commentaire(id):
    if session.get("admin"):
        conn = base()
        conn.execute("DELETE FROM commentaires WHERE id=?", (id,))
        conn.commit()
        conn.close()
    return redirect("/admin")

@app.route("/admin/epingler/<int:id>")
def admin_epingler(id):
    if not session.get("admin"):
        return redirect("/admin")
    jusqua = (datetime.now() + timedelta(days=7)).isoformat()
    conn = base()
    a = conn.execute("SELECT user_id, titre FROM annonces WHERE id=?", (id,)).fetchone()
    conn.execute("UPDATE annonces SET epingle_jusqua=?, demande_epingle=0 WHERE id=?", (jusqua, id))
    conn.commit()
    conn.close()
    if a:
        notifier(a["user_id"], f"📌 Ton annonce « {a['titre']} » est épinglée en haut de l'accueil pour 7 jours !")
    return redirect("/admin")

@app.route("/admin/<table>/<action>/<int:id>")
def admin_action(table, action, id):
    if not session.get("admin") or table not in ["annonces", "demandes", "perdus", "trajets", "cours", "impressions"]:
        return redirect("/admin")
    conn = base()
    ligne = conn.execute(f"SELECT * FROM {table} WHERE id=?", (id,)).fetchone()
    if action == "supprimer":
        if table == "annonces":
            conn.execute("DELETE FROM photos WHERE annonce_id=?", (id,))
            conn.execute("DELETE FROM commentaires WHERE annonce_id=?", (id,))
        conn.execute(f"DELETE FROM {table} WHERE id=?", (id,))
    elif action in ["valider", "rejeter"]:
        nouveau = "validee" if action == "valider" else "rejetee"
        if table == "annonces" and action == "valider":
            expiration = (datetime.now() + timedelta(days=DUREE_ANNONCE_JOURS)).isoformat()
            conn.execute("UPDATE annonces SET statut=?, date_expiration=? WHERE id=?", (nouveau, expiration, id))
        else:
            conn.execute(f"UPDATE {table} SET statut=? WHERE id=?", (nouveau, id))
    conn.commit()
    conn.close()
    if ligne and action in ["valider", "rejeter"]:
        noms = {"annonces": ligne["titre"], "demandes": ligne["titre"], "perdus": ligne["objet"], "trajets": f'{ligne["depart"]} → {ligne["arrivee"]}', "cours": ligne["titre"], "impressions": f'Impression {ligne["quartier"]}'}
        emoji = "✅ validée, elle est en ligne !" if action == "valider" else "❌ rejetée par l'admin."
        notifier(ligne["user_id"], f"📩 « {noms[table]} » a été {emoji}")
        if table == "annonces" and action == "valider":
            conn = base()
            alertes = conn.execute("SELECT * FROM alertes WHERE user_id != ?", (ligne["user_id"] or -1,)).fetchall()
            conn.close()
            texte = (ligne["titre"] + " " + ligne["categorie"]).lower()
            for al in alertes:
                if al["mot_cle"] in texte:
                    notifier(al["user_id"], f"🔔 Alerte « {al['mot_cle']} » : nouvelle annonce « {ligne['titre']} » à {ligne['prix']} FCFA !")
    return redirect("/admin")

@app.route("/admin/verifier/<int:id>")
def verifier(id):
    if not session.get("admin"):
        return redirect("/admin")
    conn = base()
    a = conn.execute("SELECT whatsapp, user_id FROM annonces WHERE id=?", (id,)).fetchone()
    if a:
        conn.execute("UPDATE annonces SET verifie=1 WHERE whatsapp=?", (a["whatsapp"],))
        conn.commit()
    conn.close()
    if a:
        notifier(a["user_id"], "⭐ Félicitations, tu es maintenant vendeur vérifié sur UOB MARKET !")
    return redirect("/admin")

@app.route("/admin/deconnexion")
def deconnexion_admin():
    session.pop("admin", None)
    return redirect("/")

@app.route("/regles")
def regles():
    return style + "<h1>📜 Règles de UOB MARKET</h1>" + menu() + """
    <div class="annonce" style="text-align:left">
    <h3>1. Qui peut utiliser le site</h3>
    <p>UOB MARKET est réservé aux étudiants. Ton numéro étudiant doit être le tien et exact. Un compte par personne. Tout compte créé avec de fausses informations peut être supprimé sans préavis.</p>
    <h3>2. Ce qui est interdit de vendre</h3>
    <p>Armes, drogues et produits illicites, médicaments, faux documents, diplômes ou travaux d'examen, comptes et mots de passe, produits volés, et tout ce que la loi gabonaise interdit. Les annonces contraires sont supprimées et le compte peut être banni définitivement.</p>
    <h3>3. Tes annonces</h3>
    <p>Tu es responsable de ce que tu publies : description honnête, prix réel, photos qui sont les tiennes et qui montrent le vrai produit. Pas de doublons, pas de spam, pas d'annonces trompeuses. Chaque annonce est vérifiée avant publication et expire après 30 jours.</p>
    <h3>4. Cours et documents</h3>
    <p>Ne dépose que des documents que tu as le droit de partager : tes cours, tes résumés, d'anciens sujets. Interdit : sujets d'examen à venir, corrigés obtenus frauduleusement, documents piratés. L'admin peut supprimer tout document douteux.</p>
    <h3>5. Les transactions</h3>
    <p>UOB MARKET met les étudiants en contact, mais ne vend rien lui-même. L'achat, le paiement et la livraison se font directement entre l'acheteur et le vendeur, sous leur entière responsabilité. Le site ne garantit ni la qualité des produits, ni le paiement, et n'est pas partie à la transaction.</p>
    <h3>6. Sécurité, les règles d'or</h3>
    <p>Ne paie jamais à l'avance une personne que tu ne connais pas. Retrouve-toi toujours dans un lieu public du campus (BU, resto U, entrée principale), en journée si possible. Vérifie le produit avant de payer. Si une offre semble trop belle pour être vraie, c'est probablement une arnaque : signale-la avec le bouton 🚨.</p>
    <h3>7. Comportement</h3>
    <p>Insultes, harcèlement, menaces, propos discriminatoires et commentaires abusifs sont interdits, sur le site comme dans les échanges liés à une annonce.</p>
    <h3>8. Modération</h3>
    <p>L'admin peut valider, rejeter, modifier la visibilité ou supprimer toute annonce, tout commentaire et tout compte qui ne respecte pas ces règles, sans avoir à se justifier. Les annonces épinglées et les publicités sont des services payants activés après paiement confirmé ; aucun remboursement si l'annonce est supprimée pour non-respect des règles.</p>
    <h3>9. Tes données</h3>
    <p>Ton nom, ton numéro étudiant et ton WhatsApp servent uniquement au fonctionnement du site. Ton WhatsApp est visible par les acheteurs pour te contacter : ne publie que le numéro que tu acceptes de montrer. Tes données ne sont pas vendues. Tu peux demander la suppression de ton compte à l'admin sur WhatsApp.</p>
    <h3>10. Litiges</h3>
    <p>En cas de problème entre acheteur et vendeur, essayez d'abord de régler ça entre vous. Tu peux signaler l'annonce et écrire à l'admin, qui pourra retirer l'annonce ou bannir le compte concerné, mais qui ne peut ni rembourser ni récupérer un produit à ta place.</p>
    <h3>11. Évolution des règles</h3>
    <p>Ces règles peuvent être modifiées à tout moment. En continuant d'utiliser UOB MARKET, tu acceptes la version en vigueur.</p>
    <p><b>En t'inscrivant sur UOB MARKET, tu déclares avoir lu et accepté ces règles.</b></p>
    </div>
    """

@app.route("/a-propos")
def a_propos():
    return style + "<h1>À propos</h1>" + menu() + """
    <p>Bienvenue sur UOB MARKET, le marché des étudiants de l'UOB.</p>
    <p>Chaque annonce est vérifiée avant publication et expire après 30 jours.</p>
    <p>📚 Partage tes cours, TD et anciens sujets, et trouve une imprimante près de chez toi dans 🖨️ Impression.</p>
    <p>📱 Astuce : dans ton navigateur, choisis « Ajouter à l'écran d'accueil » pour installer UOB MARKET comme une appli.</p>
    <p>Retrouve-toi toujours dans un lieu public du campus.</p>"""

@app.route("/contact")
def contact():
    return style + "<h1>Contact</h1>" + menu() + """
    <p>Un problème ? Écris-moi sur WhatsApp :</p>
    <a href="https://wa.me/24162864028?text=Bonjour,%20je%20viens%20de%20UOB%20MARKET" target="_blank">💬 WhatsApp : 062 86 40 28</a>"""

@app.route("/robots.txt")
def robots():
    return Response("User-agent: *\nAllow: /\nSitemap: https://uob-market-1.onrender.com/sitemap.xml", mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://uob-market-1.onrender.com/</loc></url><url><loc>https://uob-market-1.onrender.com/cours</loc></url><url><loc>https://uob-market-1.onrender.com/impression</loc></url><url><loc>https://uob-market-1.onrender.com/a-propos</loc></url><url><loc>https://uob-market-1.onrender.com/je-cherche</loc></url><url><loc>https://uob-market-1.onrender.com/perdus</loc></url><url><loc>https://uob-market-1.onrender.com/covoiturage</loc></url></urlset>', mimetype="application/xml")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)
