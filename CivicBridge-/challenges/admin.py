from django.contrib import admin

from .models import (
    Category,
    Challenge,
    ChallengeBookmark,
    ChallengeVote,
    DiscussionComment,
    FundingPledge,
    Milestone,
    Partnership,
    SolutionProposal,
    SolutionVote,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'color')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'urgency', 'status', 'location', 'author', 'is_featured', 'created_at')
    list_filter = ('status', 'urgency', 'category', 'is_featured')
    search_fields = ('title', 'summary', 'problem_statement', 'location', 'tags')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(SolutionProposal)
class SolutionProposalAdmin(admin.ModelAdmin):
    list_display = ('title', 'challenge', 'organization', 'author', 'trl_level', 'status', 'created_at')
    list_filter = ('status', 'trl_level', 'organization')
    search_fields = ('title', 'approach_summary', 'methodology')


class MilestoneInline(admin.TabularInline):
    model = Milestone
    extra = 1


@admin.register(Partnership)
class PartnershipAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'challenge',
        'lead_university',
        'industry_partner',
        'commitment_type',
        'status',
        'created_at',
    )
    list_filter = ('status', 'commitment_type')
    search_fields = ('title', 'resource_commitment', 'summary')
    inlines = [MilestoneInline]


@admin.register(DiscussionComment)
class DiscussionCommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'challenge', 'solution', 'created_at')
    search_fields = ('body', 'author__username', 'challenge__title')


admin.site.register(ChallengeVote)
admin.site.register(ChallengeBookmark)
admin.site.register(FundingPledge)
admin.site.register(SolutionVote)
admin.site.register(Milestone)
