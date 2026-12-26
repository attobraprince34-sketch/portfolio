from django.db.models import Prefetch
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_safe

from .cv import build_cv
from .models import Experience, Profile, Project, Skill, SkillCategory, StoredFile


@require_safe
def home(request):
    projects = list(Project.objects.filter(visible=True))
    steps = list(Experience.objects.filter(visible=True))
    categories = SkillCategory.objects.prefetch_related(
        Prefetch("skills", Skill.objects.filter(visible=True))
    )
    categories = [c for c in categories if c.skills.all()]
    context = {
        "profile": Profile.objects.first(),
        "featured": [p for p in projects if p.featured],
        "others": [p for p in projects if not p.featured],
        "categories": categories,
        "layers": [c for c in categories if c.summary],
        "work": [s for s in steps if s.kind == Experience.Kind.WORK],
        "education": [s for s in steps if s.kind == Experience.Kind.EDUCATION],
    }
    return render(request, "portfolio/home.html", context)


@require_safe
def stored_file(request, name):
    stored = StoredFile.objects.filter(name=name).first()
    if stored is None:
        raise Http404
    response = HttpResponse(bytes(stored.content), content_type="image/webp")
    # Names are never reused (see DatabaseStorage), so browsers and the CDN may keep the file.
    response["Cache-Control"] = "public, max-age=31536000, s-maxage=31536000, immutable"
    return response


@require_safe
def cv(request):
    profile = Profile.objects.first()
    if profile is None:
        raise Http404
    local = request.get_host().split(":")[0] in {"localhost", "127.0.0.1"}
    pdf = build_cv(profile, "" if local else request.build_absolute_uri("/"))
    response = HttpResponse(pdf, content_type="application/pdf")
    name = f"CV_{profile.last_name}_{profile.first_name}.pdf".replace(" ", "_")
    response["Content-Disposition"] = content_disposition_header("telecharger" in request.GET, name)
    return response


@require_safe
def robots(request):
    return HttpResponse("User-agent: *\nAllow: /\n", content_type="text/plain")
