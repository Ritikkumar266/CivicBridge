from django.db.models import Count
from rest_framework import generics

from accounts.models import Organization

from .models import Challenge, Partnership
from .serializers import (
    ChallengeSerializer,
    OrganizationSerializer,
    PartnershipSerializer,
)


class ChallengeListAPIView(generics.ListAPIView):
    serializer_class = ChallengeSerializer

    def get_queryset(self):
        qs = (
            Challenge.objects.select_related('category', 'author')
            .annotate(
                vote_count=Count('votes', distinct=True),
                solution_count=Count('solutions', distinct=True),
                partnership_count=Count('partnerships', distinct=True),
            )
            .order_by('-vote_count', '-created_at')
        )
        category = self.request.query_params.get('category')
        status = self.request.query_params.get('status')
        if category:
            qs = qs.filter(category__slug=category)
        if status:
            qs = qs.filter(status=status)
        return qs


class PartnershipListAPIView(generics.ListAPIView):
    serializer_class = PartnershipSerializer
    queryset = Partnership.objects.select_related(
        'challenge',
        'lead_university',
        'industry_partner',
        'civic_partner',
    ).prefetch_related('milestones')


class OrganizationListAPIView(generics.ListAPIView):
    serializer_class = OrganizationSerializer
    queryset = Organization.objects.all()
