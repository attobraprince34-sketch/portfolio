"""Loads the initial content. Does nothing once a profile exists, so admin edits are safe."""

import os
from datetime import date

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import CvLine, Experience, Profile, Project, Skill, SkillCategory

GITHUB = "https://github.com/attobraprince34-sketch"

# name, colour, skills ("*" marks a main skill), summary
SKILLS = [
    (
        "Front-end",
        "#ff8a66",
        "*React *Next.js *TypeScript JavaScript Tailwind_CSS Three.js GSAP HTMX PWA HTML_et_CSS",
        "Des interfaces rapides, animées et utilisables sur un petit téléphone, même quand le "
        "réseau est faible.",
    ),
    (
        "Back-end",
        "#ffb52e",
        "*Python *Django Django_REST_Framework FastAPI Celery Java API_REST",
        "Les règles du métier, les droits d'accès et des API claires, testées et documentées.",
    ),
    (
        "Données",
        "#8cc4f5",
        "*PostgreSQL SQL_Server Redis Modélisation_SQL",
        "Des modèles solides et des requêtes qui restent rapides quand les tables grossissent.",
    ),
    (
        "Déploiement",
        "#e9e4d8",
        "Docker Git GitHub_Actions pytest",
        "Tests automatiques, conteneurs et mise en ligne, pour livrer souvent sans casser.",
    ),
    (
        "Réseaux et sécurité",
        "#86d6b0",
        "Réseau_informatique Sécurité_réseau Fortinet Cisco Windows_Server Netmiko",
        "J'y suis formé : je comprends ce qui se passe sous l'application et je la protège.",
    ),
    ("IA", "#c9b3f2", "Intégration_de_LLM OCR", ""),
]

STEPS = [
    dict(
        title="Développeur back-end",
        organization="MG DIGITAL PLUS",
        contract="Temps plein",
        location="Abidjan, à distance",
        start=date(2026, 11, 1),
        description="Conception et implémentation de la logique métier\n"
        "Refonte d'un backend existant avec une nouvelle architecture\n"
        "Développement et maintenance d'API REST",
    ),
    dict(
        title="Développeur full-stack",
        organization="SynapsTIC",
        contract="Stage",
        location="Abidjan, à distance",
        start=date(2026, 8, 1),
        end=date(2026, 11, 1),
        description="Développement d'applications web complètes avec React, Django et PostgreSQL\n"
        "Création et documentation d'une API REST\n"
        "Mise en ligne des applications et travail en équipe avec Git et GitHub",
    ),
    dict(
        title="Support IT",
        organization="EUROLAIT",
        contract="Stage",
        location="Yopougon, Abidjan",
        start=date(2026, 7, 1),
        end=date(2026, 8, 1),
        description="Assistance aux utilisateurs et résolution des incidents techniques\n"
        "Installation et dépannage des postes, imprimantes et équipements réseau\n"
        "Participation à la migration du réseau vers un nouveau serveur et à la configuration "
        "des pare-feux",
    ),
    dict(
        title="Formateur en réseau informatique",
        organization="Indépendant",
        contract="Freelance",
        location="Abidjan",
        start=date(2026, 1, 1),
        end=date(2026, 4, 1),
        description="Création de réseaux LAN et WAN avec les apprenants sous Cisco Packet Tracer\n"
        "Accompagnement sur des projets concrets, dont la mise en place de pare-feux",
    ),
    dict(
        kind="education",
        title="Licence en sciences informatiques",
        organization="Université internationale des sciences et technologies d'Abidjan (UIST)",
        start=date(2024, 9, 1),
        end=date(2027, 7, 1),
    ),
    dict(
        kind="education",
        title="Baccalauréat série D",
        organization="Lycée moderne d'Aboisso",
        start=date(2023, 9, 1),
        end=date(2024, 7, 1),
    ),
]

CV_LINES = [
    ("certification", "Fortinet NSE 1"),
    ("certification", "Python for AI (Udemy)"),
    ("certification", "Cisco CCNA, en préparation"),
    ("language", "Français : courant"),
    ("language", "Anglais : intermédiaire, documentation technique"),
    ("interest", "Création de contenus sur le développement et les réseaux (TikTok)"),
    ("interest", "Communauté Python de Côte d'Ivoire"),
    ("interest", "Automatisation réseau"),
    ("interest", "Intelligence artificielle"),
]

ON_CV = {
    "Kora": "Bibliothèque Django publiée sur PyPI : tableau de bord, recherche rapide et exports "
    "pour l'administration d'un site.",
    "Orea": "Application pour retrouver les pièces d'identité perdues à Abidjan : lecture "
    "automatique (OCR), points relais et retrait par QR code. Next.js et FastAPI.",
    "BARA'CHAP": "Mise en relation entre clients et réparateurs, installable sur téléphone. "
    "React, FastAPI et PostgreSQL. Projet d'équipe, bientôt en ligne.",
    "PI-SPI": "Passerelle entre un logiciel bancaire et le système de paiement instantané de la "
    "BCEAO. Django, SQL Server et Celery.",
}

ATTOVISIO_SNIPPET = """\
from attovisio import Tracer, tell

@Tracer.trace
def division(a, b):
    return a / b

division(8, 2)
print(tell())

# La fonction « division » a été appelée
# avec les arguments {'a': '8', 'b': '2'}.
# La fonction « division » a terminé
# et a renvoyé 4.0 en 0.012 ms."""

PROJECTS = [
    dict(
        name="Kora",
        tagline="L'admin Django, moderne et sans configuration.",
        description="Une ligne dans INSTALLED_APPS, et l'administration gagne un nouveau thème, un "
        "tableau de bord, une palette de commandes, des exports Excel et des listes rapides sur "
        "les grandes tables. Ce portfolio est administré avec Kora.",
        role="Bibliothèque open source, publiée sur PyPI",
        stack="Python, Django, JavaScript",
        image="kora.png",
        color="#2347c5",
        repo_url=f"{GITHUB}/kora",
        live_url="https://attobraprince34-sketch.github.io/kora/",
        featured=True,
    ),
    dict(
        name="Orea",
        tagline="Retrouver sa pièce d'identité perdue à Abidjan.",
        description="Celui qui trouve une pièce la photographie : l'application la lit, floute les "
        "données sensibles et propose un point relais. Le propriétaire est prévenu, prouve son "
        "identité et la récupère avec un QR code unique.",
        role="Projet de classe",
        stack="Next.js, TypeScript, Three.js, FastAPI, OCR",
        image="orea.png",
        mobile_image="orea-mobile.png",
        color="#0f5c47",
        repo_url=f"{GITHUB}/orea",
        featured=True,
    ),
    dict(
        name="BARA'CHAP",
        tagline="Un besoin de réparation, un prestataire qui répond.",
        description="On expose son besoin, la plateforme le propose aux prestataires qui font ce "
        "service, partout en Côte d'Ivoire. L'application s'installe sur le téléphone et "
        "continue de fonctionner quand le réseau est faible.",
        role="Projet d'équipe",
        stack="React, TypeScript, PWA, FastAPI, PostgreSQL",
        image="barachap.png",
        mobile_image="barachap-mobile.png",
        color="#d3221b",
        status="Bientôt en ligne",
        featured=True,
    ),
    # The client is deliberately not named.
    dict(
        name="PI-SPI",
        tagline="Le paiement instantané de la BCEAO, branché sur un logiciel bancaire.",
        description="Une passerelle entre les comptes d'une institution et la plateforme de "
        "paiement instantané de l'UEMOA : demandes de paiement, QR codes, paiements sortants et "
        "retours de fonds. Une opération rejouée n'est jamais comptée deux fois.",
        role="Projet professionnel",
        stack="Python, Django, SQL Server, Celery, Docker",
        flow="L'agent saisit l'alias du client et le montant\n"
        "Le client valide sur son téléphone\n"
        "PI-SPI confirme : le paiement est irrévocable\n"
        "La passerelle vérifie l'opération à la source\n"
        "Le compte est crédité, une seule fois",
        color="#8cc4f5",
        status="Code privé",
        featured=True,
    ),
    dict(
        name="AttoVisio",
        tagline="Rend visibles les actions invisibles d'un programme.",
        description="Une bibliothèque qui observe les appels de fonctions, les fichiers, le réseau "
        "et les ressources, puis raconte ce qui s'est passé en français ou dans un rapport HTML. "
        "Aucune dépendance obligatoire.",
        role="Bibliothèque open source, publiée sur PyPI",
        stack="Python",
        snippet=ATTOVISIO_SNIPPET,
        color="#ffb52e",
        repo_url=f"{GITHUB}/attovisio",
        live_url="https://pypi.org/project/attovisio/",
        featured=True,
    ),
    dict(
        name="WebGuard IDS",
        tagline="Détection d'intrusions web assistée par IA, à partir des logs applicatifs.",
        description="Import et anonymisation des logs, classification par un modèle de langage, "
        "alertes et tableau de bord.",
        role="Projet de soutenance",
        stack="FastAPI, React, TypeScript, API Groq",
        color="#e9b8d0",
        repo_url=f"{GITHUB}/projet_soutenance",
    ),
    dict(
        name="SecuScan",
        tagline="Audit de sécurité d'un dépôt Git à partir de son URL.",
        description="Un score global, des alertes classées par gravité et un tableau de bord. "
        "L'analyse s'appuie sur AttoVisio.",
        stack="Django REST Framework, React, Tailwind CSS",
        color="#86d6b0",
        repo_url=f"{GITHUB}/SecuScan",
    ),
    dict(
        name="BENMS",
        tagline="Marketplace de terrains et de véhicules.",
        description="Annonces, messagerie, gestion des utilisateurs et statistiques.",
        stack="Django, PostgreSQL, React, Tailwind CSS",
        image="benms.jpg",
        color="#ff8a66",
    ),
    dict(
        name="DigitalCouture",
        tagline="Les couturiers et leurs modèles, en ligne.",
        description="Catalogue de modèles, profils de couturiers et recherche.",
        stack="Django, Django REST Framework, JavaScript, Bootstrap",
        image="digitalcouture.jpg",
        color="#c9b3f2",
        repo_url=f"{GITHUB}/projet-django-couture",
    ),
]


def attach(instance, field: str, filename: str) -> None:
    with (settings.BASE_DIR / "seed" / filename).open("rb") as handle:
        getattr(instance, field).save(filename, File(handle), save=True)


class Command(BaseCommand):
    help = "Charge le contenu initial du portfolio (sans effet s'il existe déjà)."

    @transaction.atomic
    def handle(self, *args, **options):
        if Profile.objects.exists():
            self.stdout.write("Contenu déjà présent : rien n'a été modifié.")
            return

        profile = Profile.objects.create(
            first_name="Prince",
            last_name="Attobra",
            title="Développeur full-stack",
            location="Abidjan, Côte d'Ivoire",
            intro="Je conçois des produits web complets : l'interface, l'API, la base de données "
            "et la mise en ligne.",
            statement="Une bonne application se voit à l'écran et se joue derrière. Je m'occupe "
            "des deux : des interfaces vivantes, des API solides, des données bien rangées. "
            "Et je publie mes outils en open source.",
            email="attobraprince34@gmail.com",
            phone=os.environ.get("CV_PHONE", ""),  # never in the public repository
            cv_name="Attobra Prince Aman Junior",
            cv_summary="Développeur full-stack junior, je conçois des applications web complètes : "
            "interfaces en React et Next.js, API en Python avec Django et FastAPI, bases "
            "PostgreSQL et déploiement avec Docker. Mon passage par le réseau et le support IT "
            "m'a appris à construire des outils fiables, que les utilisateurs comprennent.",
            github=GITHUB,
            linkedin="https://www.linkedin.com/in/prince-attobra-77513a382/",
            tiktok="https://www.tiktok.com/@prince_attobra",
        )
        attach(profile, "photo", "profil.png")
        attach(profile, "cv_photo", "cv-photo.jpg")

        for i, (section, text) in enumerate(CV_LINES, 1):
            CvLine.objects.create(section=section, text=text, order=i * 10)

        for i, (name, color, skills, summary) in enumerate(SKILLS, 1):
            category = SkillCategory.objects.create(
                name=name, color=color, summary=summary, order=i * 10
            )
            for j, raw in enumerate(skills.split(), 1):
                Skill.objects.create(
                    name=raw.lstrip("*").replace("_", " "),
                    core=raw.startswith("*"),
                    category=category,
                    order=j * 10,
                )

        for step in STEPS:
            Experience.objects.create(**step)

        for i, data in enumerate(PROJECTS, 1):
            images = {f: data[f] for f in ("image", "mobile_image") if f in data}
            fields = {k: v for k, v in data.items() if k not in images}
            project = Project.objects.create(
                order=i * 10,
                on_cv=fields["name"] in ON_CV,
                cv_text=ON_CV.get(fields["name"], ""),
                **fields,
            )
            for field, filename in images.items():
                attach(project, field, filename)

        self.stdout.write(self.style.SUCCESS("Contenu initial chargé."))
