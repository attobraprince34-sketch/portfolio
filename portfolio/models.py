from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

MAX_UPLOAD = 4 * 1024 * 1024
hex_color = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Couleur attendue au format #1a2b3c.")


def validate_upload_size(file) -> None:
    if file.size > MAX_UPLOAD:
        raise ValidationError("L'image dépasse 4 Mo. Réduis-la avant de l'envoyer.")


class StoredFile(models.Model):
    """An uploaded file. Written by DatabaseStorage only."""

    name = models.CharField(max_length=200, unique=True)
    content = models.BinaryField()

    def __str__(self) -> str:
        return self.name


class Ordered(models.Model):
    order = models.PositiveSmallIntegerField(
        "ordre", default=100, help_text="Le plus petit nombre s'affiche en premier."
    )

    class Meta:
        abstract = True
        ordering = ["order", "pk"]


class Profile(models.Model):
    first_name = models.CharField("prénom", max_length=40)
    last_name = models.CharField("nom", max_length=40)
    title = models.CharField("métier", max_length=80)
    location = models.CharField("lieu", max_length=80)
    intro = models.TextField("accroche", help_text="La phrase affichée sous ton nom.")
    statement = models.TextField(
        "texte de présentation", help_text="Le grand texte qui se révèle au défilement."
    )
    photo = models.ImageField(
        "photo",
        upload_to="profil",
        blank=True,
        validators=[validate_upload_size],
        help_text="Carrée, sur fond sombre : elle est transformée en particules.",
    )
    available = models.BooleanField("disponible pour de nouveaux projets", default=False)
    email = models.EmailField("e-mail")
    github = models.URLField("GitHub", blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    tiktok = models.URLField("TikTok", blank=True)
    phone = models.CharField(
        "téléphone", max_length=30, blank=True, help_text="Affiché seulement sur le CV."
    )
    cv_name = models.CharField("nom complet sur le CV", max_length=80, blank=True)
    cv_summary = models.TextField("texte « Profil » du CV", blank=True)
    cv_photo = models.ImageField(
        "photo du CV",
        upload_to="cv",
        blank=True,
        validators=[validate_upload_size],
        help_text="Vide : la photo du site est utilisée.",
    )

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profil"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class SkillCategory(Ordered):
    name = models.CharField("nom", max_length=60, unique=True)
    color = models.CharField("couleur", max_length=7, default="#ffb52e", validators=[hex_color])
    summary = models.TextField(
        "ce que je fais à ce niveau",
        blank=True,
        help_text="Rempli : le domaine devient une couche de la section « De l'écran au serveur ».",
    )

    class Meta(Ordered.Meta):
        verbose_name = "catégorie de compétences"
        verbose_name_plural = "catégories de compétences"

    def __str__(self) -> str:
        return self.name


class Skill(Ordered):
    name = models.CharField("nom", max_length=40, unique=True)
    category = models.ForeignKey(
        SkillCategory, on_delete=models.PROTECT, related_name="skills", verbose_name="catégorie"
    )
    core = models.BooleanField(
        "compétence principale", default=False, help_text="Affichée en plus grand."
    )
    visible = models.BooleanField("visible", default=True)

    class Meta(Ordered.Meta):
        verbose_name = "compétence"

    def __str__(self) -> str:
        return self.name


class Experience(models.Model):
    class Kind(models.TextChoices):
        WORK = "work", "Expérience"
        EDUCATION = "education", "Formation"

    kind = models.CharField("type", max_length=10, choices=Kind.choices, default=Kind.WORK)
    title = models.CharField("intitulé", max_length=100)
    organization = models.CharField("entreprise ou école", max_length=120)
    contract = models.CharField("contrat", max_length=40, blank=True)
    location = models.CharField("lieu", max_length=80, blank=True)
    start = models.DateField("début")
    end = models.DateField("fin", null=True, blank=True, help_text="Vide si c'est en cours.")
    description = models.TextField(
        "description", blank=True, help_text="Une ligne par mission : chacune devient une puce."
    )
    visible = models.BooleanField("visible", default=True)

    class Meta:
        verbose_name = "étape du parcours"
        verbose_name_plural = "parcours"
        ordering = ["-start"]

    def __str__(self) -> str:
        return f"{self.title}, {self.organization}"

    @property
    def description_lines(self) -> list[str]:
        return [line.strip() for line in self.description.splitlines() if line.strip()]

    def clean(self) -> None:
        if self.start and self.end and self.end < self.start:
            raise ValidationError({"end": "La fin doit être après le début."})


class CvLine(Ordered):
    """One bullet in the right-hand column of the CV."""

    class Section(models.TextChoices):
        SOFT = "soft", "Savoir-être"
        CERTIFICATION = "certification", "Certifications"
        LANGUAGE = "language", "Langues"
        INTEREST = "interest", "Centres d'intérêt"

    section = models.CharField("rubrique", max_length=15, choices=Section.choices)
    text = models.CharField("texte", max_length=120)

    class Meta(Ordered.Meta):
        verbose_name = "ligne du CV"
        verbose_name_plural = "CV : certifications, langues, etc."

    def __str__(self) -> str:
        return self.text


class Project(Ordered):
    name = models.CharField("nom", max_length=60, unique=True)
    tagline = models.CharField("en une phrase", max_length=140)
    description = models.TextField("description")
    role = models.CharField("cadre ou rôle", max_length=80, blank=True)
    stack = models.CharField("technologies", max_length=200, help_text="Séparées par des virgules.")
    image = models.ImageField(
        "image", upload_to="projets", blank=True, validators=[validate_upload_size]
    )
    mobile_image = models.ImageField(
        "capture mobile",
        upload_to="projets",
        blank=True,
        validators=[validate_upload_size],
        help_text="Affichée dans un téléphone, devant l'image principale.",
    )
    flow = models.TextField(
        "étapes",
        blank=True,
        help_text="Une étape par ligne. Affichées en schéma animé quand il n'y a pas d'image.",
    )
    snippet = models.TextField(
        "extrait de code", blank=True, help_text="Affiché quand le projet n'a pas d'image."
    )
    color = models.CharField(
        "couleur du panneau", max_length=7, default="#1d2733", validators=[hex_color]
    )
    repo_url = models.URLField("lien du code", blank=True)
    live_url = models.URLField("lien du site", blank=True)
    status = models.CharField(
        "statut", max_length=60, blank=True, help_text="Par exemple : Bientôt en ligne."
    )
    featured = models.BooleanField("à la une", default=False, help_text="Affiché en plein écran.")
    on_cv = models.BooleanField("sur le CV", default=False)
    cv_text = models.TextField(
        "texte sur le CV", blank=True, help_text="Vide : la phrase du projet et ses technologies."
    )
    visible = models.BooleanField("visible", default=True)

    class Meta(Ordered.Meta):
        verbose_name = "projet"

    def __str__(self) -> str:
        return self.name

    @property
    def stack_list(self) -> list[str]:
        return [item.strip() for item in self.stack.split(",") if item.strip()]

    @property
    def flow_steps(self) -> list[str]:
        return [line.strip() for line in self.flow.splitlines() if line.strip()]

    @property
    def ink(self) -> str:
        """Readable text colour on the panel: compares WCAG contrast with both inks."""
        channels = [int(self.color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
        luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
        return "#10151c" if luminance > 0.19 else "#f3f1ec"
