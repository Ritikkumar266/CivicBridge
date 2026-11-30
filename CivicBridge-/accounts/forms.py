from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Organization, User


INPUT_CLASS = (
    'w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-900 '
    'placeholder-slate-400 shadow-sm transition focus:border-indigo-500 focus:outline-none '
    'focus:ring-2 focus:ring-indigo-500/20'
)
SELECT_CLASS = (
    'w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-900 '
    'shadow-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20'
)
TEXTAREA_CLASS = INPUT_CLASS + ' min-h-[100px]'


class TailwindStylingMixin:
    """Applies consistent Tailwind CSS classes to form widgets."""

    def apply_tailwind_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault(
                    'class',
                    'h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500',
                )
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault('class', SELECT_CLASS)
            elif isinstance(widget, forms.Textarea):
                widget.attrs.setdefault('class', TEXTAREA_CLASS)
            else:
                widget.attrs.setdefault('class', INPUT_CLASS)


class StyledAuthenticationForm(TailwindStylingMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Enter your username'
        self.fields['password'].widget.attrs['placeholder'] = 'Enter your password'


class SignUpForm(TailwindStylingMixin, UserCreationForm):
    new_organization_name = forms.CharField(
        max_length=160,
        required=False,
        label='Or register a new organization',
        help_text='Optional: enter your university lab, company, or NGO if not listed above.',
    )
    new_organization_type = forms.ChoiceField(
        choices=Organization.OrgType.choices,
        required=False,
        initial=Organization.OrgType.UNIVERSITY,
        label='New organization type',
    )

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'organization',
            'title',
            'location',
            'expertise_tags',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['organization'].required = False
        self.fields['organization'].empty_label = '— Select existing partner (optional) —'
        self.fields['email'].required = True
        self.apply_tailwind_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Sustainability Lead / PhD Researcher'
        self.fields['location'].widget.attrs['placeholder'] = 'e.g., Bengaluru, India'
        self.fields['expertise_tags'].widget.attrs['placeholder'] = 'e.g., Water Filtration, IoT, Urban Planning'
        self.fields['new_organization_name'].widget.attrs['placeholder'] = 'e.g., Center for Civic Robotics'

    def save(self, commit=True):
        user = super().save(commit=False)
        new_org_name = self.cleaned_data.get('new_organization_name', '').strip()
        if new_org_name and not user.organization:
            org_type = self.cleaned_data.get('new_organization_type') or Organization.OrgType.UNIVERSITY
            org, _ = Organization.objects.get_or_create(
                name=new_org_name,
                defaults={
                    'org_type': org_type,
                    'location': self.cleaned_data.get('location', ''),
                    'is_verified': False,
                },
            )
            user.organization = org
        if commit:
            user.save()
        return user


class ProfileUpdateForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'role',
            'organization',
            'title',
            'location',
            'expertise_tags',
            'bio',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['organization'].required = False
        self.fields['organization'].empty_label = '— Independent / No Organization —'
        self.apply_tailwind_classes()


class OrganizationForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = Organization
        fields = (
            'name',
            'org_type',
            'sector',
            'location',
            'website',
            'focus_areas',
            'description',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['sector'].widget.attrs['placeholder'] = 'e.g., Clean Energy, Public Health, EdTech'
        self.fields['focus_areas'].widget.attrs['placeholder'] = 'e.g., Microgrids, Rural Sensors, Policy'
