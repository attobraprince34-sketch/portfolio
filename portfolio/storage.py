"""File storage backed by the database, with images shrunk on upload."""

from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.urls import reverse
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps

MAX_SIDE = 1800


def to_webp(data: bytes) -> bytes:
    image = ImageOps.exif_transpose(Image.open(BytesIO(data)))
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    out = BytesIO()
    image.save(out, "WEBP", quality=86, method=5)
    return out.getvalue()


@deconstructible
class DatabaseStorage(Storage):
    """Stores every upload as WebP. A name is never reused, so URLs can be cached forever."""

    @property
    def _files(self):
        from .models import StoredFile

        return StoredFile.objects

    def get_available_name(self, name, max_length=None):
        stem = name.replace("\\", "/").rsplit(".", 1)[0]
        room = (max_length or 100) - 13  # "_" + 7 random characters + ".webp"
        return f"{stem[:room]}_{self.get_alternative_name('', '')[1:]}.webp"

    def _save(self, name, content):
        content.seek(0)
        self._files.create(name=name, content=to_webp(content.read()))
        return name

    def _open(self, name, mode="rb"):
        try:
            return ContentFile(bytes(self._files.get(name=name).content), name=name)
        except self._files.model.DoesNotExist as exc:
            raise FileNotFoundError(name) from exc

    def delete(self, name):
        self._files.filter(name=name).delete()

    def exists(self, name):
        return self._files.filter(name=name).exists()

    def size(self, name):
        return len(self._open(name).read())

    def url(self, name):
        return reverse("stored-file", args=[name])
