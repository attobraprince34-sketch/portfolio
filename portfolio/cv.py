"""Builds the downloadable CV from the content managed in the admin (A4, selectable text)."""

from io import BytesIO
from pathlib import Path

from django.utils.formats import date_format
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageOps

from .models import CvLine, Experience, Profile, Project, SkillCategory

FONTS = Path(__file__).resolve().parent / "fonts"

# One colour per level: navy section titles, black job titles, copper companies and dates.
NAVY = (13, 52, 84)
COPPER = (168, 72, 12)
TEXT = (20, 24, 29)
WHITE = (255, 255, 255)
SAND = (255, 196, 92)

LEFT, LEFT_W = 13.0, 112.0
RIGHT, RIGHT_W = 138.0, 59.0
BAND_H = 50.0
BOTTOM = 10.0
MIN_SCALE = 0.8
MAX_SCALE = 1.06

ICONS = {
    "phone": '<path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1'
    " 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1 11.4 11.4 0 0 0"
    ' .57 3.6 1 1 0 0 1-.25 1z"/>',
    "mail": '<path d="M3 5h18a1 1 0 0 1 1 1v.6l-10 6.2L2 6.6V6a1 1 0 0 1 1-1z"/>'
    '<path d="M2 8.9l10 6.2 10-6.2V18a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1z"/>',
    "pin": '<path fill-rule="evenodd" d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7z'
    'M12 6.5a2.5 2.5 0 0 0 0 5 2.5 2.5 0 0 0 0-5z"/>',
    "linkedin": '<path fill-rule="evenodd" d="M4 3h16a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4'
    "a1 1 0 0 1 1-1zM6 10v8h2.5v-8zM6 6v2.5h2.5V6zM10.5 10v8H13v-4.3c0-2 2.5-2.1 2.5 0V18H18v-5"
    'c0-3.6-3.6-3.9-5-2v-1z"/>',
    "code": '<path d="M8.5 6L10 7.5 5.5 12l4.5 4.5L8.5 18l-6-6zM15.5 6L14 7.5l4.5 4.5-4.5 4.5 1.5 1.5'
    ' 6-6z"/>',
    "video": '<path fill-rule="evenodd" d="M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM10 8v8l6.5-4z"/>',
    "web": '<path d="M3 4h18a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1h-7v2h3v2H7v-2h3v-2H3a1 1 0 0 1-1-1V5a1 1 0'
    ' 0 1 1-1zM4 6v9h16V6z" fill-rule="evenodd"/>',
}


def short_url(url: str) -> str:
    return url.split("://", 1)[-1].removeprefix("www.").rstrip("/")


def round_photo(field, side: int = 640) -> Image.Image:
    with field.open("rb") as handle:
        photo = ImageOps.fit(
            Image.open(handle).convert("RGB"),
            (side, side),
            Image.Resampling.LANCZOS,
            centering=(0.5, 0.3),
        )
    mask = Image.new("L", (side * 4, side * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, side * 4 - 1, side * 4 - 1), fill=255)
    photo.putalpha(mask.resize((side, side), Image.Resampling.LANCZOS))
    return photo


class Sheet(FPDF):
    def __init__(self, scale: float):
        super().__init__(format="A4")
        self.k_ = scale
        self.set_margins(0, 0, 0)
        self.c_margin = 0
        self.set_auto_page_break(True, margin=BOTTOM)
        self.add_font("Bitter", "", FONTS / "Bitter-ExtraBold.ttf")
        self.add_font("Inter", "", FONTS / "Inter-Medium.ttf")
        self.add_font("Inter", "B", FONTS / "Inter-Bold.ttf")
        self.add_page()

    def write_text(self, x, width, text, size=9.4, bold=False, color=TEXT, leading=1.45):
        size *= self.k_
        self.set_font("Inter", "B" if bold else "", size)
        self.set_text_color(*color)
        self.set_x(x)
        height = size * 0.3528 * leading
        self.multi_cell(width, height, text, align="L", new_x="LEFT", new_y="NEXT")

    def gap(self, height):
        self.set_y(self.get_y() + height * self.k_)

    def heading(self, x, width, text):
        self.set_font("Bitter", "", 14 * self.k_)
        self.set_text_color(*NAVY)
        self.set_x(x)
        self.cell(width, 6.6 * self.k_, text.upper(), new_x="LEFT", new_y="NEXT")
        y = self.get_y() + 0.5
        self.set_fill_color(*NAVY)
        self.rect(x, y, width, 0.35, style="F")
        self.set_fill_color(*COPPER)
        self.rect(x, y - 0.35, 14, 1.05, style="F")
        self.gap(3.2)

    def bullets(self, x, width, lines):
        for line in lines:
            if self.will_page_break(5 * self.k_):
                self.add_page_or_next()
            y = self.get_y()
            self.set_fill_color(*COPPER)
            dot = 1.05 * self.k_
            self.ellipse(x + 1.6, y + 2.0 * self.k_, dot, dot, style="F")
            self.write_text(x + 5, width - 5, line)

    def add_page_or_next(self):
        if self.page < self.pages_count:
            self.page += 1
        else:
            self.add_page()
        self.set_y(14)

    def icon(self, name, x, y, size=3.9):
        color = "#{:02x}{:02x}{:02x}".format(*SAND)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{color}">'
            f"{ICONS[name]}</svg>"
        )
        self.image(BytesIO(svg.encode()), x, y, size, size)


def period(step: Experience) -> str:
    fmt = "Y" if step.kind == Experience.Kind.EDUCATION else "F Y"

    def label(day):
        text = date_format(day, fmt)
        return text[:1].upper() + text[1:]

    return f"{label(step.start)} – {label(step.end) if step.end else 'aujourd’hui'}"


def draw_header(pdf: Sheet, profile: Profile, site_url: str, photo: Image.Image | None) -> None:
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, BAND_H, style="F")

    text_width = 184.0
    if photo:
        side = 39.0
        pdf.image(photo, 210 - LEFT - side, (BAND_H - side) / 2, side, side)
        text_width = 210 - 2 * LEFT - side - 6

    size = 23.0
    title = profile.title.upper()
    while size > 12:
        pdf.set_font("Bitter", "", size)
        if pdf.get_string_width(title) <= text_width:
            break
        size -= 0.5
    pdf.set_text_color(*WHITE)
    pdf.set_xy(LEFT, 7.5)
    pdf.cell(text_width, 10, title)
    pdf.set_font("Inter", "B", 14.5)
    pdf.set_text_color(*SAND)
    pdf.set_xy(LEFT, 18.2)
    pdf.cell(text_width, 8, profile.cv_name or str(profile))

    contacts = [
        ("phone", profile.phone, f"tel:{profile.phone.replace(' ', '')}"),
        ("pin", profile.location, ""),
        ("mail", profile.email, f"mailto:{profile.email}"),
        ("linkedin", short_url(profile.linkedin).replace("linkedin.com/", ""), profile.linkedin),
        ("code", short_url(profile.github), profile.github),
        ("video", short_url(profile.tiktok).replace("tiktok.com/", "TikTok "), profile.tiktok),
        ("web", short_url(site_url), site_url),
    ]
    contacts = [c for c in contacts if c[1]]
    pdf.set_font("Inter", "", 9)
    pdf.set_text_color(*WHITE)
    for i, (icon, label, link) in enumerate(contacts):
        x, y = LEFT + (i % 2) * 68, 27.8 + (i // 2) * 5.2
        pdf.icon(icon, x, y + 0.3)
        pdf.set_xy(x + 5.6, y)
        pdf.cell(58, 4.6, label, link=link)


def draw_right(pdf: Sheet) -> None:
    categories = SkillCategory.objects.prefetch_related("skills")
    groups = [(c.name, [s.name for s in c.skills.all() if s.visible]) for c in categories]
    groups = [g for g in groups if g[1]]
    if groups:
        pdf.heading(RIGHT, RIGHT_W, "Compétences")
        for name, skills in groups:
            pdf.write_text(RIGHT, RIGHT_W, name, bold=True, color=COPPER)
            pdf.write_text(RIGHT, RIGHT_W, ", ".join(skills))
            pdf.gap(1.6)
        pdf.gap(4)

    lines = list(CvLine.objects.all())
    for section in CvLine.Section:
        items = [line for line in lines if line.section == section]
        if items:
            pdf.heading(RIGHT, RIGHT_W, section.label)
            pdf.bullets(RIGHT, RIGHT_W, [item.text for item in items])
            pdf.gap(5.5)


def draw_steps(pdf: Sheet, title: str, steps: list[Experience]) -> None:
    if not steps:
        return
    pdf.heading(LEFT, LEFT_W, title)
    for step in steps:
        where = step.organization
        if step.contract:
            where += f" ({step.contract.lower()})"
        if pdf.will_page_break(16 * pdf.k_):
            pdf.add_page_or_next()
        pdf.write_text(LEFT, LEFT_W, step.title, size=11, bold=True)
        pdf.write_text(LEFT, LEFT_W, f"{where}  |  {period(step)}", size=9, bold=True, color=COPPER)
        pdf.gap(0.5)
        lines = step.description_lines
        if len(lines) > 1:
            pdf.bullets(LEFT, LEFT_W, lines)
        elif lines:
            pdf.write_text(LEFT, LEFT_W, lines[0])
        pdf.gap(2.8)
    pdf.gap(2)


def draw(profile: Profile, site_url: str, scale: float, photo: Image.Image | None = None) -> Sheet:
    pdf = Sheet(scale)
    pdf.set_title(f"CV {profile}, {profile.title}")
    pdf.set_author(str(profile))
    pdf.set_lang("fr")
    draw_header(pdf, profile, site_url, photo)

    pdf.set_y(BAND_H + 6)
    if profile.cv_summary:
        pdf.heading(LEFT, 210 - 2 * LEFT, "Profil")
        pdf.write_text(LEFT, 210 - 2 * LEFT, profile.cv_summary)
        pdf.gap(6)
    top = pdf.get_y()

    steps = list(Experience.objects.filter(visible=True))
    draw_steps(pdf, "Expérience professionnelle", [s for s in steps if s.kind == "work"])
    projects = Project.objects.filter(visible=True, on_cv=True)
    if projects:
        pdf.heading(LEFT, LEFT_W, "Projets")
        for project in projects:
            if pdf.will_page_break(10 * pdf.k_):
                pdf.add_page_or_next()
            pdf.write_text(LEFT, LEFT_W, project.name, size=10.2, bold=True)
            text = project.cv_text or f"{project.tagline} {project.stack}."
            pdf.write_text(LEFT, LEFT_W, text)
            pdf.gap(1.4)
        pdf.gap(3)
    draw_steps(pdf, "Formation", [s for s in steps if s.kind == "education"])

    pdf.page = 1
    pdf.set_y(top)
    draw_right(pdf)
    return pdf


def build_cv(profile: Profile, site_url: str) -> bytes:
    """Uses the largest text that fits on one page; long content flows onto a second one."""
    source = profile.cv_photo or profile.photo
    photo = round_photo(source) if source else None
    scale = MAX_SCALE
    pdf = draw(profile, site_url, scale, photo)
    while pdf.pages_count > 1 and scale > MIN_SCALE:
        scale = round(scale - 0.02, 2)
        pdf = draw(profile, site_url, scale, photo)
    return bytes(pdf.output())
