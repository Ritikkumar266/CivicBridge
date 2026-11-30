from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.text import slugify


def generate_unique_slug(model_class, value, instance_pk=None):
    """Create a unique URL-friendly slug for a model instance."""
    base_slug = slugify(value)[:160] or 'item'
    slug = base_slug
    counter = 2
    qs = model_class.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base_slug[:150]}-{counter}"
        counter += 1
    return slug


class Organization(models.Model):
    """Represents a University, Research Lab, Industry Partner, or Civic Body."""

    class OrgType(models.TextChoices):
        UNIVERSITY = 'UNIVERSITY', 'University / Research Lab'
        INDUSTRY = 'INDUSTRY', 'Industry Partner'
        CIVIC = 'CIVIC', 'Civic / NGO / Municipality'

    name = models.CharField(max_length=160, unique=True)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    org_type = models.CharField(
        max_length=20,
        choices=OrgType.choices,
        default=OrgType.UNIVERSITY,
    )
    sector = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    focus_areas = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated focus domains (e.g., Water Tech, AI, Clean Energy)',
    )
    accent_color = models.CharField(max_length=24, default='indigo')
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Organization, self.name, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_org_type_display()})"

    @property
    def initials(self):
        words = [w[0].upper() for w in self.name.split() if w]
        return ''.join(words[:2]) or 'OR'

    @property
    def focus_list(self):
        return [item.strip() for item in self.focus_areas.split(',') if item.strip()]

    @property
    def type_badge_classes(self):
        mapping = {
            self.OrgType.UNIVERSITY: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
            self.OrgType.INDUSTRY: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
            self.OrgType.CIVIC: 'bg-amber-50 text-amber-700 ring-amber-600/20',
        }
        return mapping.get(self.org_type, 'bg-slate-100 text-slate-700 ring-slate-500/20')


class User(AbstractUser):
    """Custom user supporting Citizen, University, Industry, and Moderator roles."""

    class Role(models.TextChoices):
        CITIZEN = 'CITIZEN', 'Citizen / Community Proposer'
        UNIVERSITY = 'UNIVERSITY', 'University Researcher / Lab'
        INDUSTRY = 'INDUSTRY', 'Industry Partner / Sponsor'
        ADMIN = 'ADMIN', 'Platform Moderator'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CITIZEN,
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members',
    )
    title = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    expertise_tags = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated skills or research areas',
    )
    location = models.CharField(max_length=120, blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"

    @property
    def display_name(self):
        full = self.get_full_name().strip()
        return full if full else self.username

    @property
    def initials(self):
        full = self.get_full_name().strip()
        if full:
            parts = full.split()
            return ''.join(p[0].upper() for p in parts[:2])
        return (self.username[:2] or 'U').upper()

    @property
    def expertise_list(self):
        return [t.strip() for t in self.expertise_tags.split(',') if t.strip()]

    @property
    def role_badge_classes(self):
        mapping = {
            self.Role.CITIZEN: 'bg-sky-50 text-sky-700 ring-sky-600/20',
            self.Role.UNIVERSITY: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
            self.Role.INDUSTRY: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
            self.Role.ADMIN: 'bg-purple-50 text-purple-700 ring-purple-600/20',
        }
        return mapping.get(self.role, 'bg-slate-100 text-slate-700 ring-slate-500/20')
