from rest_framework import serializers

from accounts.models import Organization

from .models import Category, Challenge, Milestone, Partnership, SolutionProposal


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'icon', 'color', 'description')


class OrganizationSerializer(serializers.ModelSerializer):
    org_type_display = serializers.CharField(source='get_org_type_display', read_only=True)

    class Meta:
        model = Organization
        fields = (
            'id',
            'name',
            'slug',
            'org_type',
            'org_type_display',
            'sector',
            'location',
            'website',
            'focus_areas',
            'is_verified',
        )


class ChallengeSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    author_name = serializers.CharField(source='author.display_name', read_only=True)
    vote_count = serializers.IntegerField(read_only=True)
    solution_count = serializers.IntegerField(read_only=True)
    partnership_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Challenge
        fields = (
            'id',
            'title',
            'slug',
            'summary',
            'category',
            'author_name',
            'location',
            'target_beneficiaries',
            'urgency',
            'status',
            'funding_goal',
            'funding_pledged',
            'vote_count',
            'solution_count',
            'partnership_count',
            'created_at',
        )


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = ('id', 'title', 'status', 'due_date', 'order', 'completed_at')


class PartnershipSerializer(serializers.ModelSerializer):
    challenge_title = serializers.CharField(source='challenge.title', read_only=True)
    challenge_slug = serializers.CharField(source='challenge.slug', read_only=True)
    lead_university_name = serializers.CharField(source='lead_university.name', read_only=True)
    industry_partner_name = serializers.CharField(source='industry_partner.name', read_only=True)
    civic_partner_name = serializers.CharField(source='civic_partner.name', read_only=True)
    completion_percentage = serializers.IntegerField(read_only=True)
    milestones = MilestoneSerializer(many=True, read_only=True)

    class Meta:
        model = Partnership
        fields = (
            'id',
            'title',
            'challenge_title',
            'challenge_slug',
            'lead_university_name',
            'industry_partner_name',
            'civic_partner_name',
            'commitment_type',
            'resource_commitment',
            'status',
            'completion_percentage',
            'start_date',
            'target_end_date',
            'milestones',
        )
