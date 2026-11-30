import re

from accounts.models import Organization


def _tokenize(text):
    return set(re.findall(r'[a-z0-9]{3,}', (text or '').lower()))


def recommend_partners_for_challenge(challenge, limit=4):
    """Score universities and industry partners by domain, tags, and location overlap."""
    challenge_tokens = _tokenize(
        f"{challenge.title} {challenge.summary} {challenge.tags} {challenge.category.name}"
    )
    challenge_loc_tokens = _tokenize(challenge.location)

    scored = []
    for org in Organization.objects.filter(
        org_type__in=[Organization.OrgType.UNIVERSITY, Organization.OrgType.INDUSTRY]
    ):
        org_tokens = _tokenize(f"{org.name} {org.sector} {org.focus_areas} {org.description}")
        org_loc_tokens = _tokenize(org.location)

        overlap = challenge_tokens & org_tokens
        loc_overlap = challenge_loc_tokens & org_loc_tokens

        # Base compatibility + weighted keyword and regional match
        raw_score = 45 + (len(overlap) * 14) + (len(loc_overlap) * 10)
        if org.is_verified:
            raw_score += 5
        score = min(98, raw_score)

        reasons = [token.title() for token in sorted(overlap)[:3]]
        if loc_overlap:
            reasons.append(f"Regional ({next(iter(loc_overlap)).title()})")

        scored.append(
            {
                'organization': org,
                'score': score,
                'reasons': reasons or [org.sector or 'Cross-Sector Capability'],
            }
        )

    scored.sort(key=lambda item: (-item['score'], item['organization'].name))
    universities = [item for item in scored if item['organization'].org_type == Organization.OrgType.UNIVERSITY][:limit]
    industries = [item for item in scored if item['organization'].org_type == Organization.OrgType.INDUSTRY][:limit]
    return {'universities': universities, 'industries': industries}
