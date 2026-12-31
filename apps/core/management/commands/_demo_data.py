"""Static demo dataset used by the ``seed_demo_data`` command (French, no network/LLM)."""

CANDIDATE = {
    'title': 'Développeuse fullstack Python / Angular',
    'summary': (
        "Développeuse fullstack avec 7 ans d'expérience sur des produits SaaS. "
        "À l'aise sur les API Django REST et les interfaces Angular, attentive à la qualité "
        "et à l'accompagnement des équipes."
    ),
    'years_of_experience': 7,
    'seniority': 'senior',
    'main_skills': ['Python', 'Django', 'Django REST Framework', 'Angular', 'TypeScript', 'PostgreSQL'],
    'secondary_skills': ['Docker', 'Redis', 'CI/CD', 'Tests automatisés'],
    'industries': ['SaaS', 'Fintech', 'E-commerce'],
    'preferred_locations': ['Paris', 'Lyon', 'Télétravail'],
    'remote_preference': 'hybrid',
    'target_salary_min': 55000,
    'target_salary_max': 70000,
    'linkedin_url': 'https://www.linkedin.com/in/demo-candidate',
    'github_url': 'https://github.com/demo-candidate',
}

# (title, seniority, domain, required, nice_to_have, extracted_extra)
OFFERS = [
    ('Développeur Python Django', 'mid', 'SaaS', ['Python', 'Django', 'PostgreSQL'], ['Docker', 'Redis'], ['Git']),
    ('Développeuse fullstack Angular / Django', 'senior', 'Fintech', ['Angular', 'TypeScript', 'Django'], ['Docker', 'CI/CD'], ['REST']),
    ('Lead Developer Backend Python', 'senior', 'E-commerce', ['Python', 'Django REST Framework', 'PostgreSQL', 'Architecture'], ['Kubernetes', 'AWS'], ['Management']),
    ('Développeur Frontend Angular', 'junior', 'Média', ['Angular', 'TypeScript'], ['RxJS'], ['HTML', 'CSS']),
    ('Ingénieur logiciel backend (Python)', 'mid', 'Santé', ['Python', 'FastAPI', 'SQL'], ['Docker'], ['Git']),
    ('Tech Lead fullstack — plateforme de paiement en ligne à forte volumétrie et exigences de conformité PSD2', 'senior', 'Fintech', ['Python', 'Angular', 'PostgreSQL', 'Sécurité'], ['Kafka', 'AWS', 'Terraform'], ['Leadership']),
    ('Développeur Django junior', 'junior', 'Éducation', ['Python', 'Django'], [], []),
    ('Développeuse Angular confirmée', 'mid', 'Assurance', ['Angular', 'TypeScript', 'NgRx'], ['Cypress'], ['Agile']),
    ('Ingénieur DevOps / Backend', 'senior', 'Industrie', ['Python', 'Docker', 'CI/CD', 'Linux'], ['Ansible', 'Prometheus'], ['Bash']),
    ('Architecte logiciel Python', 'senior', 'Énergie', ['Python', 'Architecture', 'PostgreSQL', 'Microservices'], ['Kubernetes'], ['Documentation']),
    ('Développeur fullstack TypeScript / Node.js', 'mid', 'E-commerce', ['TypeScript', 'Node.js', 'Angular'], ['GraphQL'], ['REST']),
    ('Data engineer Python', 'mid', 'Logistique', ['Python', 'SQL', 'Airflow'], ['Spark', 'dbt'], ['Pandas']),
]

COMPANIES = [
    'Nuage Studio', 'Atelier Numérique', 'Lumio', 'Vertigo Tech', 'BleuMarine Software',
    'Kairos', 'Octave', 'Fabrique du Web', 'Helios Systems', 'Pixel & Co',
]
LOCATIONS = ['Paris', 'Lyon', 'Nantes', 'Bordeaux', 'Lille', 'Toulouse', 'Remote (France)']
REMOTE_POLICIES = ['Télétravail complet', 'Hybride (2 jours)', 'Hybride (3 jours)', 'Sur site']
CONTRACTS = ['CDI', 'CDI', 'CDD', 'Freelance']
SOURCES = ['LinkedIn', 'HelloWork', 'Other']

RED_FLAGS = [
    'Description du poste très vague',
    'Fourchette de salaire non communiquée',
    'Nombreuses responsabilités pour un seul poste',
    'Astreintes évoquées sans précision',
]

DESCRIPTION_PARAGRAPHS = [
    "Au sein d'une équipe produit de {team} personnes, vous participez à la conception et à l'évolution de notre plateforme.",
    "Vos missions : développer de nouvelles fonctionnalités, améliorer la qualité du code et participer aux revues.",
    "Environnement technique : {skills}.",
    "Nous offrons une équipe bienveillante, des horaires flexibles et un budget formation annuel.",
]

STRENGTHS = [
    'Excellente maîtrise de la stack principale',
    "Expérience pertinente dans le secteur",
    'Niveau de séniorité aligné avec le poste',
    "Localisation compatible avec vos préférences",
]
WEAKNESSES = [
    "Peu d'expérience sur certains outils cités",
    'Fourchette de salaire potentiellement inférieure à la cible',
    'Poste plus orienté management que prévu',
]
RECOMMENDATIONS = [
    "Mettre en avant vos projets Django et Angular dans la candidature",
    "Préparer des exemples concrets d'architecture et de tests",
    "Se renseigner sur la culture technique de l'entreprise",
]

# status -> (notes, next_action)
STATUS_TEXT = {
    'SAVED': ("Offre intéressante, à relire avant de postuler.", 'Adapter le CV'),
    'APPLIED': ("Candidature envoyée via le site de l'entreprise.", 'Relancer dans une semaine'),
    'INTERVIEWED': ("Premier entretien RH passé, retour positif.", "Préparer l'entretien technique"),
    'REJECTED': ("Refus reçu après entretien : profil jugé trop senior.", None),
    'OFFER': ("Proposition reçue, négociation en cours.", 'Répondre avant vendredi'),
}
