import json

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.models import Organization, User

from .ai_agent import (
    analyze_challenge_feasibility,
    ask_civicbridge_agent,
    draft_challenge_with_ai,
    draft_solution_with_ai,
    generate_challenge_ai_brief,
    generate_partnership_milestones,
    get_ai_provider_status,
)

from .forms import (
    ChallengeForm,
    CommentForm,
    FundingPledgeForm,
    MilestoneForm,
    PartnershipForm,
    SolutionProposalForm,
)
from .matching import recommend_partners_for_challenge
from .models import (
    Category,
    Challenge,
    ChallengeBookmark,
    ChallengeVote,
    FundingPledge,
    Milestone,
    Partnership,
    SolutionProposal,
    SolutionVote,
)


def annotated_challenges_qs():
    """Return challenges annotated with vote, solution, and partnership counts."""
    return Challenge.objects.select_related('category', 'author', 'author__organization').annotate(
        vote_count=Count('votes', distinct=True),
        solution_count=Count('solutions', distinct=True),
        partnership_count=Count('partnerships', distinct=True),
    )


def get_voted_challenge_ids(user):
    if not user.is_authenticated:
        return set()
    return set(ChallengeVote.objects.filter(user=user).values_list('challenge_id', flat=True))


def get_bookmarked_challenge_ids(user):
    if not user.is_authenticated:
        return set()
    return set(ChallengeBookmark.objects.filter(user=user).values_list('challenge_id', flat=True))


def can_manage_partnership(user, partnership):
    if not user.is_authenticated:
        return False
    if user.is_staff or partnership.created_by_id == user.id or partnership.challenge.author_id == user.id:
        return True
    if user.organization_id and user.organization_id in {
        partnership.lead_university_id,
        partnership.industry_partner_id,
        partnership.civic_partner_id,
    }:
        return True
    return False


def home_view(request):
    featured_challenges = annotated_challenges_qs().order_by('-is_featured', '-vote_count', '-created_at')[:6]
    categories = Category.objects.annotate(challenge_count=Count('challenges')).order_by('-challenge_count', 'name')
    active_partnerships = (
        Partnership.objects.select_related(
            'challenge',
            'lead_university',
            'industry_partner',
            'civic_partner',
        )
        .prefetch_related('milestones')
        .order_by('-created_at')[:3]
    )
    universities = Organization.objects.filter(org_type=Organization.OrgType.UNIVERSITY)[:4]
    industries = Organization.objects.filter(org_type=Organization.OrgType.INDUSTRY)[:4]

    stats = {
        'challenges': Challenge.objects.count(),
        'solutions': SolutionProposal.objects.count(),
        'partnerships': Partnership.objects.count(),
        'organizations': Organization.objects.count(),
    }

    return render(
        request,
        'challenges/home.html',
        {
            'featured_challenges': featured_challenges,
            'categories': categories,
            'active_partnerships': active_partnerships,
            'universities': universities,
            'industries': industries,
            'stats': stats,
            'voted_challenge_ids': get_voted_challenge_ids(request.user),
            'bookmarked_challenge_ids': get_bookmarked_challenge_ids(request.user),
        },
    )


def challenge_list_view(request):
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    urgency = request.GET.get('urgency', '').strip()
    status = request.GET.get('status', '').strip()
    sort = request.GET.get('sort', 'votes').strip()

    challenges = annotated_challenges_qs()

    if query:
        challenges = challenges.filter(
            Q(title__icontains=query)
            | Q(summary__icontains=query)
            | Q(problem_statement__icontains=query)
            | Q(location__icontains=query)
            | Q(tags__icontains=query)
        )
    if category_slug:
        challenges = challenges.filter(category__slug=category_slug)
    if urgency in dict(Challenge.Urgency.choices):
        challenges = challenges.filter(urgency=urgency)
    if status in dict(Challenge.Status.choices):
        challenges = challenges.filter(status=status)

    if sort == 'recent':
        challenges = challenges.order_by('-created_at')
    elif sort == 'solutions':
        challenges = challenges.order_by('-solution_count', '-vote_count')
    elif sort == 'needs_partners':
        challenges = challenges.filter(
            status__in=[Challenge.Status.OPEN, Challenge.Status.IN_REVIEW]
        ).order_by('-vote_count', '-created_at')
    else:
        challenges = challenges.order_by('-vote_count', '-created_at')

    categories = Category.objects.annotate(challenge_count=Count('challenges'))

    return render(
        request,
        'challenges/challenge_list.html',
        {
            'challenges': challenges,
            'categories': categories,
            'query': query,
            'selected_category': category_slug,
            'selected_urgency': urgency,
            'selected_status': status,
            'selected_sort': sort,
            'urgency_choices': Challenge.Urgency.choices,
            'status_choices': Challenge.Status.choices,
            'voted_challenge_ids': get_voted_challenge_ids(request.user),
            'bookmarked_challenge_ids': get_bookmarked_challenge_ids(request.user),
        },
    )


def challenge_detail_view(request, slug):
    challenge = get_object_or_404(annotated_challenges_qs(), slug=slug)

    if request.method == 'POST' and 'submit_comment' in request.POST:
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.challenge = challenge
            comment.author = request.user
            comment.save()
            messages.success(request, 'Your comment has been posted.')
            return redirect('challenges:challenge_detail', slug=challenge.slug)
    else:
        comment_form = CommentForm()

    solutions = (
        challenge.solutions.select_related('author', 'organization')
        .annotate(vote_count=Count('votes', distinct=True))
        .order_by('-vote_count', '-created_at')
    )
    partnerships = (
        challenge.partnerships.select_related(
            'solution',
            'lead_university',
            'industry_partner',
            'civic_partner',
        )
        .prefetch_related('milestones')
        .order_by('-created_at')
    )
    comments = challenge.comments.select_related('author', 'author__organization', 'solution')

    user_voted_challenge = (
        request.user.is_authenticated
        and ChallengeVote.objects.filter(challenge=challenge, user=request.user).exists()
    )
    voted_solution_ids = set()
    if request.user.is_authenticated:
        voted_solution_ids = set(
            SolutionVote.objects.filter(
                user=request.user,
                solution__challenge=challenge,
            ).values_list('solution_id', flat=True)
        )

    can_curate_solutions = request.user.is_authenticated and (
        request.user.is_staff or request.user.id == challenge.author_id
    )
    user_bookmarked_challenge = (
        request.user.is_authenticated
        and ChallengeBookmark.objects.filter(challenge=challenge, user=request.user).exists()
    )
    recommended_partners = recommend_partners_for_challenge(challenge)
    ai_brief = generate_challenge_ai_brief(challenge, recommended_partners)
    pledges = challenge.pledges.select_related('sponsor', 'organization')[:5]

    return render(
        request,
        'challenges/challenge_detail.html',
        {
            'challenge': challenge,
            'solutions': solutions,
            'partnerships': partnerships,
            'comments': comments,
            'comment_form': comment_form,
            'solution_form': SolutionProposalForm(user=request.user),
            'pledge_form': FundingPledgeForm(),
            'pledges': pledges,
            'recommended_partners': recommended_partners,
            'ai_brief': ai_brief,
            'user_voted_challenge': user_voted_challenge,
            'user_bookmarked_challenge': user_bookmarked_challenge,
            'voted_solution_ids': voted_solution_ids,
            'can_curate_solutions': can_curate_solutions,
            'solution_statuses': SolutionProposal.Status.choices,
        },
    )


@login_required
def challenge_create_view(request):
    if request.method == 'POST':
        form = ChallengeForm(request.POST, request.FILES)
        if form.is_valid():
            challenge = form.save(commit=False)
            challenge.author = request.user
            challenge.save()
            ChallengeVote.objects.get_or_create(challenge=challenge, user=request.user)
            messages.success(
                request,
                'Your societal challenge is now live! Universities and industry teams can now review and propose solutions.',
            )
            return redirect('challenges:challenge_detail', slug=challenge.slug)
    else:
        form = ChallengeForm()

    return render(request, 'challenges/challenge_form.html', {'form': form, 'is_edit': False})


@login_required
def challenge_edit_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    if request.user.id != challenge.author_id and not request.user.is_staff:
        return HttpResponseForbidden('You do not have permission to edit this challenge.')

    if request.method == 'POST':
        form = ChallengeForm(request.POST, request.FILES, instance=challenge)
        if form.is_valid():
            form.save()
            messages.success(request, 'Challenge updated successfully.')
            return redirect('challenges:challenge_detail', slug=challenge.slug)
    else:
        form = ChallengeForm(instance=challenge)

    return render(
        request,
        'challenges/challenge_form.html',
        {'form': form, 'challenge': challenge, 'is_edit': True},
    )


@login_required
@require_POST
def toggle_challenge_vote_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    vote, created = ChallengeVote.objects.get_or_create(challenge=challenge, user=request.user)
    if not created:
        vote.delete()
        voted = False
    else:
        voted = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'voted': voted, 'vote_count': challenge.votes.count()})

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('challenges:challenge_detail', slug=challenge.slug)


@login_required
def solution_create_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    if request.method == 'POST':
        form = SolutionProposalForm(request.POST, user=request.user)
        if form.is_valid():
            solution = form.save(commit=False)
            solution.challenge = challenge
            solution.author = request.user
            solution.save()
            SolutionVote.objects.get_or_create(solution=solution, user=request.user)
            if challenge.status == Challenge.Status.OPEN:
                challenge.status = Challenge.Status.IN_REVIEW
                challenge.save(update_fields=['status'])
            messages.success(request, 'Your solution proposal has been submitted!')
            return redirect('challenges:challenge_detail', slug=challenge.slug)
    else:
        form = SolutionProposalForm(user=request.user)

    return render(
        request,
        'challenges/solution_form.html',
        {'form': form, 'challenge': challenge},
    )


@login_required
@require_POST
def toggle_solution_vote_view(request, solution_id):
    solution = get_object_or_404(SolutionProposal, pk=solution_id)
    vote, created = SolutionVote.objects.get_or_create(solution=solution, user=request.user)
    if not created:
        vote.delete()
        voted = False
    else:
        voted = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'voted': voted, 'vote_count': solution.votes.count()})

    return redirect('challenges:challenge_detail', slug=solution.challenge.slug)


@login_required
@require_POST
def solution_update_status_view(request, solution_id):
    solution = get_object_or_404(SolutionProposal.objects.select_related('challenge'), pk=solution_id)
    if request.user.id != solution.challenge.author_id and not request.user.is_staff:
        return HttpResponseForbidden('Only the challenge proposer or a moderator can update solution status.')

    new_status = request.POST.get('status')
    if new_status in dict(SolutionProposal.Status.choices):
        solution.status = new_status
        solution.save(update_fields=['status', 'updated_at'])
        messages.success(
            request,
            f'Updated "{solution.title}" to {solution.get_status_display()}.',
        )
    return redirect('challenges:challenge_detail', slug=solution.challenge.slug)


def partnership_list_view(request):
    status = request.GET.get('status', '').strip()
    commitment = request.GET.get('commitment', '').strip()
    query = request.GET.get('q', '').strip()

    partnerships = (
        Partnership.objects.select_related(
            'challenge',
            'challenge__category',
            'solution',
            'lead_university',
            'industry_partner',
            'civic_partner',
        )
        .prefetch_related('milestones')
        .order_by('-created_at')
    )

    if status in dict(Partnership.Status.choices):
        partnerships = partnerships.filter(status=status)
    if commitment in dict(Partnership.CommitmentType.choices):
        partnerships = partnerships.filter(commitment_type=commitment)
    if query:
        partnerships = partnerships.filter(
            Q(title__icontains=query)
            | Q(challenge__title__icontains=query)
            | Q(lead_university__name__icontains=query)
            | Q(industry_partner__name__icontains=query)
            | Q(resource_commitment__icontains=query)
        )

    return render(
        request,
        'challenges/partnership_list.html',
        {
            'partnerships': partnerships,
            'selected_status': status,
            'selected_commitment': commitment,
            'query': query,
            'status_choices': Partnership.Status.choices,
            'commitment_choices': Partnership.CommitmentType.choices,
        },
    )


@login_required
def partnership_create_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    initial = {}
    solution_id = request.GET.get('solution')
    if solution_id and solution_id.isdigit():
        sol = challenge.solutions.filter(pk=int(solution_id)).first()
        if sol:
            initial['solution'] = sol
            if sol.organization:
                if sol.organization.org_type == Organization.OrgType.UNIVERSITY:
                    initial['lead_university'] = sol.organization
                elif sol.organization.org_type == Organization.OrgType.INDUSTRY:
                    initial['industry_partner'] = sol.organization

    if request.user.organization:
        if request.user.organization.org_type == Organization.OrgType.UNIVERSITY:
            initial.setdefault('lead_university', request.user.organization)
        elif request.user.organization.org_type == Organization.OrgType.INDUSTRY:
            initial.setdefault('industry_partner', request.user.organization)
        elif request.user.organization.org_type == Organization.OrgType.CIVIC:
            initial.setdefault('civic_partner', request.user.organization)

    if request.method == 'POST':
        form = PartnershipForm(request.POST, challenge=challenge)
        if form.is_valid():
            partnership = form.save(commit=False)
            partnership.challenge = challenge
            partnership.created_by = request.user
            partnership.save()

            if partnership.solution and partnership.solution.status in [
                SolutionProposal.Status.SUBMITTED,
                SolutionProposal.Status.SHORTLISTED,
            ]:
                partnership.solution.status = SolutionProposal.Status.SELECTED
                partnership.solution.save(update_fields=['status'])

            if challenge.status in [Challenge.Status.OPEN, Challenge.Status.IN_REVIEW]:
                challenge.status = Challenge.Status.MATCHED
                challenge.save(update_fields=['status'])

            Milestone.objects.create(
                partnership=partnership,
                title='Kickoff & Problem Scoping Alignment',
                description='Align university researchers, industry engineers, and community stakeholders on technical specs.',
                status=Milestone.Status.IN_PROGRESS,
                order=1,
            )
            messages.success(request, 'University-Industry partnership formed! Add milestones to track progress.')
            return redirect('challenges:partnership_detail', pk=partnership.pk)
    else:
        form = PartnershipForm(challenge=challenge, initial=initial)

    return render(
        request,
        'challenges/partnership_form.html',
        {'form': form, 'challenge': challenge},
    )


def partnership_detail_view(request, pk):
    partnership = get_object_or_404(
        Partnership.objects.select_related(
            'challenge',
            'challenge__category',
            'solution',
            'lead_university',
            'industry_partner',
            'civic_partner',
            'created_by',
        ).prefetch_related('milestones'),
        pk=pk,
    )
    can_manage = can_manage_partnership(request.user, partnership)

    if request.method == 'POST':
        if not can_manage:
            return HttpResponseForbidden('Only partnership members or moderators can add milestones.')
        milestone_form = MilestoneForm(request.POST)
        if milestone_form.is_valid():
            milestone = milestone_form.save(commit=False)
            milestone.partnership = partnership
            milestone.order = partnership.milestones.count() + 1
            milestone.save()
            messages.success(request, f'Milestone "{milestone.title}" added.')
            return redirect('challenges:partnership_detail', pk=partnership.pk)
    else:
        milestone_form = MilestoneForm()

    return render(
        request,
        'challenges/partnership_detail.html',
        {
            'partnership': partnership,
            'milestones': partnership.milestones.all(),
            'milestone_form': milestone_form,
            'can_manage': can_manage,
            'milestone_statuses': Milestone.Status.choices,
        },
    )


@login_required
@require_POST
def milestone_update_status_view(request, milestone_id):
    milestone = get_object_or_404(
        Milestone.objects.select_related('partnership', 'partnership__challenge'),
        pk=milestone_id,
    )
    if not can_manage_partnership(request.user, milestone.partnership):
        return HttpResponseForbidden('Only partnership members or moderators can update milestones.')

    new_status = request.POST.get('status')
    if new_status in dict(Milestone.Status.choices):
        milestone.status = new_status
        milestone.save()
        messages.success(request, f'Milestone "{milestone.title}" marked as {milestone.get_status_display()}.')
    return redirect('challenges:partnership_detail', pk=milestone.partnership_id)


@login_required
def dashboard_view(request):
    from datetime import timedelta
    from django.utils import timezone as tz

    user = request.user
    today = tz.now().date()

    my_challenges = annotated_challenges_qs().filter(author=user).order_by('-created_at')
    my_proposals = (
        SolutionProposal.objects.filter(author=user)
        .select_related('challenge', 'organization')
        .annotate(vote_count=Count('votes', distinct=True))
        .order_by('-created_at')
    )
    partnership_filter = Q(created_by=user) | Q(challenge__author=user)
    if user.organization_id:
        partnership_filter |= (
            Q(lead_university_id=user.organization_id)
            | Q(industry_partner_id=user.organization_id)
            | Q(civic_partner_id=user.organization_id)
        )
    my_partnerships = (
        Partnership.objects.filter(partnership_filter)
        .select_related('challenge', 'challenge__category', 'lead_university', 'industry_partner', 'civic_partner')
        .prefetch_related('milestones')
        .distinct()
        .order_by('-created_at')
    )
    saved_challenges = (
        annotated_challenges_qs()
        .filter(bookmarks__user=user)
        .order_by('-bookmarks__created_at')[:8]
    )

    # Upcoming milestones from user's partnerships (next 60 days)
    upcoming_milestones = (
        Milestone.objects.filter(
            partnership__in=my_partnerships,
            status__in=[Milestone.Status.PENDING, Milestone.Status.IN_PROGRESS],
            due_date__isnull=False,
            due_date__gte=today,
            due_date__lte=today + timedelta(days=60),
        )
        .select_related('partnership', 'partnership__challenge')
        .order_by('due_date')[:5]
    )

    # Pledge summary
    pledge_data = FundingPledge.objects.filter(sponsor=user).aggregate(
        total=Sum('amount'), count=Count('id')
    )
    pledge_total = pledge_data['total'] or 0
    pledge_count = pledge_data['count'] or 0

    # Suggested challenges: based on user expertise tags or category interest
    exclude_ids = set(my_challenges.values_list('id', flat=True)) | set(
        ChallengeVote.objects.filter(user=user).values_list('challenge_id', flat=True)
    )
    suggested_challenges = (
        annotated_challenges_qs()
        .filter(status__in=[Challenge.Status.OPEN, Challenge.Status.IN_REVIEW])
        .exclude(id__in=exclude_ids)
        .order_by('-vote_count', '-created_at')[:6]
    )

    # Recent activity: last 10 votes cast, last 5 comments
    recent_votes = (
        ChallengeVote.objects.filter(user=user)
        .select_related('challenge', 'challenge__category')
        .order_by('-id')[:5]
    )

    # Stats for profile strip
    total_endorsements = sum(c.vote_count for c in my_challenges)
    total_solutions = my_proposals.count()

    return render(
        request,
        'challenges/dashboard.html',
        {
            'my_challenges': my_challenges,
            'my_proposals': my_proposals,
            'my_partnerships': my_partnerships,
            'saved_challenges': saved_challenges,
            'upcoming_milestones': upcoming_milestones,
            'pledge_total': pledge_total,
            'pledge_count': pledge_count,
            'suggested_challenges': suggested_challenges,
            'recent_votes': recent_votes,
            'total_endorsements': total_endorsements,
            'total_solutions': total_solutions,
            'today': today,
        },
    )


@login_required
@require_POST
def toggle_challenge_bookmark_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    bookmark, created = ChallengeBookmark.objects.get_or_create(challenge=challenge, user=request.user)
    if not created:
        bookmark.delete()
        saved = False
    else:
        saved = True

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'saved': saved})

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('challenges:challenge_detail', slug=challenge.slug)


@login_required
@require_POST
def pledge_challenge_view(request, slug):
    challenge = get_object_or_404(Challenge, slug=slug)
    form = FundingPledgeForm(request.POST)
    if form.is_valid():
        with transaction.atomic():
            pledge = form.save(commit=False)
            pledge.challenge = challenge
            pledge.sponsor = request.user
            pledge.organization = request.user.organization
            pledge.save()
            Challenge.objects.filter(pk=challenge.pk).update(
                funding_pledged=F('funding_pledged') + pledge.amount
            )
        messages.success(request, f'Thank you! Pledged ${pledge.amount:,.0f} toward "{challenge.title}".')
    else:
        messages.error(request, 'Please enter a valid pledge amount.')
    return redirect('challenges:challenge_detail', slug=challenge.slug)


def quick_search_api_view(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})

    results = []
    for c in Challenge.objects.filter(Q(title__icontains=query) | Q(location__icontains=query) | Q(tags__icontains=query))[:4]:
        results.append({
            'type': 'Challenge',
            'title': c.title,
            'subtitle': f"{c.category.name} · {c.location}",
            'url': reverse('challenges:challenge_detail', kwargs={'slug': c.slug}),
        })
    for org in Organization.objects.filter(Q(name__icontains=query) | Q(sector__icontains=query))[:3]:
        results.append({
            'type': org.get_org_type_display(),
            'title': org.name,
            'subtitle': org.location or org.sector,
            'url': reverse('accounts:organization_detail', kwargs={'slug': org.slug}),
        })
    for p in Partnership.objects.filter(Q(title__icontains=query) | Q(resource_commitment__icontains=query))[:2]:
        results.append({
            'type': 'Partnership',
            'title': p.title,
            'subtitle': p.get_status_display(),
            'url': reverse('challenges:partnership_detail', kwargs={'pk': p.pk}),
        })
    return JsonResponse({'results': results})


def _is_platform_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser or user.role == User.Role.ADMIN)


@login_required
def admin_dashboard_view(request):
    if not _is_platform_admin(request.user):
        return HttpResponseForbidden('Administrator access required.')

    UserModel = get_user_model()
    users_qs = UserModel.objects.select_related('organization').order_by('-date_joined')
    organizations_qs = Organization.objects.annotate(
        member_count=Count('members', distinct=True),
    ).order_by('is_verified', 'name')
    challenges_qs = annotated_challenges_qs().order_by('-created_at')
    partnerships_qs = Partnership.objects.select_related(
        'challenge',
        'lead_university',
        'industry_partner',
    ).prefetch_related('milestones').order_by('-created_at')

    total_pledged = Challenge.objects.aggregate(total=Sum('funding_pledged'))['total'] or 0

    metrics = {
        'users': users_qs.count(),
        'organizations': organizations_qs.count(),
        'unverified_orgs': organizations_qs.filter(is_verified=False).count(),
        'challenges': challenges_qs.count(),
        'partnerships': partnerships_qs.count(),
        'solutions': SolutionProposal.objects.count(),
        'total_pledged': total_pledged,
    }

    return render(
        request,
        'challenges/admin_dashboard.html',
        {
            'metrics': metrics,
            'users_list': users_qs[:25],
            'organizations_list': organizations_qs[:25],
            'challenges_list': challenges_qs[:25],
            'partnerships_list': partnerships_qs[:25],
            'challenge_statuses': Challenge.Status.choices,
            'partnership_statuses': Partnership.Status.choices,
        },
    )


@login_required
@require_POST
def admin_toggle_user_verify_view(request, user_id):
    if not _is_platform_admin(request.user):
        return HttpResponseForbidden('Administrator access required.')
    UserModel = get_user_model()
    target = get_object_or_404(UserModel, pk=user_id)
    target.is_verified = not target.is_verified
    target.save(update_fields=['is_verified'])
    messages.success(request, f'Updated verification for {target.username}.')
    return redirect('challenges:admin_dashboard')


@login_required
@require_POST
def admin_toggle_org_verify_view(request, org_id):
    if not _is_platform_admin(request.user):
        return HttpResponseForbidden('Administrator access required.')
    org = get_object_or_404(Organization, pk=org_id)
    org.is_verified = not org.is_verified
    org.save(update_fields=['is_verified'])
    messages.success(request, f'Organization "{org.name}" verification updated.')
    return redirect('challenges:admin_dashboard')


@login_required
@require_POST
def admin_update_challenge_view(request, challenge_id):
    if not _is_platform_admin(request.user):
        return HttpResponseForbidden('Administrator access required.')
    challenge = get_object_or_404(Challenge, pk=challenge_id)
    action = request.POST.get('action')
    if action == 'toggle_featured':
        challenge.is_featured = not challenge.is_featured
        challenge.save(update_fields=['is_featured'])
        messages.success(request, f'Updated featured flag for "{challenge.title}".')
    elif action == 'delete':
        title = challenge.title
        challenge.delete()
        messages.success(request, f'Deleted challenge "{title}".')
    else:
        new_status = request.POST.get('status')
        if new_status in dict(Challenge.Status.choices):
            challenge.status = new_status
            challenge.save(update_fields=['status'])
            messages.success(request, f'Updated "{challenge.title}" to {challenge.get_status_display()}.')
    return redirect('challenges:admin_dashboard')


@login_required
@require_POST
def admin_update_partnership_view(request, partnership_id):
    if not _is_platform_admin(request.user):
        return HttpResponseForbidden('Administrator access required.')
    partnership = get_object_or_404(Partnership, pk=partnership_id)
    new_status = request.POST.get('status')
    if new_status in dict(Partnership.Status.choices):
        partnership.status = new_status
        partnership.save(update_fields=['status'])
        messages.success(request, f'Updated partnership "{partnership.title}" to {partnership.get_status_display()}.')
    return redirect('challenges:admin_dashboard')


def ai_agent_view(request):
    """Dedicated CivicBridge AI Agent studio introducing AI capabilities and live chat."""
    stats = {
        'challenges': Challenge.objects.count(),
        'organizations': Organization.objects.count(),
        'partnerships': Partnership.objects.count(),
        'solutions': SolutionProposal.objects.count(),
    }
    return render(
        request,
        'challenges/ai_agent.html',
        {'stats': stats, 'ai_providers': get_ai_provider_status()},
    )


@require_POST
def api_ai_chat_view(request):
    """JSON chat endpoint for CivicBridge AI Agent (drawer + dedicated studio)."""
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        payload = {}
    query = payload.get('message') or request.POST.get('message', '')
    provider = payload.get('provider') or 'auto'
    result = ask_civicbridge_agent(query, user=request.user, provider=provider)
    return JsonResponse(result)


@login_required
@require_POST
def api_ai_draft_challenge_view(request):
    """AI drafting assistant for challenge creation/editing."""
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        payload = {}
    draft = draft_challenge_with_ai(
        title=payload.get('title', ''),
        category_name=payload.get('category', ''),
        location=payload.get('location', ''),
        provider=payload.get('provider', 'auto'),
    )
    return JsonResponse(draft)


@login_required
@require_POST
def api_ai_draft_solution_view(request, slug):
    """AI proposal copilot for drafting a technical solution to a challenge."""
    challenge = get_object_or_404(Challenge, slug=slug)
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        payload = {}
    org_name = request.user.organization.name if request.user.organization else ''
    draft = draft_solution_with_ai(
        challenge,
        org_name=org_name,
        provider=payload.get('provider', 'auto'),
    )
    return JsonResponse(draft)


@require_POST
def api_ai_analyze_challenge_view(request, slug):
    """AI feasibility, skillset & risk analyzer for Challenge Detail."""
    challenge = get_object_or_404(Challenge, slug=slug)
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        payload = {}
    analysis = analyze_challenge_feasibility(challenge, provider=payload.get('provider', 'auto'))
    return JsonResponse(analysis)


@login_required
@require_POST
def api_ai_generate_milestones_view(request, pk):
    """AI milestone suggestion generator for Partnership Detail."""
    partnership = get_object_or_404(Partnership.objects.select_related('challenge'), pk=pk)
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        payload = {}
    result = generate_partnership_milestones(partnership, provider=payload.get('provider', 'auto'))
    return JsonResponse(result)
