CAREERMATCH AI — Version 2
==========================

Lancer l'application
1. Installer Python 3.10 ou plus récent.
2. Ouvrir un terminal dans ce dossier.
3. Exécuter : pip install -r requirements.txt
4. Exécuter : streamlit run app.py

Fonctionnement
- Accueil en français, thème pastel violet.
- Questionnaire : type MBTI (ou « Je ne sais pas »), matière préférée, loisir préféré.
- Analyse et proposition d'un métier principal + cinq alternatives.
- Dernière question : profession que la personne aimerait exercer.
- Le choix est enregistré localement dans careermatch_feedback.db et peut apporter un léger
  signal aux recommandations futures pour les personnes ayant la même matière et le même loisir.
- Le MBTI est traité comme un indice exploratoire, pas comme un test scientifique d'aptitude.

Catalogue de métiers
Le fichier metiers.csv fourni est un catalogue de démonstration, pas la totalité des métiers du monde.
Pour l'enrichir, utilisez le panneau Administration (barre latérale) et importez un CSV contenant
exactement ces colonnes :
metier,domaine,matieres,hobbies,styles,missions,environnement

Les valeurs multiples dans matieres, hobbies et styles doivent être séparées par un point-virgule.
Pour intégrer des catalogues publics comme ESCO ou O*NET, il faut d'abord transformer leurs
colonnes en ce format, traduire/normaliser les intitulés et fusionner les doublons et synonymes.
Ne comptez pas les synonymes comme des professions distinctes.

Important pour le déploiement
SQLite enregistre les réponses sur le disque de l'instance. Sur certains hébergements cloud,
les fichiers locaux peuvent être réinitialisés lors d'un redéploiement ou d'un redémarrage.
Pour conserver les réponses durablement et collecter des données entre utilisateurs, connecter
une base de données hébergée (par exemple PostgreSQL/Supabase) avec information claire aux utilisateurs,
consentement approprié et règles de confidentialité.
