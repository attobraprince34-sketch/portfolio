from django.contrib import admin
from django.db import models
from django.forms import TextInput

from .models import CvLine, Experience, Profile, Project, Skill, SkillCategory

admin.site.site_header = "Mon portfolio"
admin.site.site_title = "Mon portfolio"
admin.site.index_title = "Tableau de bord"


class ColorAdmin(admin.ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "color":
            kwargs["widget"] = TextInput(attrs={"type": "color"})
        return super().formfield_for_dbfield(db_field, request, **kwargs)


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 1
    fields = ["name", "core", "visible", "order"]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "core", "visible", "order"]
    list_editable = ["core", "visible", "order"]
    list_filter = ["category", "visible"]
    list_select_related = ["category"]
    search_fields = ["name"]


@admin.register(SkillCategory)
class SkillCategoryAdmin(ColorAdmin):
    list_display = ["name", "color", "order"]
    list_editable = ["order"]
    search_fields = ["name"]
    inlines = [SkillInline]


@admin.register(Project)
class ProjectAdmin(ColorAdmin):
    list_display = ["name", "tagline", "featured", "on_cv", "visible", "order"]
    list_editable = ["featured", "on_cv", "visible", "order"]
    list_filter = ["featured", "visible"]
    search_fields = ["name", "tagline", "stack"]
    fieldsets = [
        (None, {"fields": ["name", "tagline", "description", "role", "stack"]}),
        ("Visuel", {"fields": ["image", "mobile_image", "flow", "snippet", "color"]}),
        ("Liens", {"fields": ["repo_url", "live_url", "status"]}),
        ("Affichage", {"fields": ["featured", "visible", "order"]}),
        ("CV", {"fields": ["on_cv", "cv_text"]}),
    ]
    formfield_overrides = {models.CharField: {"widget": TextInput(attrs={"size": 60})}}


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ["title", "organization", "kind", "start", "end", "visible"]
    list_editable = ["visible"]
    list_filter = ["kind", "visible"]
    search_fields = ["title", "organization"]


@admin.register(CvLine)
class CvLineAdmin(admin.ModelAdmin):
    list_display = ["text", "section", "order"]
    list_editable = ["order"]
    list_filter = ["section"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["__str__", "title", "available"]
    fieldsets = [
        (
            None,
            {
                "fields": [
                    "first_name",
                    "last_name",
                    "title",
                    "location",
                    "intro",
                    "statement",
                    "photo",
                    "available",
                ]
            },
        ),
        ("Contact", {"fields": ["email", "github", "linkedin", "tiktok"]}),
        ("CV à télécharger", {"fields": ["cv_name", "phone", "cv_summary", "cv_photo"]}),
    ]

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not Profile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
