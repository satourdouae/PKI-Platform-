from flask import Flask, request, render_template_string, redirect, url_for, send_from_directory
import os
import subprocess

app = Flask(__name__)


def render_custom_page(page_content, **kwargs):
    # On remplace le {{ content|safe }} par ton contenu réel
    final_html = HTML_TEMPLATE.replace("{{ content|safe }}", page_content)
    return render_template_string(final_html, **kwargs)
    
def get_menu(active_page):
    menu_items = [("Accueil", "/"), ("PKI", "/pki"), ("Statistiques", "/statistiques")]
    html = '<nav style="margin-bottom: 20px;">'
    for name, url in menu_items:
        if name == active_page:
            html += f'<strong>{name}</strong> | ' # Pas de lien si on est sur la page
        else:
            html += f'<a href="{url}">{name}</a> | '
    return html + '</nav>'
    

def get_cert_serial(cert_path):
    try:
        # On demande à OpenSSL d'extraire le numéro de série du fichier .pem
        result = subprocess.check_output(
            ["openssl", "x509", "-in", cert_path, "-noout", "-serial"],
            text=True
        ).strip()
        # La sortie est "serial=1234". On veut juste "1234"
        return result.split('=')[1]
    except Exception:
        return "Non dispo"
        
        
        
def get_cert_status(cert_name):
    index_file = os.path.join(INTER_CA_DIR, "index.txt")
    if not os.path.exists(index_file):
        return "✅ Actif"
    
    with open(index_file, 'r') as f:
        # OpenSSL marque les révoqués avec un 'R' au début de la ligne
        # On cherche la ligne contenant le nom du certificat
        for line in f:
            if cert_name in line:
                if line.startswith('R'):
                    return "❌ Révoqué"
    return "✅ Actif"

# ==============================================================================
# 📂 CONFIGURATION DES CHEMINS ALIGNÉE SUR VOTRE PKI STRUCTURÉE
# ==============================================================================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INTER_CA_DIR = os.path.join(BASE_DIR, 'intermediate-ca')

# Ciblage précis des vrais sous-dossiers
LEAF_DIR = os.path.join(BASE_DIR, 'leaf-certs')
CERTS_DIR = os.path.join(LEAF_DIR, 'certs')
CSR_DIR = os.path.join(LEAF_DIR, 'csr')

# S'assurer que les sous-dossiers existent
for d in [CERTS_DIR, CSR_DIR]:
    if not os.path.exists(d):
        os.makedirs(d)

# ==============================================================================
# 🎨 INTERFACE GRAPHIQUE (HTML & CSS INTEGRÉ)
# ==============================================================================
HTML_TEMPLATE = """
<html>
    <head>
        <title>Gestion PKI Graphique - MMSD</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background-color: #f4f6f9; color: #333; }
            .container { max-width: 1100px; margin: 0 auto; }
            header { background: #1e293b; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
            header h1 { margin: 0; font-size: 24px; }
            .students { margin: 5px 0 0 0; color: #cbd5e1; font-size: 14px; }
            
            .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 30px; }
            .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); border-top: 4px solid #2196f3; }
            .card.root { border-top-color: #10b981; }
            .card.inter { border-top-color: #3b82f6; }
            .card h3 { margin: 0 0 10px 0; color: #64748b; font-size: 14px; text-transform: uppercase; }
            .card .value { font-size: 20px; font-weight: bold; color: #1e293b; }
            .badge { display: inline-block; padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; background: #d1fae5; color: #065f46; }

            .section { background: white; padding: 25px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); margin-bottom: 30px; }
            .section h2 { margin-top: 0; color: #1e293b; font-size: 18px; border-bottom: 2px solid #f1f5f9; padding-bottom: 10px; }
            
            .form-group { margin-bottom: 15px; }
            label { display: block; margin-bottom: 5px; font-weight: 500; }
            input[type="text"] { width: 100%; max-width: 400px; padding: 10px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 14px; }
            
            .btn { display: inline-block; background: #10b981; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: 500; text-decoration: none; font-size: 14px; }
            .btn:hover { background: #059669; }
            .btn-download { background: #3b82f6; padding: 5px 10px; font-size: 12px; }
            .btn-download:hover { background: #2563eb; }
            .btn-revoke { background: #ef4444; padding: 5px 10px; font-size: 12px; }
            .btn-revoke:hover { background: #dc2626; }

            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { text-align: left; padding: 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
            th { background: #f8fafc; color: #64748b; font-weight: 600; }
            tr:hover { background: #f8fafc; }
            
            .alert { padding: 15px; border-radius: 4px; margin-bottom: 20px; font-size: 14px; }
            .alert-success { background: #d1fae5; color: #065f46; border-left: 4px solid #10b981; }
            .alert-error { background: #ffebee; color: #c62828; border-left: 4px solid #ef4444; }
            
           nav {
        margin-bottom: 40px; /* Espace vertical avant les cadres */
        text-align: left;
    }

    /* 2. Style des liens : soulignés et espacés */
    nav a {
        color:  #ffffff;          /* Couleur gris foncé/noir */
        text-decoration: underline; /* Souligné comme tu le voulais */
        font-weight: bold;
        margin-right: 25px;       /* Espace entre les liens */
        display: inline-block;
    }

    /* Enlève la marge du tout dernier lien pour bien aligner */
    nav a:last-child {
        margin-right: 0;
    }
    /* Style optionnel pour le survol */
    nav a:hover {
        color: #00d4ff !important;
        text-decoration: underline !important;
    }
        
     .sub-title {
    display: inline-block;
    /* Augmentez 150px si vous voulez le décaler plus vers la droite */
    padding-left: 150px; 
    font-size: 20px;
    color: #cbd5e1; /* Une couleur gris clair élégante pour bien différencier */
    margin-top: 5px; /* Petit espace vertical si vous avez un retour à la ligne */
}
        
    .header-content {
        display: flex; /* Active le mode ligne */
        justify-content: space-between; /* Pousse le titre à gauche et le statut à droite */
        align-items: center; /* Aligne tout verticalement */
        width: 100%;
    }

    .main-title {
        margin: 0;
        font-size: 26px;
        line-height: 1.2;
    }
    .status-indicator {
        background-color: #0f172a; /* Fond sombre */
        padding: 10px 20px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        gap: 10px; /* Espace entre le cercle et le texte */
        border: 1px solid #334155;
        font-size: 18px;
        color: white; /* Texte en blanc clair */
    }

    .dot {
        width: 12px;
        height: 12px;
        background-color: white; /* Cercle blanc */
        border-radius: 50%;
    }
    
    
    
    /* Appliquez ceci à la balise qui contient vos liens (nav ou div) */         
       nav {
        padding-left: 40px; /* Ajustez cette valeur pour correspondre exactement au bord du titre */
        margin-top: 20px;   /* Espace vertical entre le header et le menu */
}

    /* Si vous avez une classe spécifique pour le conteneur des liens */
        .nav-links {
            padding-left: 60px; 
        }
        
   /* Force la transparence sur TOUS les éléments conteneurs */
.container, .content, div, section, main {
    background-color: transparent !important;
}
        
/* 1. Global : Tout est blanc sur fond bleu par défaut */
body {
    background-image: url("https://i.postimg.cc/5NDJkjWm/images2.jpg");
    background-size: cover;
    background-attachment: fixed;
    color: #ffffff;
}

/* 2. Cadres : Fond blanc et texte NOIR */
.card, .section, table, .content-box {
    background-color: #ffffff !important; 
    padding: 20px;
    border-radius: 10px;
    margin-bottom: 20px;
}

/* 3. PRIORITÉ : Tout ce qui est DANS un cadre devient NOIR */
/* On cible le cadre, puis TOUT ce qu'il contient */
.card *, .section *, table *, .content-box * {
    color: #000000 !important;
}

/* 4. EXCEPTION : Les titres HORS des cadres restent BLANCS */
/* On ajoute :not(.card *) pour exclure les titres DANS les cadres */
h1:not(.card h1):not(.section h1), 
h2:not(.card h2):not(.section h2), 
h3:not(.card h3):not(.section h3), 
p:not(.card p):not(.section p) {
    color: #ffffff !important;
}
        </style>
    </head>
    <body>
        <div class="container">
            <header class="full-width-header">
              <div class="header-content">
                <h1 class="main-title">
                    <span class="label">Professional Software:</span> 
                    <span class="product-name">PKI Manager</span>
                    <br>
                    <span class="sub-title">| 3-Level Management</span>
                </h1>
                
                <div class="status-indicator"> System Online</div>
            </div>
            
            <p class="students"><strong>Étudiante :</strong> Satour Douae | Master MMSD</p>
          </header>
       </div>
            <nav> 
               <a href="/">Accueil</a> &nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;
               <a href="/pki">PKI</a> &nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;
               <a href="/statistiques">Statistiques</a> &nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;
               <a href="/audit">Analyse de Certificat</a>
            </nav>
            
            <div class="content">
            {{ content|safe }}  
           </div>
           
    </body>
</html>
"""

# ==============================================================================
# ⚙️ ROUTES FLASK DE GESTION
# ==============================================================================

@app.route('/audit', methods=['GET', 'POST'])
def audit():
    result = None
    summary = []
    
    if request.method == 'POST' and 'cert_file' in request.files:
        cert_file = request.files['cert_file']
        cert_path = f"/tmp/{cert_file.filename}"
        cert_file.save(cert_path)
        
        cmd = ["openssl", "x509", "-text", "-noout", "-in", cert_path]
        try:
            result = subprocess.check_output(cmd, stderr=subprocess.STDOUT).decode('utf-8')
            # Extraction des informations clés
            for line in result.splitlines():
              line = line.strip()
              if "Not After" in line:
                   # On nettoie la chaîne pour enlever les espaces inutiles
                   date_val = line.split(":", 1)[1].strip()
                   summary.append(f"Date d'expiration : {date_val}")
              elif "Subject:" in line or "Issuer:" in line or "Public-Key:" in line:
               # On garde le format original pour le reste
                  summary.append(line)
        except subprocess.CalledProcessError as e:
            result = f"Erreur : {e.output.decode('utf-8')}"
        finally:
            if os.path.exists(cert_path):
                os.remove(cert_path)
            
    return render_template_string(AUDIT_HTML, result=result, summary=summary)
    
    # Ton HTML défini comme une chaîne de caractères (ou dans un fichier séparé)
AUDIT_HTML = """
<html>
 <head>
   <style>
   body {
        background-image: url("https://i.postimg.cc/5NDJkjWm/images2.jpg");
        background-size: cover;
        background-attachment: fixed;
        background-position: center;
        margin: 0;
        min-height: 100vh;
        color: #ffffff;
        font-family: Arial, sans-serif;
    }
    
   
    /* Centrer et limiter la largeur de la page */
    body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
    
    h2 { text-align: center; font-size: 28px; margin-bottom: 25px; }
    
    /* Tableau : largeur réduite et couleurs grises */
    table { width: 100%; border-collapse: collapse; margin-top: 20px; border: 1px solid #ccc; }
    th { background-color: #f2f2f2; color: #333; padding: 12px; text-align: left; border-bottom: 2px solid #ddd; }
    td { padding: 12px; border-bottom: 1px solid #eee; }
    
    /* Style commun pour tes boutons verts */
    .btn-green {
        background-color: #10b981; /* Couleur vert professionnel */
        color: white;
        padding: 10px 20px;
        border: none;
        border-radius: 5px;
        cursor: pointer;
        font-weight: bold;
        transition: background-color 0.3s;
    }
    .btn-green:hover {
        background-color: #059669; /* Vert plus foncé au survol */
    }
    table { width: 100%; border-collapse: collapse; margin-top: 15px; font-family: sans-serif; }
    th { background-color: #d1d5db; color: #000000; padding: 12px; text-align: left; }
    td { padding: 10px; border: 1px solid #ddd; }
    tr:nth-child(even) { background-color: #f9f9f9; }
    
    /* Style pour transformer le lien details en bouton */
    
    summary { 
        display: inline-block;
        padding: 10px 20px;
        /* Remplace le vert par celui de ton autre bouton */
        background-color: #10b981; 
        color: white;
        border-radius: 5px;
        cursor: pointer;
        text-align: center;
        margin-top: 15px;
        font-weight: bold; /* Ajoute un peu de gras pour faire pro */
    }

    /* Le vert plus foncé pour l'effet au survol */
    summary:hover { 
        background-color: #059669; 
    }
    
    
    .full-width-header {
    background-color: #1a2333;
    color: white;
    /* Augmentez le premier nombre (40px) pour agrandir la hauteur */
    padding: 40px 80px; 
    width: 100%;
    box-sizing: border-box;
    font-family: sans-serif;
}



/* 2. Le style de vos cartes (tableaux et détails) */
    .card, table, .details-box {
        background-color: white !important; /* Fond blanc */
        color: black !important;             /* Texte noir obligatoire */
        padding: 20px;
        border-radius: 10px;
        margin: 20px 0;
    }

    /* 3. Force le texte noir à l'intérieur des tableaux */
    table td, table th {
        color: black !important;
    }

    /* 4. Pour le bloc <pre> des détails techniques */
    pre {
        background-color: #f4f4f4 !important;
        color: #333 !important; /* Gris foncé pour le texte technique */
        padding: 15px;
        overflow-x: auto;
    }
    
    /* Style du lien uniquement souligné */
nav a {
    color: #ffffff !important;        /* Texte blanc */
    text-decoration: underline;      /* Ajoute le soulignement */
    font-size: 18px;
    font-weight: bold;
    padding: 10px 15px;
    border: none;                    /* Supprime l'encadrement */
    transition: all 0.3s ease;       /* Effet fluide */
}  

   </style>
  </head>
  
  
<body>

 
    <nav><a href="/">Retour Accueil</a></nav>
    <hr>
    <h2>Analyse de Certificat</h2>
    <form method="POST" enctype="multipart/form-data">
        <input type="file" name="cert_file" accept=".crt,.pem" required>
        <button type="submit" class="btn-green">Analyser le certificat</button>
    </form>

    {% if result %}
     <h3>Résultat de l'analyse :</h3>
     <table border="1" style="border-collapse: collapse; width: 100%; text-align: left;">
            <tr style="background-color: #6c757d;"> 
          <th style="padding: 10px;">Propriété</th>
          <th style="padding: 10px;">Valeur</th>
          
        </tr>
        {% for item in summary %}
        <tr>
          <td style="padding: 10px; font-weight: bold;">{{ item.split(':')[0] }}</td>
          <td style="padding: 10px;">{{ item.split(':', 1)[1] }}</td>
        </tr>
        {% endfor %}
      </table>
     <details>
      <summary style="cursor:pointer; color:white;;">Cliquez ici pour voir les détails techniques complets</summary>
      <pre style="background: #f4f4f4; padding: 15px; border: 1px solid #ccc;">{{ result }}</pre>
     </details>
   {% endif %}
</body>
</html>
"""


# Déclare tes templates comme des chaînes de caractères (ou charge des fichiers .html)
PKI_TEMPLATE = "<h1>Page PKI</h1><p>Contenu de la page...</p><a href='/'>Retour</a>"
STATS_TEMPLATE = "<h1>Statistiques</h1><p>...</p><a href='/'>Retour</a>"


# On définit le chemin vers le dossier où se trouve app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


    

@app.route('/pki')
def pki_info():
    contenu = """
    <h2>⚙️ Infrastructure PKI</h2>
    <div class="section"> <h3>Autorité Racine (Root CA)</h3>
        <p><strong>Nom :</strong> MMSD Root CA | <strong>Algorithme :</strong> SHA256 | <strong>État :</strong> Active</p>
        <hr>
        <h3>Autorité Intermédiaire</h3>
        <p><strong>Signée par :</strong> Root CA | <strong>Clé :</strong> 4096 bits</p>
    </div>
"""
    return render_template_string(HTML_TEMPLATE, content=contenu)
    
    
@app.route('/statistiques')
def statistiques():
    # 1. Calcul des données
    all_files = os.listdir(CERTS_DIR) if os.path.exists(CERTS_DIR) else []
    certs = [f for f in all_files if f.endswith('.cert.pem')]
    active = [c for c in certs if get_cert_status(c.replace('.cert.pem', '')) == "✅ Actif"]
    
    # 2. Ton contenu créatif
    contenu = f"""
    <h2>📈 Statistiques PKI</h2>
    <div class="grid">
        <div class="card"><h3>Total Certificats</h3><div class="value">{len(certs)}</div></div>
        <div class="card"><h3>Actifs</h3><div class="value" style="color:green;">{len(active)}</div></div>
        <div class="card"><h3>Révoqués</h3><div class="value" style="color:red;">{len(certs) - len(active)}</div></div>
    </div>
    <div class="section">
        <h3>Dernières activités</h3>
        <p>Certificat le plus récent : <strong>{certs[-1] if certs else 'Aucun'}</strong></p>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=contenu)
    





    
    
@app.route('/delete/<cert_name>')
def delete_cert(cert_name):
    cert_path = os.path.join(CERTS_DIR, f"{cert_name}.cert.pem")
    if os.path.exists(cert_path):
        os.remove(cert_path) # Supprime le fichier physiquement
    return redirect(url_for('index'))
    
    
    
@app.route('/')
def index():
# 1. Calculs
    all_files = os.listdir(CERTS_DIR) if os.path.exists(CERTS_DIR) else []
    certs = []
    for f in [x for x in all_files if x.endswith('.cert.pem')]:
        path = os.path.join(CERTS_DIR, f)
        name = f.replace('.cert.pem', '')
        certs.append({'name': name, 'status': get_cert_status(name), 'serial': get_cert_serial(path)})
    count = len([c for c in certs if c['status'] == "✅ Actif"])
    home_content = """
    

            {% if msg_success %}
                <div class="alert alert-success">✔️ {{ msg_success }}</div>
            {% endif %}
            {% if msg_error %}
                <div class="alert alert-error">❌ {{ msg_error }}</div>
            {% endif %}

            <div class="grid" style="display: flex; justify-content: center; gap: 20px; align-items: center;">
                <div class="card root">
                    <h3>Autorité Racine (Root CA)</h3>
                    <div class="value">Opérationnelle <span class="badge">Niveau 1</span></div>
                </div>
                <div class="card inter">
                    <h3>Autorité Intermédiaire</h3>
                    <div class="value">Opérationnelle <span class="badge" style="background:#dbeafe; color:#1e40af;">Niveau 2</span></div>
                </div>
                
                
                
            </div>

            <div class="section">
                <h2>Générer et Signer un nouveau Certificat Final</h2>
                <form action="/generate" method="POST">
                    <div class="form-group">
                        <label for="cn">Nom de domaine ou Identifiant Client (Common Name) :</label>
                        <input type="text" id="cn" name="cn" placeholder="ex: client1 ou www.serveur.com" required>
                    </div>
                    <button type="submit" class="btn">Générer & Signer l'identité</button>
                </form>
            </div>

            <div class="section">
                <h2>Historique et Révocation des Certificats</h2>
                {% if certs %}
                    <table>
                        
                        
                        <thead>
                            <tr>
                                <th>Nom (CN)</th>
                                <th>Numéro de Série</th> 
                               
                                <th>Actions</th>
                            </tr>
                        </thead>
                        
                        
                        <tbody>
                            {% for cert in certs %}
                            <tr>
                                <td><strong>{{ cert.name }}</strong></td> 
                                
                                <td style="font-family: monospace; color: #475569;">{{ cert.serial }} </td>
                                
                                <td>
                                  <div style="display: flex; gap: 5px; align-items: center;">
                                    <a href="/download/{{ cert.name }}.cert.pem" class="btn btn-download">Télécharger .cert.pem</a>
                                    {% if cert.status == "✅ Actif" %}
                                       <a href="/revoke/{{ cert.name }}.cert.pem" 
                                          class="btn btn-revoke" 
                                          onclick="return confirm('Voulez-vous vraiment révoquer {{ cert.name }} ?');">
                                          Révoquer
                                       </a>
                                    {% else %}
                                       <button class="btn" style="background: #64748b; cursor: not-allowed;" disabled>
                                         Déjà révoqué
                                       </button>
                                      
                                  
                                    {% endif %}
                                    
                                    
                                    
                                     </div>
                                    
                                    
                                </td>
                            </tr>
                           {% endfor %}
                        </tbody>
                    </table>
                {% else %}
                    <p style="color: #64748b; font-style: italic;">Aucun certificat n'a encore été émis.</p>
                {% endif %}
                   
            </div>
        </div>
        """
    
    return render_custom_page(home_content, certs=certs, count_active=count)
   
    
@app.route('/generate', methods=['POST'])
def generate_cert():
    common_name = request.form.get('cn').strip()
    if not common_name:
        return redirect(url_for('index', error="Le nom ne peut pas être vide."))

    # Alignement complet sur vos extensions (.key.pem, .csr.pem, .cert.pem) et sous-dossiers
    key_file = os.path.join(CERTS_DIR, f"{common_name}.key.pem")
    csr_file = os.path.join(CSR_DIR, f"{common_name}.csr.pem")
    crt_file = os.path.join(CERTS_DIR, f"{common_name}.cert.pem")
    
    try:
        # 1. Génération de la clé privée
        subprocess.run(["openssl", "genrsa", "-out", key_file, "2048"], check=True)
        
        # 2. Création du CSR automatique avec AJOUT REQUIS DE LA REGION (ST=...)
        subj = f"/C=MA/ST=Tangier/L=Tangier/O=Master-MMSD/OU=MMSD_Master/CN={common_name}"
        subprocess.run(["openssl", "req", "-new", "-key", key_file, "-out", csr_file, "-subj", subj], check=True)
        
        # 3. Signature par l'Autorité Intermédiaire
        config_path = os.path.join(INTER_CA_DIR, "openssl-intermediate.cnf")
        cmd_sign = [
            "openssl", "ca", "-config", config_path,
            "-days", "375", "-notext", "-md", "sha256",
            "-in", csr_file, "-out", crt_file, "-batch"
        ]
        subprocess.run(cmd_sign, check=True)
        
        return redirect(url_for('index', success=f"Certificat pour '{common_name}' généré et signé avec succès !"))
    except subprocess.CalledProcessError as e:
        return redirect(url_for('index', error=f"Erreur OpenSSL lors de la génération."))

@app.route('/download/<filename>')
def download_file(filename):
    # Permet de télécharger depuis le sous-dossier certs/
    return send_from_directory(CERTS_DIR, filename, as_attachment=True)

@app.route('/revoke/<filename>')
def revoke_cert(filename):
    crt_path = os.path.join(CERTS_DIR, filename)
    config_path = os.path.join(INTER_CA_DIR, "openssl-intermediate.cnf")
    
    try:
        # On exécute la révocation OpenSSL
        cmd_revoke = ["openssl", "ca", "-config", config_path, "-revoke", crt_path, "-batch"]
        subprocess.run(cmd_revoke, check=True)
        
        # ON NE SUPPRIME PLUS LE FICHIER AVEC os.remove()
        # Le fichier reste dans le dossier, donc il restera dans l'historique
        
        return redirect(url_for('index', success=f"Certificat {filename} révoqué avec succès !"))
    except subprocess.CalledProcessError:
        return redirect(url_for('index', error="Erreur lors de la révocation."))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
