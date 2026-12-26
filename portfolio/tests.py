from datetime import date
from io import BytesIO

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .cv import MIN_SCALE, build_cv, draw
from .models import (
    MAX_UPLOAD,
    Experience,
    Profile,
    Project,
    Skill,
    SkillCategory,
    StoredFile,
    validate_upload_size,
)


def png(size=(2400, 1200)) -> SimpleUploadedFile:
    out = BytesIO()
    Image.new("RGB", size, "#2347c5").save(out, "PNG")
    return SimpleUploadedFile("Ma capture.png", out.getvalue(), "image/png")


class EmptySiteTests(TestCase):
    def test_home_works_without_content(self):
        self.assertEqual(self.client.get("/").status_code, 200)


class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_portfolio", verbosity=0)

    def test_home_shows_visible_content_only(self):
        Project.objects.create(name="Projet masqué", visible=False)
        html = self.client.get("/").content.decode()
        self.assertIn("Kora", html)
        self.assertIn("MG DIGITAL PLUS", html)
        self.assertIn("novembre 2026 – aujourd", html)
        self.assertNotIn("Projet masqué", html)
        self.assertIn("PI-SPI", html)
        self.assertNotIn("DMA-2006", html)

    def test_home_query_count_does_not_grow_with_content(self):
        category = SkillCategory.objects.first()
        Skill.objects.bulk_create(Skill(name=f"S{i}", category=category) for i in range(30))
        with self.assertNumQueries(5):
            self.client.get("/")

    def test_seeding_twice_keeps_admin_edits(self):
        Profile.objects.update(title="Architecte")
        call_command("seed_portfolio", verbosity=0)
        self.assertEqual(Profile.objects.get().title, "Architecte")

    def test_every_seeded_image_is_served(self):
        for project in Project.objects.exclude(image=""):
            response = self.client.get(project.image.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/webp")
            self.assertIn("immutable", response["Cache-Control"])

    def test_unknown_file_is_404(self):
        self.assertEqual(self.client.get("/media/nope.webp").status_code, 404)


class CvTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_portfolio", verbosity=0)
        cls.profile = Profile.objects.get()

    def test_download_and_open(self):
        response = self.client.get("/cv.pdf?telecharger")
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(
            'attachment; filename="CV_Attobra_Prince.pdf"', response["Content-Disposition"]
        )
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertTrue(self.client.get("/cv.pdf")["Content-Disposition"].startswith("inline"))

    def test_phone_is_on_the_cv_only(self):
        self.profile.phone = "+225 00 00 00 00 00"
        self.profile.save()
        self.assertNotContains(self.client.get("/"), self.profile.phone)

    def test_seeded_cv_fits_on_one_page(self):
        self.assertEqual(draw(self.profile, "https://example.com/", MIN_SCALE).pages_count, 1)

    def test_long_content_flows_onto_more_pages(self):
        for i in range(12):
            Experience.objects.create(
                title=f"Poste {i}",
                organization="o",
                start=date(2020, 1, 1),
                description="\n".join(
                    ["Une mission assez longue pour occuper une ligne entière"] * 5
                ),
            )
        self.assertGreater(draw(self.profile, "https://example.com/", MIN_SCALE).pages_count, 1)

    def test_cv_builds_with_minimal_profile(self):
        bare = Profile(first_name="A", last_name="B", title="T", email="a@b.ci")
        self.assertTrue(build_cv(bare, "https://example.com/").startswith(b"%PDF"))


class CvEmptySiteTests(TestCase):
    def test_cv_is_404_without_profile(self):
        self.assertEqual(self.client.get("/cv.pdf").status_code, 404)


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser("prince", password="x")
        cls.category = SkillCategory.objects.create(name="Back-end")

    def test_anonymous_is_sent_to_login(self):
        response = self.client.get(reverse("admin:portfolio_skill_add"))
        self.assertIn("login", response.url)

    def test_skill_added_in_admin_appears_on_site(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("admin:portfolio_skill_add"),
            {"name": "Kubernetes", "category": self.category.pk, "visible": "on", "order": 5},
        )
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get("/"), "Kubernetes")

    def test_project_image_uploaded_in_admin_is_resized_and_served(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("admin:portfolio_project_add"),
            {
                "name": "Nouveau",
                "tagline": "t",
                "description": "d",
                "stack": "Django, React",
                "color": "#112233",
                "order": 1,
                "visible": "on",
                "featured": "on",
                "image": png(),
            },
        )
        self.assertEqual(response.status_code, 302)
        project = Project.objects.get()
        served = Image.open(BytesIO(self.client.get(project.image.url).content))
        self.assertEqual((served.format, served.size), ("WEBP", (1800, 900)))
        self.assertContains(self.client.get("/"), project.image.url)

    def test_every_admin_list_opens(self):
        self.client.force_login(self.user)
        for name in ("skill", "skillcategory", "project", "experience", "profile", "cvline"):
            url = reverse(f"admin:portfolio_{name}_changelist")
            self.assertEqual(self.client.get(url).status_code, 200, name)


class RuleTests(TestCase):
    def test_upload_limit(self):
        file = SimpleUploadedFile("a.png", b"")
        file.size = MAX_UPLOAD + 1
        with self.assertRaises(ValidationError):
            validate_upload_size(file)

    def test_same_name_never_overwrites(self):
        a = Project.objects.create(name="a", image=png((10, 10)))
        b = Project.objects.create(name="b", image=png((10, 10)))
        self.assertNotEqual(a.image.name, b.image.name)
        self.assertEqual(StoredFile.objects.count(), 2)

    def test_ink_is_readable_on_panel(self):
        self.assertEqual(Project(color="#ffb52e").ink, "#10151c")
        self.assertEqual(Project(color="#0f5c47").ink, "#f3f1ec")

    def test_end_before_start_is_refused(self):
        step = Experience(title="t", organization="o", start=date(2026, 2, 1), end=date(2026, 1, 1))
        with self.assertRaises(ValidationError):
            step.clean()
