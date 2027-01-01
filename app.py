from flask import Flask, request, redirect, session, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from markupsafe import escape
import os, random
from datetime import datetime, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cle-locale-dev")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
MOT_DE_PASSE_ADMIN = os.environ.get("ADMIN_PASSWORD", "uob2026")
import base64, json, urllib.request, urllib.parse
def envoyer_cloudinary(f):
    data = base64.b64encode(f.read()).decode()
    mime = f.mimetype or "image/jpeg"
    corps = urllib.parse.urlencode({"file": f"data:{mime};base64,{data}", "upload_preset": "uobmarket"}).encode()
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/eollucgk/image/upload", data=corps)
    with urllib.request.urlopen(req, timeout=30) as rep:
        return json.loads(rep.read())["secure_url"]
def url_photo(x):
    return x if x and x.startswith("http") else "/static/uploads/" + (x or "")
def e(x): return escape(x if x is not None else "")
CATEGORIES = ["Livres","Téléphones","Vêtements","Logement","Services","Autre"]
DEPARTEMENTS = {
"FLSH - Lettres et Sciences Humaines": {
"Anthropologie": ["Anthropologie culturelle","Anthropologie sociale","Ethnographie","Anthropologie de la parenté","Anthropologie religieuse","Méthodologie de terrain"],
"Géographie": ["Géographie physique","Géographie humaine","Géographie urbaine","Géographie rurale","Géographie économique","Cartographie et SIG","Climatologie","Géomorphologie","Hydrologie","Aménagement du territoire","Géographie de la population","Transports et mobilités","Environnement et développement durable","Statistiques en géographie","Méthodologie de la recherche"],
"Histoire": ["Histoire du Gabon","Histoire de l'Afrique","Histoire contemporaine","Histoire ancienne","Histoire médiévale","Histoire des relations internationales","Méthodologie historique"],
"Littératures africaines": ["Littérature gabonaise","Roman africain","Poésie africaine","Théâtre africain","Littérature orale","Critique littéraire"],
"Lettres modernes": ["Littérature française","Grammaire","Linguistique","Stylistique","Littérature comparée","Expression écrite"],
"Philosophie": ["Philosophie antique","Philosophie moderne","Philosophie africaine","Éthique","Logique","Philosophie politique","Épistémologie"],
"Psychologie": ["Psychologie générale","Psychologie sociale","Psychologie du développement","Psychopathologie","Psychologie cognitive","Méthodologie et statistiques"],
"Sciences du langage": ["Linguistique générale","Phonétique et phonologie","Syntaxe","Sémantique","Sociolinguistique","Langues gabonaises"],
"Sciences de l'Information et de la Communication": ["Théories de la communication","Journalisme","Communication des organisations","Médias et société","Communication digitale","Relations publiques"],
"Sociologie": ["Sociologie générale","Sociologie urbaine","Sociologie de la famille","Sociologie du travail","Méthodes d'enquête","Statistiques sociales"],
"Études anglophones": ["Grammaire anglaise","Littérature anglaise","Littérature américaine","Civilisation britannique","Civilisation américaine","Traduction"],
"Études germaniques": ["Grammaire allemande","Littérature allemande","Civilisation allemande","Traduction","Expression orale"],
"Études hispaniques": ["Grammaire espagnole","Littérature espagnole","Civilisation espagnole","Civilisation latino-américaine","Traduction"]},
"FDSE - Droit et Sciences Économiques": {
"Droit": ["Droit constitutionnel","Droit administratif","Droit civil","Droit pénal","Droit des obligations","Droit commercial","Droit du travail","Droit international public","Finances publiques","Procédure civile"],
"Sciences économiques": ["Microéconomie","Macroéconomie","Économie du développement","Économétrie","Statistiques","Monnaie et banque","Finances publiques","Économie internationale"],
"Gestion": ["Comptabilité générale","Marketing","Management","Gestion des ressources humaines","Finance d'entreprise","Entrepreneuriat","Droit des affaires"],
"Science politique": ["Science politique générale","Relations internationales","Politiques publiques","Sociologie politique","Histoire des idées politiques","Institutions politiques gabonaises"]},
"FS - Sciences": {
"Mathématiques": ["Analyse","Algèbre","Probabilités","Statistiques","Géométrie","Équations différentielles"],
"Physique": ["Mécanique","Électricité","Optique","Thermodynamique","Physique moderne","Électronique"],
"Chimie": ["Chimie générale","Chimie organique","Chimie minérale","Chimie analytique","Biochimie"],
"Biologie": ["Biologie cellulaire","Génétique","Physiologie","Écologie","Microbiologie","Botanique","Zoologie"],
"Informatique": ["Algorithmique","Programmation Python","Bases de données","Réseaux","Systèmes d'exploitation","Développement web"],
"Géologie": ["Géologie générale","Minéralogie","Pétrologie","Géologie structurale","Hydrogéologie","Géophysique"]}}
TYPES_DOC = ["Cours","TP","TD","Exercice corrigé","Ancien sujet","Résumé"]
PARCOURS = {"Géographie": {"Parcours fondamental": {},"Parcours professionnel - Géotechnologie appliquée au développement et à l'environnement durable": {"L1 - Semestre 1": ["Bases de données (BDD)","Géotraitement","Cartographie générale","Initiation à l'informatique","Initiation à la programmation"],"L1 - Semestre 2": ["Mathématiques appliquées","Physique appliquée","Statistiques descriptives","Cartographie thématique","Initiation à RStudio"]}}}
SEMESTRES = ["L1 - Semestre 1","L1 - Semestre 2","L2 - Semestre 3","L2 - Semestre 4","L3 - Semestre 5","L3 - Semestre 6","M1 - Semestre 7","M1 - Semestre 8","M2 - Semestre 9","M2 - Semestre 10"]
TYPES_LIEU = ["Amphi","Bâtiment","Faculté","Service","Bibliothèque","Resto","Logement","Sport","Autre"]
CATEGORIES_FIL = ["❓ Question","📢 Info","🤝 Entraide","🎉 Vie du campus"]
TYPES_SERVICE = ["🧺 Lessive","🍔 Livraison nourriture","🛒 Courses","💇 Coiffure","📱 Réparation téléphone","💻 Réparation ordinateur","📦 Déménagement","🧹 Ménage","✂️ Couture","📸 Photo / Vidéo","🎨 Design / Affiche","Autre"]
class Base:
    def __init__(self): self.conn = psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)
    def execute(self, sql, params=()):
        cur = self.conn.cursor(); cur.execute(sql.replace("?", "%s"), params); return cur
    def commit(self): self.conn.commit()
    def close(self): self.conn.close()
def base(): return Base()
def maintenant(): return datetime.now().strftime("%d/%m/%Y à %H:%M")
    def init_base():
    conn = base()
    for sql in [
    "CREATE TABLE IF NOT EXISTS utilisateurs (id SERIAL PRIMARY KEY, nom TEXT, numero_etudiant TEXT UNIQUE, whatsapp TEXT, mot_de_passe TEXT, date_inscription TEXT)",
    "CREATE TABLE IF NOT EXISTS annonces (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, photo TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, categorie TEXT DEFAULT 'Autre', type_offre TEXT DEFAULT 'Vente', echange TEXT DEFAULT '', verifie INTEGER DEFAULT 0, signalements INTEGER DEFAULT 0, vues INTEGER DEFAULT 0, user_id INTEGER, date_expiration TEXT, epingle_jusqua TEXT, demande_epingle INTEGER DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, annonce_id INTEGER, fichier TEXT)",
    "CREATE TABLE IF NOT EXISTS demandes (id SERIAL PRIMARY KEY, titre TEXT, budget TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS perdus (id SERIAL PRIMARY KEY, objet TEXT, lieu TEXT, type_objet TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS trajets (id SERIAL PRIMARY KEY, depart TEXT, arrivee TEXT, heure TEXT, prix TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, whatsapp TEXT, note INTEGER)",
    "CREATE TABLE IF NOT EXISTS notifications (id SERIAL PRIMARY KEY, user_id INTEGER, message TEXT, lu INTEGER DEFAULT 0, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS alertes (id SERIAL PRIMARY KEY, user_id INTEGER, mot_cle TEXT)",
    "CREATE TABLE IF NOT EXISTS commentaires (id SERIAL PRIMARY KEY, annonce_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS pubs (id SERIAL PRIMARY KEY, titre TEXT, texte TEXT, whatsapp TEXT)",
    "CREATE TABLE IF NOT EXISTS resets (id SERIAL PRIMARY KEY, numero_etudiant TEXT, code TEXT, date_demande TEXT)",
    "CREATE TABLE IF NOT EXISTS cours (id SERIAL PRIMARY KEY, titre TEXT, matiere TEXT, filiere TEXT, niveau TEXT, type_doc TEXT, fichier TEXT, lien TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, telechargements INTEGER DEFAULT 0, faculte TEXT DEFAULT '', departement TEXT DEFAULT '', parcours TEXT DEFAULT '', semestre TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS impressions (id SERIAL PRIMARY KEY, quartier TEXT, prix_page TEXT, couleur TEXT, details TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS menus_cnou (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, moment TEXT, date_menu TEXT, photo TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS infos (id SERIAL PRIMARY KEY, titre TEXT, categorie TEXT, texte TEXT, date_limite TEXT, lien TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS logements (id SERIAL PRIMARY KEY, titre TEXT, type_logement TEXT, prix INTEGER, quartier TEXT, description TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS jobs (id SERIAL PRIMARY KEY, titre TEXT, type_job TEXT, description TEXT, remuneration TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS lieux (id SERIAL PRIMARY KEY, nom TEXT, type_lieu TEXT, description TEXT, latitude DOUBLE PRECISION, longitude DOUBLE PRECISION, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, photo TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS posts (id SERIAL PRIMARY KEY, texte TEXT, categorie TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS post_likes (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, UNIQUE(post_id,user_id))",
    "CREATE TABLE IF NOT EXISTS post_commentaires (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS services (id SERIAL PRIMARY KEY, titre TEXT, type_service TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS urgences (id SERIAL PRIMARY KEY, nom TEXT, numero TEXT, description TEXT)"]:
        conn.execute(sql)
    if not conn.execute("SELECT id FROM urgences").fetchone():
        for nom,numero,desc in [("Police secours","177","À vérifier localement"),("Pompiers","18","À vérifier localement"),("SAMU / Ambulance","1300","À vérifier localement")]:
            conn.execute("INSERT INTO urgences (nom,numero,description) VALUES (?,?,?)", (nom,numero,desc))
    if not conn.execute("SELECT id FROM infos WHERE titre=?", ("Chambres CNOU 2026-2027 : dépôt des dossiers",)).fetchone():
        conn.execute("INSERT INTO infos (titre,categorie,texte,date_limite,lien,date_depot) VALUES (?,?,?,?,?,?)", ("Chambres CNOU 2026-2027 : dépôt des dossiers", "Logement", "Dépôt du 4 au 15 janvier 2027 au CNOU, campus UOB. Dossier : demande manuscrite au DG-CNOU, copie carte d'étudiant ou reçu d'inscription, certificat de scolarité, 2 photos d'identité, attestation de bourse si boursier, enveloppe A4, copie acte de naissance, certificat médical 3 000 FCFA au centre médical UOB, frais de dossier 3 000 FCFA.", "2027-01-15", "", maintenant()))
    conn.commit(); conn.close()
init_base()
style = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Mon UOB</title><link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#ffffff"><link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}</script><style>*{box-sizing:border-box}body{background:#fff;color:#1c1e21;font-family:'Poppins',Arial,sans-serif;font-size:14px;text-align:center;margin:0;padding:10px 10px 80px}h1{font-size:22px}h2{font-size:17px}h3{font-size:15px;margin:6px 0}a{background:#f0f2f5;color:#1c1e21;padding:7px 12px;margin:3px;text-decoration:none;font-size:13px;font-weight:600;border-radius:18px;display:inline-block}.annonce{background:#fff;border:1px solid #e4e6eb;border-radius:12px;padding:12px;margin:10px auto;max-width:620px;text-align:left;box-shadow:0 1px 3px rgba(0,0,0,.08)}.annonce img{max-width:100%;border-radius:8px}.pub{background:#fdf3e7;border:1px solid #e8d5c0;border-radius:12px;padding:12px;margin:10px auto;max-width:900px;text-align:left}input,select,textarea{background:#fff;color:#1c1e21;border:1px solid #ccd0d5;padding:9px 13px;border-radius:20px;margin:3px;font-family:inherit;font-size:14px;max-width:95%}textarea{border-radius:14px;width:95%}button{background:#8b4513;color:#fff;border:0;padding:9px 18px;border-radius:20px;cursor:pointer;font-family:inherit;font-weight:700}.barre{max-width:900px;margin:0 auto;display:flex;justify-content:space-between;align-items:center}.logo{font-size:24px;font-weight:800;text-align:left;line-height:1}.logo span{color:#8b4513}.logo small{display:block;font-size:15px;letter-spacing:3px}.burger{background:none;border:0;font-size:26px;cursor:pointer;color:#1c1e21}.installer{background:#8b4513;color:#fff;border:0;padding:10px 20px;border-radius:20px;font-weight:700;margin:10px auto 0;display:block}.fond{display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:98}.fond.ouvert{display:block}.tiroir{display:none;position:fixed;top:0;right:0;width:75%;max-width:320px;height:100%;background:#fff;z-index:99;padding:16px;text-align:left;overflow:auto}.tiroir.ouvert{display:block}.tiroir a{display:block;background:none;border-radius:0;padding:12px 5px;font-size:15px;border-bottom:1px solid #e4e6eb}.recherche{max-width:900px;margin:10px auto;background:#f0f2f5;border-radius:24px;padding:4px 4px 4px 14px;display:flex;align-items:center}.recherche input{flex:1;background:none;border:0;outline:none}.recherche button{background:none;border:0;padding:5px 8px;display:flex}.chips{max-width:900px;margin:0 auto;display:flex;gap:6px;overflow-x:auto;padding:4px 0;scrollbar-width:none;white-space:nowrap}.chips::-webkit-scrollbar{display:none}.chip.actif{background:#8b4513;color:#fff}.grille{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:900px;margin:10px auto;text-align:left}.produit{background:#fff;border:1px solid #e4e6eb;border-radius:10px;overflow:hidden;padding:0;margin:0}.produit img{width:100%;height:135px;object-fit:cover;display:block}.produit .sansphoto{height:135px;display:flex;align-items:center;justify-content:center;font-size:45px;background:#f0f2f5}.produit .infos{padding:8px}.produit .prix{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .titre{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .lieu{color:#65676b;font-size:12px}.bas{position:fixed;left:0;right:0;bottom:0;background:#fff;display:flex;justify-content:space-around;padding:6px 0;z-index:97;border-top:1px solid #e4e6eb}.bas a{background:none;margin:0;padding:3px;font-size:11px}.bas .plus{background:#8b4513;color:#fff;width:44px;height:44px;border-radius:50%;font-size:28px;line-height:44px;padding:0}.entete{height:160px;max-width:900px;margin:0 auto 14px;border-radius:14px;background-size:cover;background-position:center;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:inset 0 0 0 1000px rgba(0,0,0,.45);padding:12px}.slogan{color:#65676b;font-size:13px}.diaporama{position:relative;height:180px;max-width:900px;margin:10px auto 0;overflow:hidden;border-radius:14px}.diaporama img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity 1s}.diaporama img.active{opacity:1}.diaporama-texte{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#fff;background:rgba(0,0,0,.35);padding:12px}#carte{height:340px;max-width:900px;margin:10px auto;border-radius:14px;z-index:1}.urgence{background:#c0392b;color:#fff;font-size:16px;padding:12px 20px}</style></head><body>"""
PHOTOS = {"accueil1":"https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=1200&q=80","accueil2":"https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=1200&q=80","accueil3":"https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=1200&q=80","accueil4":"https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&w=1200&q=80","marche.jpg":"https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1200&q=80","cours.jpg":"https://images.unsplash.com/photo-1481627834876-b7833e8f5570?auto=format&fit=crop&w=1200&q=80","resto.jpg":"https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1200&q=80","perdus.jpg":"https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=1200&q=80","covoiturage.jpg":"https://images.unsplash.com/photo-1449965408869-eaa3f722e40d?auto=format&fit=crop&w=1200&q=80","logement.jpg":"https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1200&q=80","jobs.jpg":"https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=1200&q=80"}
def diaporama():
    liens=[PHOTOS[k] for k in ["accueil1","accueil2","accueil3","accueil4"]]
    photos="".join([f'<img src="{lien}" class="{"active" if n==0 else ""}">' for n,lien in enumerate(liens)])
    return f'''<div class="diaporama">{photos}<div class="diaporama-texte"><h1>Mon UOB</h1><p>Tout ton campus, dans ta poche.</p></div></div><script>let i=0;const p=document.querySelectorAll('.diaporama img');setInterval(()=>{{p[i].classList.remove('active');i=(i+1)%p.length;p[i].classList.add('active')}},3500);</script>'''
def entete(titre,photo): return f'<div class="entete" style="background-image:url({PHOTOS[photo]})"><h1>{titre}</h1></div>'
@app.route("/manifest.json")
def manifest(): return jsonify({"name":"Mon UOB","short_name":"Mon UOB","start_url":"/","display":"standalone","background_color":"#ffffff","theme_color":"#8b4513","icons":[{"src":"https://placehold.co/192x192/8b4513/white/png?text=Mon+UOB","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"https://placehold.co/512x512/8b4513/white/png?text=Mon+UOB","sizes":"512x512","type":"image/png","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw(): return Response("self.addEventListener('install',function(e){self.skipWaiting()});self.addEventListener('fetch',function(e){e.respondWith(fetch(e.request))});", mimetype="application/javascript")
def utilisateur_connecte():
    if not session.get("user_id"): return None
    conn=base(); u=conn.execute("SELECT * FROM utilisateurs WHERE id=?", (session["user_id"],)).fetchone(); conn.close(); return udef init_base():
    conn = base()
    for sql in [
    "CREATE TABLE IF NOT EXISTS utilisateurs (id SERIAL PRIMARY KEY, nom TEXT, numero_etudiant TEXT UNIQUE, whatsapp TEXT, mot_de_passe TEXT, date_inscription TEXT)",
    "CREATE TABLE IF NOT EXISTS annonces (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, photo TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, categorie TEXT DEFAULT 'Autre', type_offre TEXT DEFAULT 'Vente', echange TEXT DEFAULT '', verifie INTEGER DEFAULT 0, signalements INTEGER DEFAULT 0, vues INTEGER DEFAULT 0, user_id INTEGER, date_expiration TEXT, epingle_jusqua TEXT, demande_epingle INTEGER DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, annonce_id INTEGER, fichier TEXT)",
    "CREATE TABLE IF NOT EXISTS demandes (id SERIAL PRIMARY KEY, titre TEXT, budget TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS perdus (id SERIAL PRIMARY KEY, objet TEXT, lieu TEXT, type_objet TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS trajets (id SERIAL PRIMARY KEY, depart TEXT, arrivee TEXT, heure TEXT, prix TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, whatsapp TEXT, note INTEGER)",
    "CREATE TABLE IF NOT EXISTS notifications (id SERIAL PRIMARY KEY, user_id INTEGER, message TEXT, lu INTEGER DEFAULT 0, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS alertes (id SERIAL PRIMARY KEY, user_id INTEGER, mot_cle TEXT)",
    "CREATE TABLE IF NOT EXISTS commentaires (id SERIAL PRIMARY KEY, annonce_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS pubs (id SERIAL PRIMARY KEY, titre TEXT, texte TEXT, whatsapp TEXT)",
    "CREATE TABLE IF NOT EXISTS resets (id SERIAL PRIMARY KEY, numero_etudiant TEXT, code TEXT, date_demande TEXT)",
    "CREATE TABLE IF NOT EXISTS cours (id SERIAL PRIMARY KEY, titre TEXT, matiere TEXT, filiere TEXT, niveau TEXT, type_doc TEXT, fichier TEXT, lien TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, telechargements INTEGER DEFAULT 0, faculte TEXT DEFAULT '', departement TEXT DEFAULT '', parcours TEXT DEFAULT '', semestre TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS impressions (id SERIAL PRIMARY KEY, quartier TEXT, prix_page TEXT, couleur TEXT, details TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS menus_cnou (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, moment TEXT, date_menu TEXT, photo TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS infos (id SERIAL PRIMARY KEY, titre TEXT, categorie TEXT, texte TEXT, date_limite TEXT, lien TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS logements (id SERIAL PRIMARY KEY, titre TEXT, type_logement TEXT, prix INTEGER, quartier TEXT, description TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS jobs (id SERIAL PRIMARY KEY, titre TEXT, type_job TEXT, description TEXT, remuneration TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS lieux (id SERIAL PRIMARY KEY, nom TEXT, type_lieu TEXT, description TEXT, latitude DOUBLE PRECISION, longitude DOUBLE PRECISION, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, photo TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS posts (id SERIAL PRIMARY KEY, texte TEXT, categorie TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS post_likes (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, UNIQUE(post_id,user_id))",
    "CREATE TABLE IF NOT EXISTS post_commentaires (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS services (id SERIAL PRIMARY KEY, titre TEXT, type_service TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS urgences (id SERIAL PRIMARY KEY, nom TEXT, numero TEXT, description TEXT)"]:
        conn.execute(sql)
    if not conn.execute("SELECT id FROM urgences").fetchone():
        for nom,numero,desc in [("Police secours","177","À vérifier localement"),("Pompiers","18","À vérifier localement"),("SAMU / Ambulance","1300","À vérifier localement")]:
            conn.execute("INSERT INTO urgences (nom,numero,description) VALUES (?,?,?)", (nom,numero,desc))
    if not conn.execute("SELECT id FROM infos WHERE titre=?", ("Chambres CNOU 2026-2027 : dépôt des dossiers",)).fetchone():
        conn.execute("INSERT INTO infos (titre,categorie,texte,date_limite,lien,date_depot) VALUES (?,?,?,?,?,?)", ("Chambres CNOU 2026-2027 : dépôt des dossiers", "Logement", "Dépôt du 4 au 15 janvier 2027 au CNOU, campus UOB. Dossier : demande manuscrite au DG-CNOU, copie carte d'étudiant ou reçu d'inscription, certificat de scolarité, 2 photos d'identité, attestation de bourse si boursier, enveloppe A4, copie acte de naissance, certificat médical 3 000 FCFA au centre médical UOB, frais de dossier 3 000 FCFA.", "2027-01-15", "", maintenant()))
    conn.commit(); conn.close()
init_base()
style = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Mon UOB</title><link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#ffffff"><link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}</script><style>*{box-sizing:border-box}body{background:#fff;color:#1c1e21;font-family:'Poppins',Arial,sans-serif;font-size:14px;text-align:center;margin:0;padding:10px 10px 80px}h1{font-size:22px}h2{font-size:17px}h3{font-size:15px;margin:6px 0}a{background:#f0f2f5;color:#1c1e21;padding:7px 12px;margin:3px;text-decoration:none;font-size:13px;font-weight:600;border-radius:18px;display:inline-block}.annonce{background:#fff;border:1px solid #e4e6eb;border-radius:12px;padding:12px;margin:10px auto;max-width:620px;text-align:left;box-shadow:0 1px 3px rgba(0,0,0,.08)}.annonce img{max-width:100%;border-radius:8px}.pub{background:#fdf3e7;border:1px solid #e8d5c0;border-radius:12px;padding:12px;margin:10px auto;max-width:900px;text-align:left}input,select,textarea{background:#fff;color:#1c1e21;border:1px solid #ccd0d5;padding:9px 13px;border-radius:20px;margin:3px;font-family:inherit;font-size:14px;max-width:95%}textarea{border-radius:14px;width:95%}button{background:#8b4513;color:#fff;border:0;padding:9px 18px;border-radius:20px;cursor:pointer;font-family:inherit;font-weight:700}.barre{max-width:900px;margin:0 auto;display:flex;justify-content:space-between;align-items:center}.logo{font-size:24px;font-weight:800;text-align:left;line-height:1}.logo span{color:#8b4513}.logo small{display:block;font-size:15px;letter-spacing:3px}.burger{background:none;border:0;font-size:26px;cursor:pointer;color:#1c1e21}.installer{background:#8b4513;color:#fff;border:0;padding:10px 20px;border-radius:20px;font-weight:700;margin:10px auto 0;display:block}.fond{display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:98}.fond.ouvert{display:block}.tiroir{display:none;position:fixed;top:0;right:0;width:75%;max-width:320px;height:100%;background:#fff;z-index:99;padding:16px;text-align:left;overflow:auto}.tiroir.ouvert{display:block}.tiroir a{display:block;background:none;border-radius:0;padding:12px 5px;font-size:15px;border-bottom:1px solid #e4e6eb}.recherche{max-width:900px;margin:10px auto;background:#f0f2f5;border-radius:24px;padding:4px 4px 4px 14px;display:flex;align-items:center}.recherche input{flex:1;background:none;border:0;outline:none}.recherche button{background:none;border:0;padding:5px 8px;display:flex}.chips{max-width:900px;margin:0 auto;display:flex;gap:6px;overflow-x:auto;padding:4px 0;scrollbar-width:none;white-space:nowrap}.chips::-webkit-scrollbar{display:none}.chip.actif{background:#8b4513;color:#fff}.grille{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:900px;margin:10px auto;text-align:left}.produit{background:#fff;border:1px solid #e4e6eb;border-radius:10px;overflow:hidden;padding:0;margin:0}.produit img{width:100%;height:135px;object-fit:cover;display:block}.produit .sansphoto{height:135px;display:flex;align-items:center;justify-content:center;font-size:45px;background:#f0f2f5}.produit .infos{padding:8px}.produit .prix{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .titre{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .lieu{color:#65676b;font-size:12px}.bas{position:fixed;left:0;right:0;bottom:0;background:#fff;display:flex;justify-content:space-around;padding:6px 0;z-index:97;border-top:1px solid #e4e6eb}.bas a{background:none;margin:0;padding:3px;font-size:11px}.bas .plus{background:#8b4513;color:#fff;width:44px;height:44px;border-radius:50%;font-size:28px;line-height:44px;padding:0}.entete{height:160px;max-width:900px;margin:0 auto 14px;border-radius:14px;background-size:cover;background-position:center;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:inset 0 0 0 1000px rgba(0,0,0,.45);padding:12px}.slogan{color:#65676b;font-size:13px}.diaporama{position:relative;height:180px;max-width:900px;margin:10px auto 0;overflow:hidden;border-radius:14px}.diaporama img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity 1s}.diaporama img.active{opacity:1}.diaporama-texte{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#fff;background:rgba(0,0,0,.35);padding:12px}#carte{height:340px;max-width:900px;margin:10px auto;border-radius:14px;z-index:1}.urgence{background:#c0392b;color:#fff;font-size:16px;padding:12px 20px}</style></head><body>"""
PHOTOS = {"accueil1":"https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=1200&q=80","accueil2":"https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=1200&q=80","accueil3":"https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=1200&q=80","accueil4":"https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&w=1200&q=80","marche.jpg":"https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1200&q=80","cours.jpg":"https://images.unsplash.com/photo-1481627834876-b7833e8f5570?auto=format&fit=crop&w=1200&q=80","resto.jpg":"https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1200&q=80","perdus.jpg":"https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=1200&q=80","covoiturage.jpg":"https://images.unsplash.com/photo-1449965408869-eaa3f722e40d?auto=format&fit=crop&w=1200&q=80","logement.jpg":"https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1200&q=80","jobs.jpg":"https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=1200&q=80"}
def diaporama():
    liens=[PHOTOS[k] for k in ["accueil1","accueil2","accueil3","accueil4"]]
    photos="".join([f'<img src="{lien}" class="{"active" if n==0 else ""}">' for n,lien in enumerate(liens)])
    return f'''<div class="diaporama">{photos}<div class="diaporama-texte"><h1>Mon UOB</h1><p>Tout ton campus, dans ta poche.</p></div></div><script>let i=0;const p=document.querySelectorAll('.diaporama img');setInterval(()=>{{p[i].classList.remove('active');i=(i+1)%p.length;p[i].classList.add('active')}},3500);</script>'''
def entete(titre,photo): return f'<div class="entete" style="background-image:url({PHOTOS[photo]})"><h1>{titre}</h1></div>'
@app.route("/manifest.json")
def manifest(): return jsonify({"name":"Mon UOB","short_name":"Mon UOB","start_url":"/","display":"standalone","background_color":"#ffffff","theme_color":"#8b4513","icons":[{"src":"https://placehold.co/192x192/8b4513/white/png?text=Mon+UOB","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"https://placehold.co/512x512/8b4513/white/png?text=Mon+UOB","sizes":"512x512","type":"image/png","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw(): return Response("self.addEventListener('install',function(e){self.skipWaiting()});self.addEventListener('fetch',function(e){e.respondWith(fetch(e.request))});", mimetype="application/javascript")
def utilisateur_connecte():
    if not session.get("user_id"): return None
    conn=base(); u=conn.execute("SELECT * FROM utilisateurs WHERE id=?", (session["user_id"],)).fetchone(); conn.close(); return udef init_base():
    conn = base()
    for sql in [
    "CREATE TABLE IF NOT EXISTS utilisateurs (id SERIAL PRIMARY KEY, nom TEXT, numero_etudiant TEXT UNIQUE, whatsapp TEXT, mot_de_passe TEXT, date_inscription TEXT)",
    "CREATE TABLE IF NOT EXISTS annonces (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, photo TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, categorie TEXT DEFAULT 'Autre', type_offre TEXT DEFAULT 'Vente', echange TEXT DEFAULT '', verifie INTEGER DEFAULT 0, signalements INTEGER DEFAULT 0, vues INTEGER DEFAULT 0, user_id INTEGER, date_expiration TEXT, epingle_jusqua TEXT, demande_epingle INTEGER DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS photos (id SERIAL PRIMARY KEY, annonce_id INTEGER, fichier TEXT)",
    "CREATE TABLE IF NOT EXISTS demandes (id SERIAL PRIMARY KEY, titre TEXT, budget TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS perdus (id SERIAL PRIMARY KEY, objet TEXT, lieu TEXT, type_objet TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS trajets (id SERIAL PRIMARY KEY, depart TEXT, arrivee TEXT, heure TEXT, prix TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, whatsapp TEXT, note INTEGER)",
    "CREATE TABLE IF NOT EXISTS notifications (id SERIAL PRIMARY KEY, user_id INTEGER, message TEXT, lu INTEGER DEFAULT 0, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS alertes (id SERIAL PRIMARY KEY, user_id INTEGER, mot_cle TEXT)",
    "CREATE TABLE IF NOT EXISTS commentaires (id SERIAL PRIMARY KEY, annonce_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS pubs (id SERIAL PRIMARY KEY, titre TEXT, texte TEXT, whatsapp TEXT)",
    "CREATE TABLE IF NOT EXISTS resets (id SERIAL PRIMARY KEY, numero_etudiant TEXT, code TEXT, date_demande TEXT)",
    "CREATE TABLE IF NOT EXISTS cours (id SERIAL PRIMARY KEY, titre TEXT, matiere TEXT, filiere TEXT, niveau TEXT, type_doc TEXT, fichier TEXT, lien TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, telechargements INTEGER DEFAULT 0, faculte TEXT DEFAULT '', departement TEXT DEFAULT '', parcours TEXT DEFAULT '', semestre TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS impressions (id SERIAL PRIMARY KEY, quartier TEXT, prix_page TEXT, couleur TEXT, details TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS menus_cnou (id SERIAL PRIMARY KEY, titre TEXT, description TEXT, prix TEXT, moment TEXT, date_menu TEXT, photo TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS infos (id SERIAL PRIMARY KEY, titre TEXT, categorie TEXT, texte TEXT, date_limite TEXT, lien TEXT, date_depot TEXT)",
    "CREATE TABLE IF NOT EXISTS logements (id SERIAL PRIMARY KEY, titre TEXT, type_logement TEXT, prix INTEGER, quartier TEXT, description TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS jobs (id SERIAL PRIMARY KEY, titre TEXT, type_job TEXT, description TEXT, remuneration TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS lieux (id SERIAL PRIMARY KEY, nom TEXT, type_lieu TEXT, description TEXT, latitude DOUBLE PRECISION, longitude DOUBLE PRECISION, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, photo TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS posts (id SERIAL PRIMARY KEY, texte TEXT, categorie TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS post_likes (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, UNIQUE(post_id,user_id))",
    "CREATE TABLE IF NOT EXISTS post_commentaires (id SERIAL PRIMARY KEY, post_id INTEGER, user_id INTEGER, nom TEXT, texte TEXT, date_envoi TEXT)",
    "CREATE TABLE IF NOT EXISTS services (id SERIAL PRIMARY KEY, titre TEXT, type_service TEXT, description TEXT, prix TEXT, quartier TEXT, whatsapp TEXT, statut TEXT DEFAULT 'en_attente', date_depot TEXT, user_id INTEGER, nom TEXT)",
    "CREATE TABLE IF NOT EXISTS urgences (id SERIAL PRIMARY KEY, nom TEXT, numero TEXT, description TEXT)"]:
        conn.execute(sql)
    if not conn.execute("SELECT id FROM urgences").fetchone():
        for nom,numero,desc in [("Police secours","177","À vérifier localement"),("Pompiers","18","À vérifier localement"),("SAMU / Ambulance","1300","À vérifier localement")]:
            conn.execute("INSERT INTO urgences (nom,numero,description) VALUES (?,?,?)", (nom,numero,desc))
    if not conn.execute("SELECT id FROM infos WHERE titre=?", ("Chambres CNOU 2026-2027 : dépôt des dossiers",)).fetchone():
        conn.execute("INSERT INTO infos (titre,categorie,texte,date_limite,lien,date_depot) VALUES (?,?,?,?,?,?)", ("Chambres CNOU 2026-2027 : dépôt des dossiers", "Logement", "Dépôt du 4 au 15 janvier 2027 au CNOU, campus UOB. Dossier : demande manuscrite au DG-CNOU, copie carte d'étudiant ou reçu d'inscription, certificat de scolarité, 2 photos d'identité, attestation de bourse si boursier, enveloppe A4, copie acte de naissance, certificat médical 3 000 FCFA au centre médical UOB, frais de dossier 3 000 FCFA.", "2027-01-15", "", maintenant()))
    conn.commit(); conn.close()
init_base()
style = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Mon UOB</title><link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap" rel="stylesheet"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#ffffff"><link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js')}</script><style>*{box-sizing:border-box}body{background:#fff;color:#1c1e21;font-family:'Poppins',Arial,sans-serif;font-size:14px;text-align:center;margin:0;padding:10px 10px 80px}h1{font-size:22px}h2{font-size:17px}h3{font-size:15px;margin:6px 0}a{background:#f0f2f5;color:#1c1e21;padding:7px 12px;margin:3px;text-decoration:none;font-size:13px;font-weight:600;border-radius:18px;display:inline-block}.annonce{background:#fff;border:1px solid #e4e6eb;border-radius:12px;padding:12px;margin:10px auto;max-width:620px;text-align:left;box-shadow:0 1px 3px rgba(0,0,0,.08)}.annonce img{max-width:100%;border-radius:8px}.pub{background:#fdf3e7;border:1px solid #e8d5c0;border-radius:12px;padding:12px;margin:10px auto;max-width:900px;text-align:left}input,select,textarea{background:#fff;color:#1c1e21;border:1px solid #ccd0d5;padding:9px 13px;border-radius:20px;margin:3px;font-family:inherit;font-size:14px;max-width:95%}textarea{border-radius:14px;width:95%}button{background:#8b4513;color:#fff;border:0;padding:9px 18px;border-radius:20px;cursor:pointer;font-family:inherit;font-weight:700}.barre{max-width:900px;margin:0 auto;display:flex;justify-content:space-between;align-items:center}.logo{font-size:24px;font-weight:800;text-align:left;line-height:1}.logo span{color:#8b4513}.logo small{display:block;font-size:15px;letter-spacing:3px}.burger{background:none;border:0;font-size:26px;cursor:pointer;color:#1c1e21}.installer{background:#8b4513;color:#fff;border:0;padding:10px 20px;border-radius:20px;font-weight:700;margin:10px auto 0;display:block}.fond{display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:98}.fond.ouvert{display:block}.tiroir{display:none;position:fixed;top:0;right:0;width:75%;max-width:320px;height:100%;background:#fff;z-index:99;padding:16px;text-align:left;overflow:auto}.tiroir.ouvert{display:block}.tiroir a{display:block;background:none;border-radius:0;padding:12px 5px;font-size:15px;border-bottom:1px solid #e4e6eb}.recherche{max-width:900px;margin:10px auto;background:#f0f2f5;border-radius:24px;padding:4px 4px 4px 14px;display:flex;align-items:center}.recherche input{flex:1;background:none;border:0;outline:none}.recherche button{background:none;border:0;padding:5px 8px;display:flex}.chips{max-width:900px;margin:0 auto;display:flex;gap:6px;overflow-x:auto;padding:4px 0;scrollbar-width:none;white-space:nowrap}.chips::-webkit-scrollbar{display:none}.chip.actif{background:#8b4513;color:#fff}.grille{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:900px;margin:10px auto;text-align:left}.produit{background:#fff;border:1px solid #e4e6eb;border-radius:10px;overflow:hidden;padding:0;margin:0}.produit img{width:100%;height:135px;object-fit:cover;display:block}.produit .sansphoto{height:135px;display:flex;align-items:center;justify-content:center;font-size:45px;background:#f0f2f5}.produit .infos{padding:8px}.produit .prix{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .titre{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.produit .lieu{color:#65676b;font-size:12px}.bas{position:fixed;left:0;right:0;bottom:0;background:#fff;display:flex;justify-content:space-around;padding:6px 0;z-index:97;border-top:1px solid #e4e6eb}.bas a{background:none;margin:0;padding:3px;font-size:11px}.bas .plus{background:#8b4513;color:#fff;width:44px;height:44px;border-radius:50%;font-size:28px;line-height:44px;padding:0}.entete{height:160px;max-width:900px;margin:0 auto 14px;border-radius:14px;background-size:cover;background-position:center;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:inset 0 0 0 1000px rgba(0,0,0,.45);padding:12px}.slogan{color:#65676b;font-size:13px}.diaporama{position:relative;height:180px;max-width:900px;margin:10px auto 0;overflow:hidden;border-radius:14px}.diaporama img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity 1s}.diaporama img.active{opacity:1}.diaporama-texte{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#fff;background:rgba(0,0,0,.35);padding:12px}#carte{height:340px;max-width:900px;margin:10px auto;border-radius:14px;z-index:1}.urgence{background:#c0392b;color:#fff;font-size:16px;padding:12px 20px}</style></head><body>"""
PHOTOS = {"accueil1":"https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=1200&q=80","accueil2":"https://images.unsplash.com/photo-1529156069898-49953e39b3ac?auto=format&fit=crop&w=1200&q=80","accueil3":"https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=1200&q=80","accueil4":"https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&w=1200&q=80","marche.jpg":"https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1200&q=80","cours.jpg":"https://images.unsplash.com/photo-1481627834876-b7833e8f5570?auto=format&fit=crop&w=1200&q=80","resto.jpg":"https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1200&q=80","perdus.jpg":"https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=1200&q=80","covoiturage.jpg":"https://images.unsplash.com/photo-1449965408869-eaa3f722e40d?auto=format&fit=crop&w=1200&q=80","logement.jpg":"https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1200&q=80","jobs.jpg":"https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=1200&q=80"}
def diaporama():
    liens=[PHOTOS[k] for k in ["accueil1","accueil2","accueil3","accueil4"]]
    photos="".join([f'<img src="{lien}" class="{"active" if n==0 else ""}">' for n,lien in enumerate(liens)])
    return f'''<div class="diaporama">{photos}<div class="diaporama-texte"><h1>Mon UOB</h1><p>Tout ton campus, dans ta poche.</p></div></div><script>let i=0;const p=document.querySelectorAll('.diaporama img');setInterval(()=>{{p[i].classList.remove('active');i=(i+1)%p.length;p[i].classList.add('active')}},3500);</script>'''
def entete(titre,photo): return f'<div class="entete" style="background-image:url({PHOTOS[photo]})"><h1>{titre}</h1></div>'
@app.route("/manifest.json")
def manifest(): return jsonify({"name":"Mon UOB","short_name":"Mon UOB","start_url":"/","display":"standalone","background_color":"#ffffff","theme_color":"#8b4513","icons":[{"src":"https://placehold.co/192x192/8b4513/white/png?text=Mon+UOB","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"https://placehold.co/512x512/8b4513/white/png?text=Mon+UOB","sizes":"512x512","type":"image/png","purpose":"any maskable"}]})
@app.route("/sw.js")
def sw(): return Response("self.addEventListener('install',function(e){self.skipWaiting()});self.addEventListener('fetch',function(e){e.respondWith(fetch(e.request))});", mimetype="application/javascript")
def utilisateur_connecte():
    if not session.get("user_id"): return None
    conn=base(); u=conn.execute("SELECT * FROM utilisateurs WHERE id=?", (session["user_id"],)).fetchone(); conn.close(); return udef menu():
    u=utilisateur_connecte(); liens='<a href="/">🏠 Accueil</a><a href="/fil">💬 Fil du campus</a><a href="/services">🛎️ Services campus</a><a href="/infos">📢 Infos officielles</a><a href="/departements">🎓 Départements</a><a href="/campus">🗺️ Campus</a><a href="/urgence">🚨 Urgence</a><a href="/logement">🏠 Logement</a><a href="/jobs">💼 Petits boulots</a><a href="/publier">➕ Publier une annonce</a><a href="/cours">📚 Cours</a><a href="/impression">🖨️ Impression</a><a href="/je-cherche">🔎 Je cherche</a><a href="/resto-cnou">🍽️ Resto CNOU</a><a href="/perdus">🎒 Perdus/Trouvés</a><a href="/covoiturage">🚗 Covoiturage</a><a href="/favoris">❤️ Favoris</a>'
    if u: liens+=f'<a href="/mes-annonces">📦 Mes annonces</a><a href="/notifications">📩 Notifications</a><a href="/alertes">🔔 Alertes</a><a href="/deconnexion">🚪 Déconnexion ({e(u["nom"])})</a>'
    else: liens+='<a href="/connexion">🔑 Connexion</a><a href="/inscription">📝 Inscription</a>'
       logo='<svg width="42" height="42" viewBox="0 0 100 100"><rect width="100" height="100" rx="22" fill="#1a7a4a"/><path d="M25 22 V58 Q25 78 50 78 Q75 78 75 58 V22 H62 V58 Q62 66 50 66 Q38 66 38 58 V22 Z" fill="#fff"/><circle cx="50" cy="34" r="7" fill="#f7c948"/></svg>'
    return f'''<div class="barre"><div style="display:flex;align-items:center;gap:9px">{logo}<div class="logo"><span>Mon</span><small>UOB</small></div></div><button class="burger" onclick="ouvreMenu()">☰</button></div><button class="installer" id="btn-installer" style="display:none" onclick="installerApp()">📲 Installer Mon UOB</button><div class="fond" id="fond" onclick="fermeMenu()"></div><div class="tiroir" id="tiroir"><button class="burger" onclick="fermeMenu()">✕</button>{liens}</div><div class="bas"><a href="/">🏠<br>Accueil</a><a href="/fil">💬<br>Fil</a><a class="plus" href="/publier">+</a><a href="/cours">📚<br>Cours</a><a href="/notifications">📩<br>Alertes</a></div><script>function ouvreMenu(){{document.getElementById('tiroir').classList.add('ouvert');document.getElementById('fond').classList.add('ouvert')}}function fermeMenu(){{document.getElementById('tiroir').classList.remove('ouvert');document.getElementById('fond').classList.remove('ouvert')}}let inviteInstall=null;window.addEventListener('beforeinstallprompt',function(ev){{ev.preventDefault();inviteInstall=ev;document.getElementById('btn-installer').style.display='block'}});function installerApp(){{if(inviteInstall){{inviteInstall.prompt()}}}}</script>'''
def notifier(user_id,message):
    if not user_id: return
    conn=base(); conn.execute("INSERT INTO notifications (user_id,message,date_envoi) VALUES (?,?,?)", (user_id,message,maintenant())); conn.commit(); conn.close()
def expirer_annonces():
    conn=base(); conn.execute("UPDATE annonces SET statut='expiree' WHERE statut='validee' AND date_expiration IS NOT NULL AND date_expiration<?", (datetime.now().isoformat(),)); conn.commit(); conn.close()
def est_epinglee(a): return a["epingle_jusqua"] and a["epingle_jusqua"]>datetime.now().isoformat()
def photos_annonce(a):
    conn=base(); p=conn.execute("SELECT fichier FROM photos WHERE annonce_id=?", (a["id"],)).fetchall(); conn.close()
    f=[x["fichier"] for x in p] or ([a["photo"]] if a["photo"] else [])
    return "".join([f'<img src="{e(url_photo(x))}" width="200">' for x in f])
def carte_annonce(a):
    conn=base(); p=conn.execute("SELECT fichier FROM photos WHERE annonce_id=?", (a["id"],)).fetchone(); conn.close()
    fichier=p["fichier"] if p else a["photo"]
    image=f'<img src="{e(url_photo(fichier))}">' if fichier else '<div class="sansphoto">🛍️</div>'
    return f'<a class="produit" href="/annonce/{a["id"]}">{image}<div class="infos"><div class="prix">{e(a["prix"])} FCFA{" 📌" if est_epinglee(a) else ""}</div><div class="titre">{e(a["titre"])}</div><div class="lieu">📍 {e(a["quartier"] or "UOB")}</div></div></a>'
def afficher(a,admin=False,mienne=False):
    html=f'<div class="annonce">{photos_annonce(a)}<h3>{e(a["titre"])}{" 📌" if est_epinglee(a) else ""}</h3><p>{e(a["categorie"])} | {e(a["type_offre"])} | 👁 {a["vues"]}</p><p>{e(a["description"])}</p><p><b>{e(a["prix"])} FCFA</b> - {e(a["quartier"])}</p>'
    if admin: html+=f'<p>N° {a["id"]} | {e(a["statut"])} | {e(a["whatsapp"])}</p><a href="/admin/annonces/valider/{a["id"]}">✅ Valider</a><a href="/admin/annonces/rejeter/{a["id"]}">❌ Rejeter</a><a href="/admin/epingler/{a["id"]}">📌 Épingler</a><a href="/admin/annonces/supprimer/{a["id"]}">🗑 Supprimer</a>'
    elif mienne:
        html+=f'<p>Statut : {e(a["statut"])}</p><a href="/modifier/{a["id"]}">✏️ Modifier</a><a href="/supprimer/{a["id"]}">🗑 Supprimer</a>'
        if a["statut"]=="expiree": html+=f'<a href="/republier/{a["id"]}">🔄 Republier</a>'
    else: html+=f'<a href="/annonce/{a["id"]}">Voir</a><a href="/favori/{a["id"]}">❤️</a><a href="/signaler/{a["id"]}">🚨</a>'
    return html+"</div>"@app.route("/services", methods=["GET","POST"])
def services():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO services (titre,type_service,description,prix,quartier,whatsapp,date_depot,user_id,nom) VALUES (?,?,?,?,?,?,?,?,?)", (request.form["titre"],request.form.get("type_service","Autre"),request.form.get("description",""),request.form.get("prix",""),request.form.get("quartier",""),request.form["whatsapp"],maintenant(),u["id"],u["nom"])); conn.commit(); conn.close()
        return style+menu()+"<h1>✅ Service reçu !</h1><p>Il apparaîtra après validation.</p><a href='/services'>Retour aux services</a>"
    typ=request.args.get("type_service",""); q=request.args.get("q",""); conn=base()
    req="SELECT * FROM services WHERE statut='validee'"; par=[]
    if typ: req+=" AND type_service=?"; par.append(typ)
    if q: req+=" AND (titre ILIKE ? OR quartier ILIKE ?)"; par+=["%"+q+"%","%"+q+"%"]
    liste=conn.execute(req+" ORDER BY id DESC", par).fetchall(); conn.close()
    html=style+menu()+"<h1>🛎️ Services campus</h1><p class='slogan'>Lessive, livraison, coiffure, réparation... par les étudiants, pour les étudiants.</p>"
    html+=f'<form><p><input name="q" placeholder="Chercher un service, un quartier..." value="{e(q)}"><button>Chercher</button></p></form>'
    html+='<div class="chips"><a class="chip" href="/services">Tout</a>'+"".join([f'<a class="chip" href="/services?type_service={t}">{t}</a>' for t in TYPES_SERVICE])+'</div>'
    html+='<h2>Proposer ton service</h2><form method="post"><p><input name="titre" placeholder="Ex : Lessive rapide, retour le soir même" required></p><p><select name="type_service">'+"".join([f"<option>{t}</option>" for t in TYPES_SERVICE])+'</select></p><p><input name="description" placeholder="Détails, horaires, délais..."></p><p><input name="prix" placeholder="Prix, ex : 1 000 FCFA le kilo"><input name="quartier" placeholder="Quartier / campus"></p><p><input name="whatsapp" placeholder="WhatsApp" required></p><p><button>Publier mon service</button></p></form>'
    if not liste: html+="<p>Aucun service validé pour le moment. Sois le premier à proposer le tien !</p>"
    for s in liste: html+=f'<div class="annonce"><h3>{e(s["type_service"])}</h3><h3>{e(s["titre"])}</h3><p>par {e(s["nom"])} | 📍 {e(s["quartier"])}</p><p>{e(s["description"])}</p><p><b>{e(s["prix"])}</b></p><a href="https://wa.me/{e(s["whatsapp"])}">💬 Commander sur WhatsApp</a></div>'
    return html
@app.route("/fil", methods=["GET","POST"])
def fil():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        texte=request.form.get("texte","").strip()
        if not texte: return redirect("/fil")
        conn=base(); conn.execute("INSERT INTO posts (texte,categorie,date_depot,user_id,nom) VALUES (?,?,?,?,?)", (texte[:500],request.form.get("categorie",CATEGORIES_FIL[0]),maintenant(),u["id"],u["nom"])); conn.commit(); conn.close()
        return style+menu()+"<h1>✅ Post reçu !</h1><p>Il apparaîtra après validation.</p><a href='/fil'>Retour au Fil</a>"
    cat=request.args.get("categorie",""); conn=base()
    liste=conn.execute("SELECT * FROM posts WHERE statut='validee' AND categorie=? ORDER BY id DESC", (cat,)).fetchall() if cat else conn.execute("SELECT * FROM posts WHERE statut='validee' ORDER BY id DESC").fetchall()
    html=style+menu()+"<h1>💬 Fil du campus</h1><p class='slogan'>Questions, infos, entraide et vie du campus.</p>"
    html+='<div class="chips"><a class="chip" href="/fil">Tout</a>'+"".join([f'<a class="chip" href="/fil?categorie={c}">{c}</a>' for c in CATEGORIES_FIL])+'</div>'
    if u: html+='<div class="annonce"><form method="post"><p><select name="categorie">'+"".join([f"<option>{c}</option>" for c in CATEGORIES_FIL])+'</select></p><p><textarea name="texte" rows="3" maxlength="500" placeholder="Quoi de neuf sur le campus ?" required></textarea></p><p><button>Publier sur le Fil</button></p></form></div>'
    else: html+='<p><a href="/connexion">🔑 Connecte-toi pour poster</a></p>'
    if not liste: html+="<p>Aucun post pour le moment. Sois le premier !</p>"
    for p in liste:
        likes=conn.execute("SELECT COUNT(*) as n FROM post_likes WHERE post_id=?", (p["id"],)).fetchone()["n"]
        coms=conn.execute("SELECT * FROM post_commentaires WHERE post_id=? ORDER BY id", (p["id"],)).fetchall()
        html+=f'<div class="annonce"><p><b>{e(p["nom"])}</b> · {e(p["categorie"])} · {e(p["date_depot"])}</p><p>{e(p["texte"])}</p><p><a href="/fil/like/{p["id"]}">❤️ {likes}</a></p>'
        for c in coms: html+=f'<p>💬 <b>{e(c["nom"])}</b> : {e(c["texte"])}</p>'
        if u: html+=f'<form method="post" action="/fil/commenter/{p["id"]}"><p><input name="texte" placeholder="Ton commentaire..." maxlength="300" required><button>Envoyer</button></p></form>'
        html+="</div>"
    conn.close(); return html
@app.route("/fil/like/<int:id>")
def fil_like(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); deja=conn.execute("SELECT id FROM post_likes WHERE post_id=? AND user_id=?", (id,u["id"])).fetchone()
    if deja: conn.execute("DELETE FROM post_likes WHERE post_id=? AND user_id=?", (id,u["id"]))
    else: conn.execute("INSERT INTO post_likes (post_id,user_id) VALUES (?,?)", (id,u["id"]))
    conn.commit(); conn.close(); return redirect("/fil")
@app.route("/fil/commenter/<int:id>", methods=["POST"])
def fil_commenter(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    texte=request.form.get("texte","").strip()
    if texte:
        conn=base(); conn.execute("INSERT INTO post_commentaires (post_id,user_id,nom,texte,date_envoi) VALUES (?,?,?,?,?)", (id,u["id"],u["nom"],texte[:300],maintenant())); conn.commit(); conn.close()
    return redirect("/fil")
@app.route("/campus", methods=["GET","POST"])
def campus():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        try: lat=float(request.form["latitude"]); lng=float(request.form["longitude"])
        except: return style+menu()+"<h1>❌ Position GPS non captée</h1><a href='/campus'>Retour</a>"
        photo=request.files.get("photo"); nom_photo=""
        if photo and photo.filename and photo.filename.rsplit(".",1)[-1].lower() in ["jpg","jpeg","png","webp"]:
            try: nom_photo=envoyer_cloudinary(photo)
            except Exception: nom_photo=""
        conn=base(); conn.execute("INSERT INTO lieux (nom,type_lieu,description,latitude,longitude,date_depot,user_id,photo) VALUES (?,?,?,?,?,?,?,?)", (request.form["nom"],request.form.get("type_lieu","Autre"),request.form.get("description",""),lat,lng,maintenant(),u["id"],nom_photo)); conn.commit(); conn.close()
        return style+menu()+"<h1>✅ Lieu reçu !</h1><a href='/campus'>Retour à la carte</a>"
    q=request.args.get("q",""); typ=request.args.get("type_lieu",""); req="SELECT * FROM lieux WHERE statut='validee'"; par=[]
    if q: req+=" AND nom ILIKE ?"; par.append("%"+q+"%")
    if typ: req+=" AND type_lieu=?"; par.append(typ)
    conn=base(); lieux=conn.execute(req+" ORDER BY type_lieu, nom", par).fetchall(); conn.close()
    marqueurs="".join([f"L.marker([{l['latitude']},{l['longitude']}]).addTo(carte).bindPopup({jsonify(str(e(l['nom']))).get_data(as_text=True)});" for l in lieux])
    html=style+menu()+"<h1>🗺️ Campus UOB</h1><p class='slogan'>Amphis et bâtiments localisés par les étudiants.</p>"
    html+='<div id="carte"></div><script>var carte=L.map("carte").setView([0.4207,9.4453],16);L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:"© OpenStreetMap"}).addTo(carte);'+marqueurs+'</script>'
    html+=f'<form><p><input name="q" placeholder="Chercher un amphi..." value="{e(q)}"><button>Chercher</button></p></form>'
    html+='<div class="chips"><a class="chip" href="/campus">Tout</a>'+"".join([f'<a class="chip" href="/campus?type_lieu={t}">{t}</a>' for t in TYPES_LIEU])+'</div>'
    for l in lieux: html+=f'<div class="annonce">{"<img src="+str(e(url_photo(l["photo"])))+">" if l["photo"] else ""}<h3>📍 {e(l["nom"])}</h3><p>{e(l["type_lieu"])}</p><p>{e(l["description"])}</p><a href="https://www.google.com/maps/dir/?api=1&destination={l["latitude"]},{l["longitude"]}" target="_blank">🧭 Itinéraire</a></div>'
    html+='<h2>➕ Ajouter un lieu</h2><form method="post" enctype="multipart/form-data"><p><input name="nom" placeholder="Nom exact" required></p><p><select name="type_lieu">'+"".join([f"<option>{t}</option>" for t in TYPES_LIEU])+'</select></p><p><input name="description" placeholder="Repère"></p><p>📸 Photo : <input type="file" name="photo" accept="image/*"></p><input type="hidden" name="latitude" id="latitude"><input type="hidden" name="longitude" id="longitude"><p><button type="button" onclick="capturer()">📍 Je suis devant ce lieu</button></p><p id="etat-gps">Position pas encore captée</p><p><button>Envoyer le lieu</button></p></form>'
    html+='''<script>function capturer(){var etat=document.getElementById('etat-gps');etat.textContent='Recherche du GPS...';navigator.geolocation.getCurrentPosition(function(pos){document.getElementById('latitude').value=pos.coords.latitude;document.getElementById('longitude').value=pos.coords.longitude;etat.textContent='✅ Position captée, précision '+Math.round(pos.coords.accuracy)+' m'},function(){etat.textContent='❌ GPS refusé, active la localisation'},{enableHighAccuracy:true,timeout:15000})}</script>'''
    return html@app.route("/urgence", methods=["GET","POST"])
def urgence():
    if request.method=="POST":
        if not session.get("admin"): return redirect("/admin")
        conn=base(); conn.execute("INSERT INTO urgences (nom,numero,description) VALUES (?,?,?)", (request.form["nom"],request.form["numero"],request.form.get("description",""))); conn.commit(); conn.close(); return redirect("/urgence")
    conn=base(); liste=conn.execute("SELECT * FROM urgences ORDER BY id").fetchall(); conn.close()
    html=style+menu()+"<h1>🚨 Urgence</h1>"
    for x in liste:
        num="".join([c for c in x["numero"] if c.isdigit() or c=="+"])
        html+=f'<div class="annonce"><h3>{e(x["nom"])}</h3><p>{e(x["description"])}</p><a class="urgence" href="tel:{e(num)}">📞 {e(x["numero"])}</a>'
        if session.get("admin"): html+=f'<a href="/urgence/supprimer/{x["id"]}">🗑</a>'
        html+="</div>"
    if session.get("admin"): html+='<form method="post"><p><input name="nom" required></p><p><input name="numero" required></p><p><input name="description"></p><p><button>Ajouter</button></p></form>'
    return html
@app.route("/urgence/supprimer/<int:id>")
def supprimer_urgence(id):
    if session.get("admin"): conn=base(); conn.execute("DELETE FROM urgences WHERE id=?", (id,)); conn.commit(); conn.close()
    return redirect("/urgence")
@app.route("/inscription", methods=["GET","POST"])
def inscription():
    if request.method=="POST":
        conn=base()
        if conn.execute("SELECT id FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone(): conn.close(); return style+menu()+"<h1>⚠️ Déjà inscrit</h1>"
        conn.execute("INSERT INTO utilisateurs (nom,numero_etudiant,whatsapp,mot_de_passe,date_inscription) VALUES (?,?,?,?,?)", (request.form["nom"],request.form["numero_etudiant"],request.form["whatsapp"],generate_password_hash(request.form["mot_de_passe"]),maintenant())); conn.commit(); conn.close(); return redirect("/connexion")
    return style+menu()+"<h1>📝 Inscription</h1>"+'<form method="post"><p><input name="nom" placeholder="Ton nom" required></p><p><input name="numero_etudiant" placeholder="Numéro étudiant" required></p><p><input name="whatsapp" placeholder="WhatsApp" required></p><p><input type="password" name="mot_de_passe" placeholder="Mot de passe" required></p><p><label><input type="checkbox" required> J\'accepte les règles</label></p><p><button>S\'inscrire</button></p></form>'
@app.route("/connexion", methods=["GET","POST"])
def connexion():
    if request.method=="POST":
        conn=base(); u=conn.execute("SELECT * FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone(); conn.close()
        if u and check_password_hash(u["mot_de_passe"], request.form["mot_de_passe"]): session["user_id"]=u["id"]; return redirect("/")
        return style+menu()+"<h1>❌ Incorrect</h1>"
    return style+menu()+"<h1>🔑 Connexion</h1>"+'<form method="post"><p><input name="numero_etudiant" required></p><p><input type="password" name="mot_de_passe" required></p><p><button>Se connecter</button></p></form><a href="/inscription">S\'inscrire</a> <a href="/mot-de-passe-oublie">Mot de passe oublié ?</a>'
@app.route("/mot-de-passe-oublie", methods=["GET","POST"])
def mot_de_passe_oublie():
    if request.method=="POST":
        conn=base(); u=conn.execute("SELECT id FROM utilisateurs WHERE numero_etudiant=?", (request.form["numero_etudiant"],)).fetchone()
        if u:
            code=str(random.randint(100000,999999)); conn.execute("DELETE FROM resets WHERE numero_etudiant=?", (request.form["numero_etudiant"],)); conn.execute("INSERT INTO resets (numero_etudiant,code,date_demande) VALUES (?,?,?)", (request.form["numero_etudiant"],code,maintenant())); conn.commit()
        conn.close(); return style+menu()+'<h1>📩 Demande envoyée</h1><a href="https://wa.me/24162864028">💬 WhatsApp admin</a><br><a href="/reinitialiser">J\'ai mon code</a>'
    return style+menu()+'<h1>🔑 Mot de passe oublié</h1><form method="post"><p><input name="numero_etudiant" required></p><p><button>Demander un code</button></p></form>'
@app.route("/reinitialiser", methods=["GET","POST"])
def reinitialiser():
    if request.method=="POST":
        conn=base(); r=conn.execute("SELECT id FROM resets WHERE numero_etudiant=? AND code=?", (request.form["numero_etudiant"],request.form["code"])).fetchone()
        if not r: conn.close(); return style+menu()+"<h1>❌ Code incorrect</h1>"
        conn.execute("UPDATE utilisateurs SET mot_de_passe=? WHERE numero_etudiant=?", (generate_password_hash(request.form["nouveau_mot_de_passe"]),request.form["numero_etudiant"])); conn.execute("DELETE FROM resets WHERE numero_etudiant=?", (request.form["numero_etudiant"],)); conn.commit(); conn.close(); return redirect("/connexion")
    return style+menu()+'<h1>🔑 Nouveau mot de passe</h1><form method="post"><p><input name="numero_etudiant" required></p><p><input name="code" required></p><p><input type="password" name="nouveau_mot_de_passe" required></p><p><button>Changer</button></p></form>'
@app.route("/deconnexion")
def deconnexion_user(): session.pop("user_id",None); return redirect("/")
@app.route("/notifications")
def notifications():
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); n=conn.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall(); conn.execute("UPDATE notifications SET lu=1 WHERE user_id=?", (u["id"],)); conn.commit(); conn.close()
    return style+menu()+"<h1>📩 Notifications</h1>"+("".join([f'<div class="annonce"><p>{e(x["message"])}</p><p>{e(x["date_envoi"])}</p></div>' for x in n]) or "<p>Aucune.</p>")
@app.route("/alertes", methods=["GET","POST"])
def alertes():
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    if request.method=="POST":
        conn=base(); conn.execute("INSERT INTO alertes (user_id,mot_cle) VALUES (?,?)", (u["id"],request.form["mot_cle"].lower())); conn.commit(); conn.close(); return redirect("/alertes")
    conn=base(); a=conn.execute("SELECT * FROM alertes WHERE user_id=?", (u["id"],)).fetchall(); conn.close()
    return style+menu()+"<h1>🔔 Alertes</h1>"+'<form method="post"><p><input name="mot_cle" required></p><p><button>Créer</button></p></form>'+"".join([f'<div class="annonce"><p>🔔 {e(x["mot_cle"])}</p><a href="/alertes/supprimer/{x["id"]}">🗑</a></div>' for x in a])
@app.route("/alertes/supprimer/<int:id>")
def supprimer_alerte(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); conn.execute("DELETE FROM alertes WHERE id=? AND user_id=?", (id,u["id"])); conn.commit(); conn.close(); return redirect("/alertes")@app.route("/")
def accueil():
    expirer_annonces(); q=request.args.get("q",""); cat=request.args.get("categorie","")
    req="SELECT * FROM annonces WHERE statut='validee'"; par=[]
    if q: req+=" AND (titre ILIKE ? OR quartier ILIKE ?)"; par+=["%"+q+"%","%"+q+"%"]
    if cat: req+=" AND categorie=?"; par.append(cat)
    req+=" ORDER BY (epingle_jusqua IS NOT NULL AND epingle_jusqua>?) DESC, id DESC"; par.append(datetime.now().isoformat())
    conn=base(); ann=conn.execute(req,par).fetchall(); pubs=conn.execute("SELECT * FROM pubs ORDER BY id DESC").fetchall(); infos_liste=conn.execute("SELECT * FROM infos ORDER BY id DESC LIMIT 3").fetchall(); conn.close()
    html=style+menu()+diaporama()
    html+=f'<form class="recherche"><input name="q" placeholder="Rechercher sur Mon UOB" value="{e(q)}"><button>🔎</button></form>'
    html+='<div class="chips"><a class="chip" href="/fil">💬 Fil</a><a class="chip" href="/services">🛎️ Services</a><a class="chip" href="/infos">📢 Infos</a><a class="chip" href="/departements">🎓 Départements</a><a class="chip" href="/campus">🗺️ Campus</a><a class="chip" href="/urgence">🚨 Urgence</a><a class="chip" href="/logement">🏠 Logement</a><a class="chip" href="/jobs">💼 Jobs</a><a class="chip" href="/cours">📚 Cours</a><a class="chip" href="/resto-cnou">🍽️ Resto U</a></div>'
    html+='<div class="chips"><a class="chip'+(" actif" if not cat else "")+'" href="/">Tout</a>'+"".join([f'<a class="chip{" actif" if cat==c else ""}" href="/?categorie={c}">{c}</a>' for c in CATEGORIES])+'</div>'
    for i in infos_liste: html+=f'<div class="pub"><h3>📢 {e(i["titre"])}</h3><p>{e(i["categorie"])}</p><a href="/infos">Voir</a></div>'
    for p in pubs: html+=f'<div class="pub"><h3>📢 {e(p["titre"])}</h3><p>{e(p["texte"])}</p><a href="https://wa.me/{e(p["whatsapp"])}">💬 Contacter</a></div>'
    html+='<h2 style="text-align:left;max-width:900px;margin:12px auto 0">Annonces à la une</h2>'
    html+='<div class="grille">'+"".join([carte_annonce(a) for a in ann])+'</div>' if ann else "<p>Aucune annonce pour le moment.</p>"
    html+='<p class="slogan">Initiative étudiante indépendante, non affiliée à l\'UOB ni au CNOU.</p>'
    return html
@app.route("/infos", methods=["GET","POST"])
def infos():
    if request.method=="POST":
        if not session.get("admin"): return redirect("/admin")
        conn=base(); conn.execute("INSERT INTO infos (titre,categorie,texte,date_limite,lien,date_depot) VALUES (?,?,?,?,?,?)", (request.form["titre"],request.form.get("categorie","Autre"),request.form.get("texte",""),request.form.get("date_limite",""),request.form.get("lien",""),maintenant())); conn.commit()
        for u in conn.execute("SELECT id FROM utilisateurs").fetchall(): conn.execute("INSERT INTO notifications (user_id,message,date_envoi) VALUES (?,?,?)", (u["id"],"📢 Nouvelle info : "+request.form["titre"],maintenant()))
        conn.commit(); conn.close(); return redirect("/infos")
    cat=request.args.get("categorie",""); conn=base()
    liste=conn.execute("SELECT * FROM infos WHERE categorie=? ORDER BY id DESC", (cat,)).fetchall() if cat else conn.execute("SELECT * FROM infos ORDER BY id DESC").fetchall(); conn.close()
    html=style+menu()+"<h1>📢 Infos officielles</h1>"
    html+='<div class="chips"><a class="chip" href="/infos">Tout</a>'+"".join([f'<a class="chip" href="/infos?categorie={c}">{c}</a>' for c in ["Bourse","Logement","Inscriptions","Examens","Resto U","Autre"]])+'</div>'
    if session.get("admin"): html+='<form method="post"><p><input name="titre" required></p><p><select name="categorie"><option>Bourse</option><option>Logement</option><option>Inscriptions</option><option>Examens</option><option>Resto U</option><option>Autre</option></select><input type="date" name="date_limite"></p><p><input name="texte" size="40"></p><p><input name="lien" placeholder="https://"></p><p><button>Publier</button></p></form>'
    for i in liste:
        html+=f'<div class="annonce"><h3>📢 {e(i["titre"])}</h3><p>{e(i["categorie"])}{" | ⏰ "+str(e(i["date_limite"])) if i["date_limite"] else ""}</p><p>{e(i["texte"])}</p>'
        if i["lien"] and i["lien"].startswith("https://"): html+=f'<a href="{e(i["lien"])}" target="_blank">🔗 Source</a>'
        if session.get("admin"): html+=f'<a href="/infos/supprimer/{i["id"]}">🗑</a>'
        html+="</div>"
    return html
@app.route("/infos/supprimer/<int:id>")
def supprimer_info(id):
    if session.get("admin"): conn=base(); conn.execute("DELETE FROM infos WHERE id=?", (id,)); conn.commit(); conn.close()
    return redirect("/infos")
@app.route("/departements")
def departements():
    html=style+menu()+"<h1>🎓 Départements de l'UOB</h1>"
    for faculte,deps in DEPARTEMENTS.items(): html+=f'<div class="annonce"><h3>🏛️ {e(faculte)}</h3>'+"".join([f'<a href="/departement/{e(dep)}">{e(dep)}</a>' for dep in deps])+"</div>"
    return html
@app.route("/departement/<nom>")
def departement(nom):
    fac=""; matieres=[]
    for f,deps in DEPARTEMENTS.items():
        if nom in deps: fac=f; matieres=deps[nom]
    if not matieres: return style+menu()+"<h1>Introuvable</h1>"
    html=style+menu()+f"<h1>🎓 {e(nom)}</h1><p class='slogan'>{e(fac)}</p>"
    if nom in PARCOURS:
        for parcours,semestres in PARCOURS[nom].items():
            html+=f'<div class="annonce"><h3>🛤️ {e(parcours)}</h3>'
            if not semestres: html+="<p>Matières bientôt ajoutées.</p>"
            for semestre,liste_m in semestres.items():
                html+=f"<h3>📅 {e(semestre)}</h3>"
                for m in liste_m: html+=f'<div class="annonce"><h3>📖 {e(m)}</h3>'+"".join([f'<a href="/cours?departement={e(nom)}&parcours={e(parcours)}&semestre={e(semestre)}&matiere={e(m)}&type_doc={e(t)}">{e(t)}</a>' for t in TYPES_DOC])+"</div>"
            html+="</div>"
        return html
    for m in matieres: html+=f'<div class="annonce"><h3>📖 {e(m)}</h3>'+"".join([f'<a href="/cours?departement={e(nom)}&matiere={e(m)}&type_doc={e(t)}">{e(t)}</a>' for t in TYPES_DOC])+"</div>"
    return html
@app.route("/logement", methods=["GET","POST"])
def logement():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        prix=int(request.form["prix"]) if request.form.get("prix","").isdigit() else 0
        conn=base(); conn.execute("INSERT INTO logements (titre,type_logement,prix,quartier,description,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?,?,?,?)", (request.form["titre"],request.form.get("type_logement","Chambre"),prix,request.form.get("quartier",""),request.form.get("description",""),request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu !</h1>"
    maxp=request.args.get("max",""); q=request.args.get("q",""); req="SELECT * FROM logements WHERE statut='validee'"; par=[]
    if maxp.isdigit(): req+=" AND prix<=?"; par.append(int(maxp))
    if q: req+=" AND quartier ILIKE ?"; par.append("%"+q+"%")
    conn=base(); liste=conn.execute(req+" ORDER BY prix ASC", par).fetchall(); conn.close()
    html=style+menu()+entete("🏠 Chez Nous","logement.jpg")+'<form><p><input name="q" placeholder="Quartier"><input name="max" placeholder="Prix max"><button>Filtrer</button></p></form><form method="post"><p><input name="titre" required></p><p><select name="type_logement"><option>Chambre</option><option>Studio</option><option>Colocation</option><option>Appartement</option></select><input name="prix" required></p><p><input name="quartier"><input name="description"></p><p><input name="whatsapp" required></p><p><button>Publier</button></p></form><p>⚠️ Ne paie jamais avant d\'avoir visité.</p>'
    for l in liste: html+=f'<div class="annonce"><h3>🏠 {e(l["titre"])}</h3><p>{e(l["type_logement"])} | 📍 {e(l["quartier"])}</p><p>{e(l["description"])}</p><p><b>{l["prix"]} FCFA / mois</b></p><a href="https://wa.me/{e(l["whatsapp"])}">💬 Contacter</a></div>'
    return html
@app.route("/jobs", methods=["GET","POST"])
def jobs():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO jobs (titre,type_job,description,remuneration,quartier,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?,?,?,?)", (request.form["titre"],request.form.get("type_job","Petit boulot"),request.form.get("description",""),request.form.get("remuneration",""),request.form.get("quartier",""),request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu !</h1>"
    conn=base(); liste=conn.execute("SELECT * FROM jobs WHERE statut='validee' ORDER BY id DESC").fetchall(); conn.close()
    html=style+menu()+entete("💼 Petits boulots","jobs.jpg")+'<form method="post"><p><input name="titre" required></p><p><select name="type_job"><option>Petit boulot</option><option>Stage</option><option>Cours de soutien</option><option>Service</option></select><input name="remuneration"></p><p><input name="quartier"><input name="description"></p><p><input name="whatsapp" required></p><p><button>Publier</button></p></form>'
    for j in liste: html+=f'<div class="annonce"><h3>💼 {e(j["titre"])}</h3><p>{e(j["type_job"])} | 📍 {e(j["quartier"])}</p><p>{e(j["description"])}</p><p><b>{e(j["remuneration"])}</b></p><a href="https://wa.me/{e(j["whatsapp"])}">💬 Postuler</a></div>'
    return html@app.route("/cours", methods=["GET","POST"])
def cours():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        f=request.files.get("fichier"); nom=""
        if f and f.filename:
            if f.filename.rsplit(".",1)[-1].lower() not in ["pdf","doc","docx","ppt","pptx"]: return style+menu()+"<h1>❌ PDF, DOC ou PPT seulement</h1>"
            os.makedirs("static/cours",exist_ok=True); nom=secure_filename(f.filename); f.save(os.path.join("static/cours",nom))
        conn=base(); conn.execute("INSERT INTO cours (titre,matiere,filiere,niveau,type_doc,fichier,lien,date_depot,user_id,faculte,departement,parcours,semestre) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (request.form["titre"],request.form.get("matiere",""),request.form.get("departement",""),request.form.get("niveau",""),request.form.get("type_doc","Cours"),nom,request.form.get("lien",""),maintenant(),u["id"],request.form.get("faculte",""),request.form.get("departement",""),request.form.get("parcours",""),request.form.get("semestre",""))); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Cours reçu !</h1>"
    dep=request.args.get("departement",""); mat=request.args.get("matiere",""); typ=request.args.get("type_doc",""); parc=request.args.get("parcours",""); sem=request.args.get("semestre","")
    req="SELECT * FROM cours WHERE statut='validee'"; par=[]
    for champ,val in [("departement",dep),("matiere",mat),("type_doc",typ),("parcours",parc),("semestre",sem)]:
        if val: req+=f" AND {champ}=?"; par.append(val)
    conn=base(); liste=conn.execute(req+" ORDER BY id DESC", par).fetchall(); conn.close()
    options_fac="".join([f"<option>{e(f)}</option>" for f in DEPARTEMENTS])
    options_dep="".join([f'<optgroup label="{e(f)}">'+"".join([f"<option>{e(d)}</option>" for d in deps])+"</optgroup>" for f,deps in DEPARTEMENTS.items()])
    toutes=sorted({m for deps in DEPARTEMENTS.values() for ms in deps.values() for m in ms} | {m for p in PARCOURS.values() for s in p.values() for ms in s.values() for m in ms})
    datalist='<datalist id="matieres">'+"".join([f'<option value="{e(m)}">' for m in toutes])+"</datalist>"
    options_sem="".join([f'<option{" selected" if s==sem else ""}>{s}</option>' for s in SEMESTRES])
    html=style+menu()+entete("📚 Cours","cours.jpg")
    html+=f'<form method="post" enctype="multipart/form-data"><p><input name="titre" required></p><p><select name="faculte">{options_fac}</select></p><p><select name="departement">{options_dep}</select></p><p><input name="parcours" placeholder="Parcours" value="{e(parc)}"></p><p><select name="semestre">{options_sem}</select></p><p><input name="matiere" list="matieres" value="{e(mat)}">{datalist}</p><p><select name="niveau"><option>L1</option><option>L2</option><option>L3</option><option>M1</option><option>M2</option></select><select name="type_doc">'+"".join([f"<option>{t}</option>" for t in TYPES_DOC])+'</select></p><p><input type="file" name="fichier"></p><p><input name="lien" placeholder="Lien Drive"></p><p><button>Partager</button></p></form>'
    if not liste: html+="<p>Aucun document ici pour le moment.</p>"
    for c in liste: html+=f'<div class="annonce"><h3>📚 {e(c["titre"])}</h3><p>{e(c["departement"])} | {e(c["semestre"])} | {e(c["matiere"])} | {e(c["type_doc"])}</p><a href="/cours/telecharger/{c["id"]}">⬇️ Télécharger</a></div>'
    return html
@app.route("/cours/telecharger/<int:id>")
def telecharger_cours(id):
    conn=base(); c=conn.execute("SELECT * FROM cours WHERE id=? AND statut='validee'", (id,)).fetchone()
    if c: conn.execute("UPDATE cours SET telechargements=telechargements+1 WHERE id=?", (id,)); conn.commit()
    conn.close()
    if not c: return style+menu()+"<h1>Introuvable</h1>"
    if c["lien"] and c["lien"].startswith("https://"): return redirect(c["lien"])
    return redirect(f"/static/cours/{secure_filename(c['fichier'] or '')}")
@app.route("/impression", methods=["GET","POST"])
def impression():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO impressions (quartier,prix_page,couleur,details,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?,?,?)", (request.form["quartier"],request.form["prix_page"],request.form.get("couleur",""),request.form.get("details",""),request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu !</h1>"
    conn=base(); liste=conn.execute("SELECT * FROM impressions WHERE statut='validee' ORDER BY id DESC").fetchall(); conn.close()
    html=style+menu()+entete("🖨️ Impression","jobs.jpg")+'<form method="post"><p><input name="quartier" required></p><p><input name="prix_page" required></p><p><select name="couleur"><option>Noir et blanc</option><option>Couleur</option></select></p><p><input name="details"></p><p><input name="whatsapp" required></p><p><button>Publier</button></p></form>'
    for i in liste: html+=f'<div class="annonce"><h3>🖨️ {e(i["quartier"])} - {e(i["prix_page"])} FCFA/page</h3><p>{e(i["details"])}</p><a href="https://wa.me/{e(i["whatsapp"])}">💬</a></div>'
    return html
@app.route("/resto-cnou", methods=["GET","POST"])
def resto_cnou():
    if request.method=="POST":
        if not session.get("admin"): return redirect("/admin")
        photo=request.files.get("photo"); nom=""
        if photo and photo.filename and photo.filename.rsplit(".",1)[-1].lower() in ["jpg","jpeg","png","webp"]:
            try: nom=envoyer_cloudinary(photo)
            except Exception: nom=""
        conn=base(); conn.execute("INSERT INTO menus_cnou (titre,description,prix,moment,date_menu,photo,date_depot) VALUES (?,?,?,?,?,?,?)", (request.form["titre"],request.form.get("description",""),request.form.get("prix",""),request.form.get("moment","Midi"),request.form.get("date_menu",""),nom,maintenant())); conn.commit(); conn.close()
        return redirect("/admin" if request.form.get("retour")=="admin" else "/resto-cnou")
    conn=base(); menus=conn.execute("SELECT * FROM menus_cnou ORDER BY date_menu DESC, id DESC").fetchall(); conn.close()
    html=style+menu()+entete("🍽️ Resto CNOU","resto.jpg")
    if session.get("admin"):
        auj=datetime.now().strftime("%Y-%m-%d")
        html+=f'<form method="post" enctype="multipart/form-data"><p><input name="titre" required></p><p><input name="description"></p><p><input name="prix"></p><p><select name="moment"><option>Midi</option><option>Soir</option><option>Toute la journée</option><option>📢 Annonce CNOU</option></select><input type="date" name="date_menu" value="{auj}"></p><p><input type="file" name="photo" accept="image/*"></p><p><button>Publier</button></p></form>'
    for m in menus: html+=f'<div class="annonce">{"<img src="+str(e(url_photo(m["photo"])))+">" if m["photo"] else ""}<h3>🍽️ {e(m["titre"])}</h3><p>{e(m["moment"])} | {e(m["date_menu"])}</p><p>{e(m["description"])}</p><p><b>{e(m["prix"])} FCFA</b></p></div>'
    return html
@app.route("/resto-cnou/supprimer/<int:id>")
def supprimer_menu_cnou(id):
    if session.get("admin"): conn=base(); conn.execute("DELETE FROM menus_cnou WHERE id=?", (id,)); conn.commit(); conn.close()
    return redirect("/admin" if request.args.get("retour")=="admin" else "/resto-cnou")@app.route("/annonce/<int:id>", methods=["GET","POST"])
def annonce(id):
    u=utilisateur_connecte(); conn=base()
    if request.method=="POST":
        if not u: conn.close(); return redirect("/connexion")
        conn.execute("INSERT INTO commentaires (annonce_id,user_id,nom,texte,date_envoi) VALUES (?,?,?,?,?)", (id,u["id"],u["nom"],request.form["texte"],maintenant())); conn.commit(); conn.close(); return redirect(f"/annonce/{id}")
    conn.execute("UPDATE annonces SET vues=vues+1 WHERE id=?", (id,)); conn.commit(); a=conn.execute("SELECT * FROM annonces WHERE id=?", (id,)).fetchone(); com=conn.execute("SELECT * FROM commentaires WHERE annonce_id=? ORDER BY id DESC", (id,)).fetchall(); conn.close()
    if not a: return style+menu()+"<h1>Introuvable</h1>"
    html=style+menu()+afficher(a)+f'<div class="annonce"><a href="https://wa.me/{e(a["whatsapp"])}">💬 Contacter le vendeur</a></div><div class="annonce"><h3>💬 Commentaires</h3>'
    if u: html+='<form method="post"><p><input name="texte" required></p><p><button>Commenter</button></p></form>'
    for c in com: html+=f'<p><b>{e(c["nom"])}</b> : {e(c["texte"])}</p>'
    return html+"</div>"
@app.route("/favori/<int:id>")
def favori(id):
    f=session.get("favoris",[]); f.remove(id) if id in f else f.append(id); session["favoris"]=f; return redirect("/favoris")
@app.route("/favoris")
def favoris():
    conn=base(); cartes=""
    for id in session.get("favoris",[]):
        a=conn.execute("SELECT * FROM annonces WHERE id=? AND statut='validee'", (id,)).fetchone()
        if a: cartes+=carte_annonce(a)
    conn.close(); return style+menu()+"<h1>❤️ Favoris</h1>"+'<div class="grille">'+cartes+'</div>'
@app.route("/signaler/<int:id>")
def signaler(id):
    conn=base(); conn.execute("UPDATE annonces SET signalements=signalements+1 WHERE id=?", (id,)); conn.commit(); conn.close(); return style+menu()+"<h1>🚨 Signalée</h1>"
def formulaire_annonce(a=None,whatsapp=""):
    v=lambda c: e(a[c]) if a else ""
    return f'<form method="post" enctype="multipart/form-data"><p><input name="titre" value="{v("titre")}" required></p><p><select name="categorie">'+"".join([f"<option>{c}</option>" for c in CATEGORIES])+'</select><select name="type_offre"><option>Vente</option><option>Location</option><option>Troc</option></select></p><p><input name="description" value="{v("description")}"></p><p><input name="prix" value="{v("prix")}" required></p><p><input name="quartier" value="{v("quartier")}"></p><p><input name="whatsapp" value="{v("whatsapp") or e(whatsapp)}" required></p><p><input type="file" name="photos" accept="image/*" multiple></p><p><button>Enregistrer</button></p></form>'
def sauver_photos(aid):
    fichiers=[f for f in request.files.getlist("photos") if f and f.filename and f.filename.rsplit(".",1)[-1].lower() in ["jpg","jpeg","png","webp"]]
    if not fichiers: return ""
    conn=base(); conn.execute("DELETE FROM photos WHERE annonce_id=?", (aid,)); liens=[]
    for f in fichiers:
        try: lien=envoyer_cloudinary(f)
        except Exception: continue
        liens.append(lien); conn.execute("INSERT INTO photos (annonce_id,fichier) VALUES (?,?)", (aid,lien))
    conn.commit(); conn.close(); return liens[0] if liens else ""
@app.route("/publier", methods=["GET","POST"])
def publier():
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    if request.method=="POST":
        exp=(datetime.now()+timedelta(days=30)).isoformat(); conn=base()
        cur=conn.execute("INSERT INTO annonces (titre,description,prix,quartier,whatsapp,photo,date_depot,categorie,type_offre,user_id,date_expiration) VALUES (?,?,?,?,?,?,?,?,?,?,?) RETURNING id", (request.form["titre"],request.form.get("description",""),request.form["prix"],request.form.get("quartier",""),request.form["whatsapp"],"",maintenant(),request.form.get("categorie","Autre"),request.form.get("type_offre","Vente"),u["id"],exp)); num=cur.fetchone()["id"]; conn.commit(); conn.close(); prem=sauver_photos(num)
        if prem: conn=base(); conn.execute("UPDATE annonces SET photo=? WHERE id=?", (prem,num)); conn.commit(); conn.close()
        # alertes mots-clés
        conn=base()
        for al in conn.execute("SELECT * FROM alertes WHERE user_id<>?", (u["id"],)).fetchall():
            if al["mot_cle"] in request.form["titre"].lower(): notifier(al["user_id"], "🔔 Nouvelle annonce : "+request.form["titre"])
        conn.close()
        return style+menu()+f"<h1>✅ Annonce reçue ! N° {num}</h1>"
    return style+menu()+"<h1>➕ Publier</h1>"+formulaire_annonce(whatsapp=u["whatsapp"])
@app.route("/mes-annonces")
def mes_annonces():
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); ann=conn.execute("SELECT * FROM annonces WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall(); conn.close()
    return style+menu()+"<h1>📦 Mes annonces</h1>"+"".join([afficher(a,mienne=True) for a in ann])
@app.route("/modifier/<int:id>", methods=["GET","POST"])
def modifier(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); a=conn.execute("SELECT * FROM annonces WHERE id=? AND user_id=?", (id,u["id"])).fetchone()
    if not a: conn.close(); return style+menu()+"<h1>⛔</h1>"
    if request.method=="POST":
        conn.execute("UPDATE annonces SET titre=?,description=?,prix=?,quartier=?,whatsapp=?,categorie=?,type_offre=?,statut='en_attente' WHERE id=?", (request.form["titre"],request.form.get("description",""),request.form["prix"],request.form.get("quartier",""),request.form["whatsapp"],request.form.get("categorie","Autre"),request.form.get("type_offre","Vente"),id)); conn.commit(); conn.close(); prem=sauver_photos(id)
        if prem: conn=base(); conn.execute("UPDATE annonces SET photo=? WHERE id=?", (prem,id)); conn.commit(); conn.close()
        return style+menu()+"<h1>✏️ Modifiée</h1>"
    conn.close(); return style+menu()+"<h1>✏️ Modifier</h1>"+formulaire_annonce(a)
@app.route("/supprimer/<int:id>")
def supprimer_mienne(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); conn.execute("DELETE FROM annonces WHERE id=? AND user_id=?", (id,u["id"])); conn.commit(); conn.close(); return redirect("/mes-annonces")
@app.route("/republier/<int:id>")
def republier(id):
    u=utilisateur_connecte()
    if not u: return redirect("/connexion")
    conn=base(); conn.execute("UPDATE annonces SET statut='en_attente', date_expiration=? WHERE id=? AND user_id=?", ((datetime.now()+timedelta(days=30)).isoformat(),id,u["id"])); conn.commit(); conn.close(); return redirect("/mes-annonces")@app.route("/je-cherche", methods=["GET","POST"])
def je_cherche():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO demandes (titre,budget,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?)", (request.form["titre"],request.form.get("budget",""),request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu</h1>"
    conn=base(); d=conn.execute("SELECT * FROM demandes WHERE statut='validee' ORDER BY id DESC").fetchall(); conn.close()
    return style+menu()+entete("🔎 Je cherche","marche.jpg")+'<form method="post"><p><input name="titre" required></p><p><input name="budget"></p><p><input name="whatsapp" required></p><p><button>Publier</button></p></form>'+"".join([f'<div class="annonce"><h3>🔎 {e(x["titre"])}</h3><p>{e(x["budget"])} FCFA</p><a href="https://wa.me/{e(x["whatsapp"])}">💬</a></div>' for x in d])
@app.route("/perdus", methods=["GET","POST"])
def perdus():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO perdus (objet,lieu,type_objet,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?,?)", (request.form["objet"],request.form.get("lieu",""),request.form["type_objet"],request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu</h1>"
    conn=base(); o=conn.execute("SELECT * FROM perdus WHERE statut='validee' ORDER BY id DESC").fetchall(); conn.close()
    return style+menu()+entete("🎒 Perdus/Trouvés","perdus.jpg")+'<form method="post"><p><select name="type_objet"><option>Perdu</option><option>Trouvé</option></select></p><p><input name="objet" required></p><p><input name="lieu"></p><p><input name="whatsapp" required></p><p><button>Publier</button></p></form>'+"".join([f'<div class="annonce"><h3>{e(x["type_objet"])} : {e(x["objet"])}</h3><p>{e(x["lieu"])}</p><a href="https://wa.me/{e(x["whatsapp"])}">💬</a></div>' for x in o])
@app.route("/covoiturage", methods=["GET","POST"])
def covoiturage():
    u=utilisateur_connecte()
    if request.method=="POST":
        if not u: return redirect("/connexion")
        conn=base(); conn.execute("INSERT INTO trajets (depart,arrivee,heure,prix,whatsapp,date_depot,user_id) VALUES (?,?,?,?,?,?,?)", (request.form["depart"],request.form["arrivee"],request.form.get("heure",""),request.form.get("prix",""),request.form["whatsapp"],maintenant(),u["id"])); conn.commit(); conn.close(); return style+menu()+"<h1>✅ Reçu</h1>"
    conn=base(); t=conn.execute("SELECT * FROM trajets WHERE statut='validee' ORDER BY id DESC").fetchall(); conn.close()
    return style+menu()+entete("🚗 Covoiturage","covoiturage.jpg")+'<form method="post"><p><input name="depart" required></p><p><input name="arrivee" required></p><p><input name="heure"></p><p><input name="prix"></p><p><input name="whatsapp" required></p><p><button>Proposer</button></p></form>'+"".join([f'<div class="annonce"><h3>🚗 {e(x["depart"])} → {e(x["arrivee"])}</h3><p>{e(x["heure"])} | {e(x["prix"])} FCFA</p><a href="https://wa.me/{e(x["whatsapp"])}">💬</a></div>' for x in t])TABLES_ADMIN = {"annonces":"📦 Annonces","demandes":"🔎 Je cherche","perdus":"🎒 Perdus/Trouvés","trajets":"🚗 Covoiturage","cours":"📚 Cours","impressions":"🖨️ Impressions","logements":"🏠 Logements","jobs":"💼 Jobs","lieux":"🗺️ Lieux","posts":"💬 Fil","services":"🛎️ Services"}
@app.route("/admin", methods=["GET","POST"])
def admin():
    if request.method=="POST" and "mot_de_passe" in request.form:
        if request.form["mot_de_passe"]==MOT_DE_PASSE_ADMIN: session["admin"]=True; return redirect("/admin")
        return style+menu()+"<h1>❌ Incorrect</h1>"
    if not session.get("admin"):
        return style+menu()+'<h1>🛡️ Admin</h1><form method="post"><p><input type="password" name="mot_de_passe" placeholder="Mot de passe admin" required></p><p><button>Entrer</button></p></form>'
    conn=base(); html=style+menu()+"<h1>🛡️ Admin Mon UOB</h1>"
    html+=f'<div class="annonce"><p>👥 {conn.execute("SELECT COUNT(*) as n FROM utilisateurs").fetchone()["n"]} utilisateurs · 📦 {conn.execute("SELECT COUNT(*) as n FROM annonces").fetchone()["n"]} annonces</p><a href="/admin/deconnexion">🚪 Quitter l\'admin</a></div>'
    codes=conn.execute("SELECT * FROM resets ORDER BY id DESC").fetchall()
    if codes:
        html+="<h2>🔑 Codes de réinitialisation</h2>"
        for r in codes: html+=f'<div class="annonce"><p>N° étudiant : <b>{e(r["numero_etudiant"])}</b> · Code : <b>{e(r["code"])}</b> · {e(r["date_demande"])}</p></div>'
    html+='<h2>📢 Publier une pub</h2><form method="post" action="/admin/pub"><p><input name="titre" placeholder="Titre" required></p><p><input name="texte" placeholder="Texte"></p><p><input name="whatsapp" placeholder="WhatsApp"></p><p><button>Publier la pub</button></p></form>'
    for p in conn.execute("SELECT * FROM pubs ORDER BY id DESC").fetchall():
        html+=f'<div class="pub"><h3>{e(p["titre"])}</h3><p>{e(p["texte"])}</p><a href="/admin/pubs/supprimer/{p["id"]}">🗑 Supprimer</a></div>'
    html+='<h2>🍽️ Menus CNOU</h2><a href="/resto-cnou">➕ Ajouter un menu</a>'
    for m in conn.execute("SELECT * FROM menus_cnou ORDER BY id DESC").fetchall():
        html+=f'<div class="annonce"><p>{e(m["date_menu"])} · {e(m["moment"])} · <b>{e(m["titre"])}</b></p><a href="/resto-cnou/supprimer/{m["id"]}?retour=admin">🗑 Supprimer</a></div>'
    for table,label in TABLES_ADMIN.items():
        liste=conn.execute(f"SELECT * FROM {table} WHERE statut='en_attente' ORDER BY id DESC").fetchall()
        html+=f"<h2>{label} en attente ({len(liste)})</h2>"
        if not liste: html+="<p>Rien en attente.</p>"
        for x in liste:
            if table=="annonces": html+=afficher(x,admin=True)
            else:
                details=" · ".join([f"{k} : {e(str(v))}" for k,v in x.items() if v not in (None,"") and k not in ("id","statut","user_id")])
                html+=f'<div class="annonce"><p>{details}</p><a href="/admin/{table}/valider/{x["id"]}">✅ Valider</a><a href="/admin/{table}/rejeter/{x["id"]}">❌ Rejeter</a><a href="/admin/{table}/supprimer/{x["id"]}">🗑 Supprimer</a></div>'
    conn.close(); return html
@app.route("/admin/pub", methods=["POST"])
def admin_pub():
    if not session.get("admin"): return redirect("/admin")
    conn=base(); conn.execute("INSERT INTO pubs (titre,texte,whatsapp) VALUES (?,?,?)", (request.form["titre"],request.form.get("texte",""),request.form.get("whatsapp",""))); conn.commit(); conn.close(); return redirect("/admin")
@app.route("/admin/pubs/supprimer/<int:id>")
def admin_supprimer_pub(id):
    if session.get("admin"): conn=base(); conn.execute("DELETE FROM pubs WHERE id=?", (id,)); conn.commit(); conn.close()
    return redirect("/admin")
@app.route("/admin/epingler/<int:id>")
def admin_epingler(id):
    if not session.get("admin"): return redirect("/admin")
    conn=base(); a=conn.execute("SELECT * FROM annonces WHERE id=?", (id,)).fetchone()
    conn.execute("UPDATE annonces SET epingle_jusqua=?, statut='validee' WHERE id=?", ((datetime.now()+timedelta(days=7)).isoformat(),id)); conn.commit(); conn.close()
    if a: notifier(a["user_id"], "📌 Ton annonce est épinglée pour 7 jours : "+str(a["titre"]))
    return redirect("/admin")
@app.route("/admin/<table>/<action>/<int:id>")
def admin_action(table,action,id):
    if not session.get("admin"): return redirect("/admin")
    if table not in TABLES_ADMIN: return redirect("/admin")
    conn=base(); x=conn.execute(f"SELECT * FROM {table} WHERE id=?", (id,)).fetchone()
    if action=="valider": conn.execute(f"UPDATE {table} SET statut='validee' WHERE id=?", (id,))
    elif action=="rejeter": conn.execute(f"UPDATE {table} SET statut='rejetee' WHERE id=?", (id,))
    elif action=="supprimer": conn.execute(f"DELETE FROM {table} WHERE id=?", (id,))
    conn.commit(); conn.close()
    if x and x.get("user_id") and action in ("valider","rejeter"):
        notifier(x["user_id"], ("✅ Validé : " if action=="valider" else "❌ Rejeté : ")+str(x.get("titre") or x.get("objet") or x.get("nom") or x.get("texte") or ""))
    return redirect("/admin")
@app.route("/admin/deconnexion")
def admin_deconnexion(): session.pop("admin",None); return redirect("/")
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
