from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy

from challenges.models import ChallengeBookmark, Partnership

from .forms import (
    OrganizationForm,
    ProfileUpdateForm,
    SignUpForm,
    StyledAuthenticationForm,
)
from .models import Organization, User


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = StyledAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        if self.request.user.is_staff or self.request.user.role == User.Role.ADMIN:
            return reverse('challenges:admin_dashboard')
        return reverse('accounts:account_info')


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('challenges:home')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:account_info')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Account created and signed in as {user.display_name}!')
            return redirect('accounts:account_info')
    else:
        form = SignUpForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def account_info_view(request):
    user = request.user
    summary = {
        'challenges': user.submitted_challenges.count(),
        'proposals': user.proposals.count(),
        'bookmarks': ChallengeBookmark.objects.filter(user=user).count(),
    }
    return render(
        request,
        'accounts/account_info.html',
        {'account': user, 'summary': summary},
    )


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})


def organization_list_view(request):
    org_type = request.GET.get('type', '').strip()
    query = request.GET.get('q', '').strip()

    organizations = Organization.objects.annotate(
        member_count=Count('members', distinct=True),
        proposal_count=Count('proposals', distinct=True),
    )

    if org_type in dict(Organization.OrgType.choices):
        organizations = organizations.filter(org_type=org_type)
    if query:
        organizations = organizations.filter(
            Q(name__icontains=query)
            | Q(sector__icontains=query)
            | Q(location__icontains=query)
            | Q(focus_areas__icontains=query)
        )

    counts = {
        'all': Organization.objects.count(),
        'university': Organization.objects.filter(org_type=Organization.OrgType.UNIVERSITY).count(),
        'industry': Organization.objects.filter(org_type=Organization.OrgType.INDUSTRY).count(),
        'civic': Organization.objects.filter(org_type=Organization.OrgType.CIVIC).count(),
    }

    return render(
        request,
        'accounts/organization_list.html',
        {
            'organizations': organizations,
            'selected_type': org_type,
            'query': query,
            'counts': counts,
            'org_types': Organization.OrgType.choices,
        },
    )


def organization_detail_view(request, slug):
    organization = get_object_or_404(Organization, slug=slug)
    partnerships = (
        Partnership.objects.filter(
            Q(lead_university=organization)
            | Q(industry_partner=organization)
            | Q(civic_partner=organization)
        )
        .select_related('challenge', 'lead_university', 'industry_partner', 'civic_partner')
        .distinct()
    )
    proposals = organization.proposals.select_related('challenge', 'author')[:8]
    members = organization.members.all()

    return render(
        request,
        'accounts/organization_detail.html',
        {
            'organization': organization,
            'partnerships': partnerships,
            'proposals': proposals,
            'members': members,
        },
    )


@login_required
def organization_create_view(request):
    if request.method == 'POST':
        form = OrganizationForm(request.POST)
        if form.is_valid():
            org = form.save(commit=False)
            org.is_verified = request.user.is_staff
            org.save()
            if not request.user.organization:
                request.user.organization = org
                request.user.save(update_fields=['organization'])
            messages.success(request, f'{org.name} has been added to the partner directory.')
            return redirect('accounts:organization_detail', slug=org.slug)
    else:
        form = OrganizationForm()

    return render(request, 'accounts/organization_form.html', {'form': form})
