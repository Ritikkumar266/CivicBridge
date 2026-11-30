from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import Organization, generate_unique_slug


class Category(models.Model):
    """Societal domain category for challenges."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=40, default='globe')
    color = models.CharField(max_length=24, default='indigo')
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Category, self.name, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Challenge(models.Model):
    """Crowdsourced societal challenge seeking collaborative solutions."""

    class Urgency(models.TextChoices):
        CRITICAL = 'CRITICAL', 'Critical'
        HIGH = 'HIGH', 'High Priority'
        MEDIUM = 'MEDIUM', 'Moderate'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open for Solutions'
        IN_REVIEW = 'IN_REVIEW', 'Under Review'
        MATCHED = 'MATCHED', 'Partners Matched'
        IN_PROGRESS = 'IN_PROGRESS', 'Active R&D'
        PILOTING = 'PILOTING', 'Field Pilot'
        RESOLVED = 'RESOLVED', 'Deployed & Solved'

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    summary = models.CharField(max_length=320)
    problem_statement = models.TextField()
    impact_metrics = models.TextField(
        help_text='Measurable outcomes expected if this challenge is solved',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='challenges',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_challenges',
    )
    location = models.CharField(max_length=140)
    target_beneficiaries = models.CharField(max_length=160, blank=True)
    urgency = models.CharField(
        max_length=16,
        choices=Urgency.choices,
        default=Urgency.HIGH,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    funding_goal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    funding_pledged = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tags = models.CharField(max_length=255, blank=True)
    cover_image = models.ImageField(upload_to='challenges/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Challenge, self.title, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def funding_progress_pct(self):
        if not self.funding_goal or self.funding_goal <= 0:
            return 0
        pct = int((self.funding_pledged / self.funding_goal) * 100)
        return min(100, max(0, pct))

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(',') if t.strip()]

    @property
    def urgency_badge_classes(self):
        mapping = {
            self.Urgency.CRITICAL: 'bg-rose-50 text-rose-700 ring-rose-600/20',
            self.Urgency.HIGH: 'bg-amber-50 text-amber-700 ring-amber-600/20',
            self.Urgency.MEDIUM: 'bg-slate-100 text-slate-700 ring-slate-500/20',
        }
        return mapping.get(self.urgency, 'bg-slate-100 text-slate-700 ring-slate-500/20')

    @property
    def status_badge_classes(self):
        mapping = {
            self.Status.OPEN: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
            self.Status.IN_REVIEW: 'bg-sky-50 text-sky-700 ring-sky-600/20',
            self.Status.MATCHED: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
            self.Status.IN_PROGRESS: 'bg-violet-50 text-violet-700 ring-violet-600/20',
            self.Status.PILOTING: 'bg-teal-50 text-teal-700 ring-teal-600/20',
            self.Status.RESOLVED: 'bg-slate-900 text-white ring-slate-900/20',
        }
        return mapping.get(self.status, 'bg-slate-100 text-slate-700 ring-slate-500/20')


class ChallengeVote(models.Model):
    """Community upvote indicating urgency and public support for a challenge."""

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='votes',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenge_votes',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('challenge', 'user')

    def __str__(self):
        return f"{self.user.username} -> {self.challenge.title}"


class SolutionProposal(models.Model):
    """Research, engineering, or deployment proposal submitted for a challenge."""

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        SHORTLISTED = 'SHORTLISTED', 'Shortlisted'
        SELECTED = 'SELECTED', 'Selected for Partnership'
        IMPLEMENTING = 'IMPLEMENTING', 'In Implementation'
        COMPLETED = 'COMPLETED', 'Completed'

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='solutions',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='proposals',
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proposals',
    )
    title = models.CharField(max_length=200)
    approach_summary = models.TextField()
    methodology = models.TextField()
    expected_timeline = models.CharField(max_length=120)
    estimated_budget = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    trl_level = models.PositiveSmallIntegerField(
        default=4,
        help_text='Technology Readiness Level (1 = Basic Research, 9 = Proven System)',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.challenge.title})"

    @property
    def status_badge_classes(self):
        mapping = {
            self.Status.SUBMITTED: 'bg-slate-100 text-slate-700 ring-slate-500/20',
            self.Status.SHORTLISTED: 'bg-amber-50 text-amber-700 ring-amber-600/20',
            self.Status.SELECTED: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
            self.Status.IMPLEMENTING: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
            self.Status.COMPLETED: 'bg-slate-900 text-white ring-slate-900/20',
        }
        return mapping.get(self.status, 'bg-slate-100 text-slate-700 ring-slate-500/20')


class SolutionVote(models.Model):
    """Peer endorsement/upvote on a proposed solution."""

    solution = models.ForeignKey(
        SolutionProposal,
        on_delete=models.CASCADE,
        related_name='votes',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='solution_votes',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('solution', 'user')


class Partnership(models.Model):
    """Formal University-Industry-Community collaboration tackling a challenge."""

    class Status(models.TextChoices):
        PROPOSED = 'PROPOSED', 'Proposed'
        ACTIVE = 'ACTIVE', 'Active Collaboration'
        MILESTONE_REVIEW = 'MILESTONE_REVIEW', 'Pilot / Milestone Review'
        COMPLETED = 'COMPLETED', 'Completed'

    class CommitmentType(models.TextChoices):
        RESEARCH_GRANT = 'RESEARCH_GRANT', 'Sponsored R&D Grant'
        PILOT_DEPLOYMENT = 'PILOT_DEPLOYMENT', 'Field Pilot & Deployment'
        PROTOTYPING = 'PROTOTYPING', 'Joint Lab Prototyping'
        MENTORSHIP = 'MENTORSHIP', 'Technical Mentorship & Talent'
        DATA_ACCESS = 'DATA_ACCESS', 'Open Data & Infrastructure'

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='partnerships',
    )
    solution = models.ForeignKey(
        SolutionProposal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='partnerships',
    )
    title = models.CharField(max_length=200)
    lead_university = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='university_partnerships',
    )
    industry_partner = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='industry_partnerships',
    )
    civic_partner = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='civic_partnerships',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_partnerships',
    )
    commitment_type = models.CharField(
        max_length=24,
        choices=CommitmentType.choices,
        default=CommitmentType.PROTOTYPING,
    )
    resource_commitment = models.CharField(max_length=255)
    summary = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    start_date = models.DateField(null=True, blank=True)
    target_end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def completion_percentage(self):
        total = self.milestones.count()
        if total == 0:
            return 0
        done = self.milestones.filter(status=Milestone.Status.COMPLETED).count()
        return int((done / total) * 100)

    @property
    def status_badge_classes(self):
        mapping = {
            self.Status.PROPOSED: 'bg-amber-50 text-amber-700 ring-amber-600/20',
            self.Status.ACTIVE: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
            self.Status.MILESTONE_REVIEW: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
            self.Status.COMPLETED: 'bg-slate-900 text-white ring-slate-900/20',
        }
        return mapping.get(self.status, 'bg-slate-100 text-slate-700 ring-slate-500/20')


class Milestone(models.Model):
    """Execution milestone inside a University-Industry partnership."""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    partnership = models.ForeignKey(
        Partnership,
        on_delete=models.CASCADE,
        related_name='milestones',
    )
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    deliverable_notes = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['order', 'due_date', 'id']

    def save(self, *args, **kwargs):
        if self.status == self.Status.COMPLETED and not self.completed_at:
            self.completed_at = timezone.now()
        elif self.status != self.Status.COMPLETED:
            self.completed_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.partnership.title} - {self.title}"


class DiscussionComment(models.Model):
    """Open discussion comment on a challenge or solution proposal."""

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    solution = models.ForeignKey(
        SolutionProposal,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='comments',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Comment by {self.author.username} on {self.challenge.title}"


class ChallengeBookmark(models.Model):
    """Saved challenge in a user's collaboration workspace."""

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='bookmarks',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookmarked_challenges',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('challenge', 'user')

    def __str__(self):
        return f"{self.user.username} saved {self.challenge.title}"


class FundingPledge(models.Model):
    """Direct grant, equipment, or co-funding pledge toward a challenge."""

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='pledges',
    )
    sponsor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='funding_pledges',
    )
    organization = models.ForeignKey(
        Organization,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pledges',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    note = models.CharField(max_length=220, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"${self.amount} pledge for {self.challenge.title}"
