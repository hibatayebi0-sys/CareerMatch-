import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="CareerMatch AI", page_icon="💜", layout="wide", initial_sidebar_state="collapsed")

ROOT = Path(__file__).parent
DATA = ROOT / "metiers.csv"
DB = ROOT / "careermatch_feedback.db"

MBTI = ["Je ne sais pas", "INTJ","INTP","ENTJ","ENTP","INFJ","INFP","ENFJ","ENFP",
        "ISTJ","ISFJ","ESTJ","ESFJ","ISTP","ISFP","ESTP","ESFP"]
MATIERES = ["Mathématiques","Sciences","Physique","Chimie","SVT","Informatique",
            "Arts plastiques","Langues","Littérature","Histoire","Géographie",
            "Économie","Psychologie","Technologie","Éducation physique"]
HOBBIES = ["Photographie","Dessin","Lecture","Programmation","Animaux","Nature",
           "Sport","Voyages","Écriture","Musique","Jeux vidéo","Recherche",
           "Observation","Réseaux sociaux","Décoration","Robotique","Expériences",
           "Écoute","Création","Randonnée","Communication","Organisation","Cuisine",
           "Bricolage","Jardinage","Mode","Bénévolat"]

REQUIRED_COLUMNS = ["metier","domaine","matieres","hobbies","styles","missions","environnement"]

def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            mbti TEXT, matiere TEXT, hobby TEXT,
            metier_souhaite TEXT
        )
        """)

def save_preference(profile, desired_job):
    with sqlite3.connect(DB) as conn:
        conn.execute(
            "INSERT INTO preferences(created_at, mbti, matiere, hobby, metier_souhaite) VALUES(?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), profile["mbti"],
             profile["matiere"], profile["hobby"], desired_job.strip())
        )

def load_preferences():
    with sqlite3.connect(DB) as conn:
        return pd.read_sql_query("SELECT * FROM preferences", conn)

def load_jobs():
    data = pd.read_csv(DATA).fillna("")
    # A standardized CSV uploaded by the project owner can extend/replace the starter list.
    if "jobs_override" in st.session_state and st.session_state.jobs_override is not None:
        uploaded = st.session_state.jobs_override.copy().fillna("")
        if all(c in uploaded.columns for c in REQUIRED_COLUMNS):
            data = uploaded[REQUIRED_COLUMNS]
    for col in REQUIRED_COLUMNS:
        if col not in data.columns:
            data[col] = ""
    return data[REQUIRED_COLUMNS].drop_duplicates(subset=["metier"]).reset_index(drop=True)

def norm(value):
    return str(value).strip().lower()

def calculate_recommendations(df, profile):
    mbti, matiere, hobby = profile["mbti"], profile["matiere"], profile["hobby"]
    mbti_styles = {
        "I": {"autonome","analytique","curieux"},
        "E": {"relationnel","collaboratif","dynamique","leadership"},
        "N": {"creatif","curieux"}, "S": {"organise","logique"},
        "T": {"analytique","logique"}, "F": {"empathique","relationnel"},
        "J": {"organise","leadership"}, "P": {"flexible","autonome","curieux"}
    }
    style_words = set()
    if mbti != "Je ne sais pas":
        for letter in mbti:
            style_words |= mbti_styles.get(letter, set())

    corpus = (df["domaine"].astype(str) + " " + df["matieres"].astype(str) + " " +
              df["hobbies"].astype(str) + " " + df["styles"].astype(str) + " " +
              df["missions"].astype(str)).tolist()
    vectorizer = TfidfVectorizer(ngram_range=(1,2), strip_accents="unicode")
    matrix = vectorizer.fit_transform(corpus)
    query = f"{matiere} {hobby} {' '.join(style_words)}"
    semantic = cosine_similarity(vectorizer.transform([query]), matrix).ravel()

    history = load_preferences()
    # Learning from prior choices: a small, transparent boost for careers previously
    # selected by people with the same subject + hobby (not a claim of model training).
    history_counts = {}
    if not history.empty:
        same_interest = history[
            (history["matiere"].map(norm) == norm(matiere)) &
            (history["hobby"].map(norm) == norm(hobby))
        ]
        history_counts = same_interest["metier_souhaite"].map(norm).value_counts().to_dict()

    scored = []
    for i, row in df.iterrows():
        subjects = [norm(x) for x in str(row["matieres"]).split(";")]
        hobbies = [norm(x) for x in str(row["hobbies"]).split(";")]
        job_styles = {norm(x) for x in str(row["styles"]).split(";")}
        subject_match = any(norm(matiere) in x or x in norm(matiere) for x in subjects if x)
        hobby_match = any(norm(hobby) in x or x in norm(hobby) for x in hobbies if x)
        style_match = len(style_words & job_styles) / max(len(style_words), 1) if style_words else 0
        history_boost = min(history_counts.get(norm(row["metier"]), 0) * 0.015, 0.06)
        score = (0.34 * float(subject_match) + 0.34 * float(hobby_match) +
                 0.14 * style_match + 0.18 * float(semantic[i]) + history_boost)
        scored.append({"score": score, "index": i, "subject": subject_match,
                       "hobby": hobby_match, "style": style_match})
    return sorted(scored, key=lambda x: x["score"], reverse=True)

init_db()
df = load_jobs()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&family=Playfair+Display:ital,wght@1,600&display=swap');
:root{--lav:#eee7ff;--purple:#7650cf;--deep:#282044;--cream:#fffafd;--pink:#f8e9f4}
html,body,[class*="css"]{font-family:'Nunito',sans-serif}
.stApp{background:linear-gradient(160deg,#fbf7ff 0%,#f2edff 52%,#fff9fc 100%);color:var(--deep)}
.block-container{max-width:1050px;padding-top:2rem;padding-bottom:3rem}
header[data-testid="stHeader"]{background:transparent}
#MainMenu,footer{visibility:hidden}
.hero{background:linear-gradient(135deg,#fffaff,#eee7ff);border:1px solid #e3d7ff;border-radius:30px;padding:2.2rem 2rem;text-align:center;box-shadow:0 12px 35px #7650cf12}
.logo{font-size:1rem;font-weight:900;letter-spacing:.08em;color:#7650cf}
.hero h1{font-size:clamp(2.2rem,5vw,3.8rem);font-weight:900;color:#282044;margin:.45rem 0}
.hero h1 span{color:#7650cf}
.tagline{font-family:'Playfair Display',serif;font-style:italic;font-size:clamp(1.2rem,3vw,1.8rem);color:#59418d}
.sub{color:#776b91;font-size:1.05rem;max-width:680px;margin:.7rem auto 0}
.pill{display:inline-block;background:#f0eaff;border:1px solid #e3d7ff;border-radius:999px;padding:.45rem .9rem;color:#7650cf;font-weight:800;margin:.2rem}
.panel{background:#ffffffc9;border:1px solid #e6dcf8;border-radius:24px;padding:1.25rem 1.4rem;box-shadow:0 8px 24px #7650cf0d}
.step{color:#7650cf;font-weight:900;font-size:.9rem;letter-spacing:.08em}
.result{background:linear-gradient(135deg,#fff,#f2edff);border:1px solid #e3d7ff;border-radius:22px;padding:1.3rem;margin:.6rem 0}
.small{color:#817596;font-size:.88rem}
div.stButton>button,div.stFormSubmitButton>button{border-radius:999px;border:0;background:linear-gradient(90deg,#7650cf,#9475e5);color:white;font-weight:900;padding:.78rem 1.4rem;box-shadow:0 7px 18px #7650cf35}
div.stButton>button:hover,div.stFormSubmitButton>button:hover{background:linear-gradient(90deg,#6841c2,#8663dc);color:white;border:0}
div[data-baseweb="select"]>div{border-radius:14px!important;border-color:#ded2f5!important;background:#fff}
.stProgress>div>div>div>div{background:#8b6bd7}
</style>
""", unsafe_allow_html=True)

def go(page):
    st.session_state.page = page
    st.rerun()

if "page" not in st.session_state:
    st.session_state.page = "home"

if st.session_state.page == "home":
    st.markdown("""
    <div class="hero">
      <div class="logo">✦ CAREERMATCH AI ✦</div>
      <h1>Découvrez le métier<br><span>qui vous correspond !</span></h1>
      <div class="tagline">Et si votre avenir commençait par mieux vous connaître ?</div>
      <p class="sub">Quelques réponses pour explorer des métiers qui ressemblent à votre personnalité, à vos matières préférées et à vos passions.</p>
      <div style="margin-top:1.2rem">
        <span class="pill">♡ Votre personnalité</span>
        <span class="pill">✿ Vos matières</span>
        <span class="pill">✧ Vos passions</span>
      </div>
    </div>
    """, unsafe_allow_html=True)
    c1,c2,c3 = st.columns([1,1.5,1])
    with c2:
        img = ROOT / "assets" / "accueil_reference.png"
        if img.exists():
            st.image(str(img), use_container_width=True)
        st.markdown("<div class='small' style='text-align:center'>Explorez • Découvrez • Imaginez votre avenir</div>", unsafe_allow_html=True)
        if st.button("💜  Découvrir mon métier idéal  →", use_container_width=True):
            go("quiz")
    st.markdown("<p class='small' style='text-align:center;margin-top:1.5rem'>Une expérience d’orientation positive, simple et personnalisée.</p>", unsafe_allow_html=True)

elif st.session_state.page == "quiz":
    st.markdown("<div class='logo'>✦ CAREERMATCH AI</div><h1 style='color:#282044'>Apprenons à vous connaître 💜</h1><p class='sub' style='margin-left:0'>Répondez à ces trois petites questions. Il n’y a pas de mauvaise réponse !</p>", unsafe_allow_html=True)
    st.progress(0.33, text="Votre profil • 3 questions")
    with st.form("profile_form"):
        st.markdown("<div class='panel'><div class='step'>QUESTION 1 / 3</div><h3>Quel est votre type de personnalité ?</h3><p class='small'>Choisissez votre type MBTI si vous le connaissez.</p></div>", unsafe_allow_html=True)
        mbti = st.selectbox("Type MBTI", MBTI, index=0)
        st.markdown("<div class='panel'><div class='step'>QUESTION 2 / 3</div><h3>Quelle est votre matière préférée ?</h3></div>", unsafe_allow_html=True)
        matiere = st.selectbox("Matière", MATIERES)
        st.markdown("<div class='panel'><div class='step'>QUESTION 3 / 3</div><h3>Quel est votre loisir préféré ?</h3></div>", unsafe_allow_html=True)
        hobby = st.selectbox("Loisir", HOBBIES)
        submitted = st.form_submit_button("✨ Analyser mon profil", use_container_width=True)
    if st.button("← Retour à l’accueil"):
        go("home")
    if submitted:
        st.session_state.profile = {"mbti":mbti,"matiere":matiere,"hobby":hobby}
        go("results")

elif st.session_state.page == "results":
    p = st.session_state.get("profile")
    if not p:
        go("quiz")
    scored = calculate_recommendations(df, p)
    if not scored:
        st.warning("La base de données ne contient pas encore de métiers.")
        st.stop()
    first = scored[0]
    row = df.iloc[first["index"]]
    st.markdown("<div class='logo'>✦ CAREERMATCH AI</div><h1 style='color:#282044'>Votre univers professionnel 💜</h1>", unsafe_allow_html=True)
    st.markdown(f"<div class='result'><div class='step'>VOTRE PROFIL</div><b>Personnalité :</b> {p['mbti']} &nbsp; • &nbsp; <b>Matière :</b> {p['matiere']} &nbsp; • &nbsp; <b>Loisir :</b> {p['hobby']}</div>", unsafe_allow_html=True)
    st.markdown("<div class='step'>NOTRE PREMIÈRE SUGGESTION</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='result'><h2 style='color:#7650cf;margin:0'>🌟 {row['metier']}</h2><b>{row['domaine']}</b><p>{row['missions']}</p><p class='small'>Environnement : {row['environnement']}</p></div>", unsafe_allow_html=True)
    st.markdown("### Pourquoi ce métier ?")
    reasons = []
    if first["subject"]: reasons.append(f"Il est lié à votre matière préférée : **{p['matiere']}**.")
    if first["hobby"]: reasons.append(f"Il peut faire appel à votre loisir : **{p['hobby'].lower()}**.")
    if first["style"] > 0: reasons.append("Son style de travail présente des points communs avec les préférences associées à votre type MBTI.")
    if not reasons: reasons.append("Il présente une proximité avec plusieurs éléments de votre profil.")
    for reason in reasons:
        st.markdown(f"- {reason}")
    st.caption("Le MBTI est utilisé comme indice exploratoire, et non comme mesure scientifique de l’aptitude ou de la réussite professionnelle.")
    st.markdown("### 5 autres métiers à explorer")
    for rank, item in enumerate(scored[1:6], 1):
        alt = df.iloc[item["index"]]
        with st.container(border=True):
            st.markdown(f"**{rank}. {alt['metier']}** · {alt['domaine']}")
            st.write(alt["missions"])
            st.progress(min(max(item["score"], 0), 1), text=f"Indice de correspondance exploratoire : {round(item['score']*100)} / 100")
    st.caption("Les scores servent à classer les suggestions dans ce prototype ; ils ne représentent pas une probabilité de réussite.")
    st.divider()
    st.markdown("### Une dernière question 💜")
    st.write("Quelle est la profession que vous aimeriez exercer dans le futur ?")
    all_jobs = sorted(df["metier"].dropna().astype(str).unique().tolist())
    with st.form("future_job_form"):
        desired = st.selectbox("La profession que vous souhaitez", ["Je ne sais pas encore"] + all_jobs)
        custom = st.text_input("Ou écrivez une autre profession (facultatif)")
        save = st.form_submit_button("Envoyer", use_container_width=True)
    if save:
        choice = custom.strip() if custom.strip() else desired
        if choice != "Je ne sais pas encore":
            save_preference(p, choice)
            st.session_state.preference_saved = True
        else:
            st.session_state.preference_saved = True
        go("thanks")
    if st.button("↻ Refaire le questionnaire", use_container_width=True):
        go("quiz")
    if st.button("⌂ Retour à l’accueil"):
        go("home")

elif st.session_state.page == "thanks":
    st.markdown("<div class='hero'><div class='logo'>✦ CAREERMATCH AI ✦</div><h1>Merci pour votre réponse 💜</h1><div class='tagline'>Votre choix nous aide à améliorer les prochaines recommandations.</div></div>", unsafe_allow_html=True)
    st.write("")
    st.caption("Votre réponse est enregistrée dans la base de données locale de cette version.")
    if st.button("Recommencer", use_container_width=True):
        st.session_state.pop("preference_saved", None)
        go("quiz")
    if st.button("Retour à l’accueil", use_container_width=True):
        go("home")

# Project-owner tools: import a larger, standardized profession catalogue.
with st.sidebar:
    st.markdown("### Administration")
    st.caption("Ajouter un catalogue de métiers")
    uploaded = st.file_uploader("Importer un fichier CSV", type=["csv"])
    if uploaded is not None:
        try:
            candidate = pd.read_csv(uploaded).fillna("")
            if all(c in candidate.columns for c in REQUIRED_COLUMNS):
                st.session_state.jobs_override = candidate[REQUIRED_COLUMNS]
                st.success(f"{len(candidate)} métiers chargés pour cette session.")
                st.caption("Les colonnes requises : " + ", ".join(REQUIRED_COLUMNS))
            else:
                st.error("Le fichier doit contenir les colonnes : " + ", ".join(REQUIRED_COLUMNS))
        except Exception as exc:
            st.error(f"Impossible de lire le fichier : {exc}")
    st.caption(f"Catalogue actuel : {len(df)} métiers.")
    st.caption("Pour une version en ligne durable, reliez les préférences à une base de données hébergée.")
