from django import forms

from accounts.forms import TailwindStylingMixin
from accounts.models import Organization

from .models import (
    Challenge,
    DiscussionComment,
    FundingPledge,
    Milestone,
    Partnership,
    SolutionProposal,
)


class ChallengeForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = Challenge
        fields = (
            'title',
            'category',
            'urgency',
            'location',
            'target_beneficiaries',
            'summary',
            'problem_statement',
            'impact_metrics',
            'funding_goal',
            'tags',
            'cover_image',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Solar-Powered Cold Storage for Smallholder Harvests'
        self.fields['location'].widget.attrs['placeholder'] = 'e.g., Nashik District, Maharashtra'
        self.fields['target_beneficiaries'].widget.attrs['placeholder'] = 'e.g., 12,000 smallholder farmers & rural clinics'
        self.fields['summary'].widget.attrs['placeholder'] = 'One or two crisp sentences describing the societal need.'
        self.fields['problem_statement'].widget.attrs['placeholder'] = 'Describe root causes, constraints, infrastructure gaps, and local context.'
        self.fields['impact_metrics'].widget.attrs['placeholder'] = 'e.g., Reduce post-harvest spoilage by 45% within 12 months.'
        self.fields['tags'].widget.attrs['placeholder'] = 'e.g., Cold Chain, Solar, IoT, Rural Economy'
        self.fields['cover_image'].widget.attrs['class'] = (
            'block w-full text-sm text-slate-600 file:mr-4 file:rounded-xl file:border-0 '
            'file:bg-indigo-50 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-indigo-700 '
            'hover:file:bg-indigo-100'
        )


class SolutionProposalForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = SolutionProposal
        fields = (
            'title',
            'organization',
            'approach_summary',
            'methodology',
            'expected_timeline',
            'estimated_budget',
            'trl_level',
        )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['organization'].required = False
        self.fields['organization'].empty_label = '— Independent / Individual Team —'
        if user and user.is_authenticated and user.organization and not self.initial.get('organization'):
            self.initial['organization'] = user.organization
        self.apply_tailwind_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Phase-Change Thermal Battery + LoRaWAN Telemetry'
        self.fields['expected_timeline'].widget.attrs['placeholder'] = 'e.g., 14 weeks (Lab Validation + 3-Village Pilot)'
        self.fields['trl_level'].widget.attrs.update({'min': 1, 'max': 9})

    def clean_trl_level(self):
        trl = self.cleaned_data['trl_level']
        if trl < 1 or trl > 9:
            raise forms.ValidationError('TRL must be between 1 and 9.')
        return trl


class PartnershipForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = Partnership
        fields = (
            'title',
            'solution',
            'lead_university',
            'industry_partner',
            'civic_partner',
            'commitment_type',
            'resource_commitment',
            'summary',
            'start_date',
            'target_end_date',
        )
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'target_end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, challenge=None, **kwargs):
        super().__init__(*args, **kwargs)
        if challenge is not None:
            self.fields['solution'].queryset = challenge.solutions.all()
        self.fields['solution'].required = False
        self.fields['solution'].empty_label = '— General Challenge Partnership —'

        self.fields['lead_university'].queryset = Organization.objects.filter(
            org_type=Organization.OrgType.UNIVERSITY
        )
        self.fields['lead_university'].required = False
        self.fields['lead_university'].empty_label = '— Select University / Research Lab —'

        self.fields['industry_partner'].queryset = Organization.objects.filter(
            org_type=Organization.OrgType.INDUSTRY
        )
        self.fields['industry_partner'].required = False
        self.fields['industry_partner'].empty_label = '— Select Industry Partner —'

        self.fields['civic_partner'].queryset = Organization.objects.filter(
            org_type=Organization.OrgType.CIVIC
        )
        self.fields['civic_partner'].required = False
        self.fields['civic_partner'].empty_label = '— Select Civic / NGO Partner (optional) —'

        self.apply_tailwind_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., CleanTech Field Pilot & Validation Consortium'
        self.fields['resource_commitment'].widget.attrs['placeholder'] = (
            'e.g., $40,000 seed grant + 2 lab engineers + 5 pilot sites'
        )

    def clean(self):
        cleaned = super().clean()
        if not any([
            cleaned.get('lead_university'),
            cleaned.get('industry_partner'),
            cleaned.get('civic_partner'),
        ]):
            raise forms.ValidationError(
                'Please select at least one University, Industry, or Civic partner organization.'
            )
        return cleaned


class MilestoneForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = Milestone
        fields = ('title', 'description', 'due_date', 'status', 'deliverable_notes')
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Complete 30-day rural field sensor calibration'


class CommentForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = DiscussionComment
        fields = ('body',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['body'].widget.attrs['rows'] = 3
        self.fields['body'].widget.attrs['placeholder'] = (
            'Share domain insights, ask technical questions, or offer local field context...'
        )


class FundingPledgeForm(TailwindStylingMixin, forms.ModelForm):
    class Meta:
        model = FundingPledge
        fields = ('amount', 'note')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_tailwind_classes()
        self.fields['amount'].widget.attrs.update({'min': '100', 'step': '100', 'placeholder': 'e.g., 5000'})
        self.fields['note'].widget.attrs['placeholder'] = 'e.g., Pilot hardware + 2 student fellowships'

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError('Pledge amount must be positive.')
        return amount
