import json
import os
import re
import urllib.error
import urllib.request

from django.db.models import Count, Q
from django.urls import reverse

from accounts.models import Organization

from .models import Challenge, Partnership, SolutionProposal


def _tokenize(text):
    return set(re.findall(r'[a-z0-9]{3,}', (text or '').lower()))


def get_ai_provider_status():
    """Return configuration status for Gemini, Grok (xAI), and Built-in CivicBridge AI."""
    gemini_key = bool(os.environ.get('GEMINI_API_KEY', '').strip())
    grok_key = bool((os.environ.get('GROK_API_KEY') or os.environ.get('XAI_API_KEY') or '').strip())
    return {
        'gemini': gemini_key,
        'grok': grok_key,
        'builtin': True,
    }


def _call_gemini(prompt, system_context=''):
    """Call Google Gemini REST API if GEMINI_API_KEY is configured."""
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not api_key:
        return None
    url = (
        'https://generativelanguage.googleapis.com/v1beta/models/'
        f'gemini-2.0-flash:generateContent?key={api_key}'
    )
    full_text = f"{system_context}\n\n{prompt}".strip() if system_context else prompt
    payload = {'contents': [{'parts': [{'text': full_text}]}]}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data['candidates'][0]['content']['parts'][0]['text'].strip()
    except (urllib.error.URLError, KeyError, IndexError, TimeoutError, ValueError):
        return None


def _call_grok(prompt, system_context=''):
    """Call xAI Grok REST API if GROK_API_KEY or XAI_API_KEY is configured."""
    api_key = (os.environ.get('GROK_API_KEY') or os.environ.get('XAI_API_KEY') or '').strip()
    if not api_key:
        return None
    url = 'https://api.x.ai/v1/chat/completions'
    messages = []
    if system_context:
        messages.append({'role': 'system', 'content': system_context})
    messages.append({'role': 'user', 'content': prompt})
    payload = {
        'model': os.environ.get('GROK_MODEL', 'grok-3-mini'),
        'messages': messages,
        'temperature': 0.4,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data['choices'][0]['message']['content'].strip()
    except (urllib.error.URLError, KeyError, IndexError, TimeoutError, ValueError):
        return None


def _run_llm(prompt, system_context='', provider='auto'):
    """Route prompt to Gemini, Grok, or auto-fallback; returns (text, engine_label)."""
    choice = (provider or 'auto').lower().strip()
    if choice == 'builtin':
        return None, 'CivicBridge Built-in AI'

    if choice == 'gemini':
        res = _call_gemini(prompt, system_context)
        return (res, 'Google Gemini') if res else (None, 'CivicBridge Built-in AI')

    if choice == 'grok':
        res = _call_grok(prompt, system_context)
        return (res, 'Grok (xAI)') if res else (None, 'CivicBridge Built-in AI')

    # Auto mode: try Gemini first, then Grok
    res = _call_gemini(prompt, system_context)
    if res:
        return res, 'Google Gemini'
    res = _call_grok(prompt, system_context)
    if res:
        return res, 'Grok (xAI)'
    return None, 'CivicBridge Built-in AI'


def _detect_domain_profile(text):
    """Return rich domain-specific guidance across 6+ societal fields."""
    lower = (text or '').lower()
    if any(k in lower for k in ['water', 'flood', 'sanitation', 'river', 'rain', 'borewell']):
        return {
            'field': 'Clean Water & Sanitation',
            'focus': 'low-cost decentralized filtration, watershed telemetry, and community water-quality monitoring',
            'metrics': (
                "1) Reduce water contamination or loss by 40% within 9 months.\n"
                "2) Deploy 15+ IoT water-quality sensor nodes with 95% uptime.\n"
                "3) Cut household purification cost by 30%."
            ),
            'tags': 'Clean Water, Filtration, IoT Sensors, Public Health',
            'skills': 'Hydrology, Membrane Chemistry, Embedded IoT, Municipal Engineering',
            'risks': 'Sensor fouling in high-turbidity water and lack of local filter cartridge supply.',
            'mitigation': 'Use self-cleaning pre-filters and train village water committees for maintenance.',
        }
    if any(k in lower for k in ['solar', 'energy', 'grid', 'power', 'microgrid', 'battery', 'wind']):
        return {
            'field': 'Clean Energy & Microgrids',
            'focus': 'modular solar-DC microgrids, second-life battery storage, and smart load shedding',
            'metrics': (
                "1) Deliver 99% clean backup power uptime for critical community loads.\n"
                "2) Replace 55% of diesel generator runtime within 12 months.\n"
                "3) Train 25 local technicians on microgrid diagnostics."
            ),
            'tags': 'Clean Energy, Solar Microgrid, Battery Storage, Resilience',
            'skills': 'Power Electronics, Grid Telemetry, Renewable Systems, Field Maintenance',
            'risks': 'Battery thermal degradation and peak evening load spikes.',
            'mitigation': 'Add passive thermal enclosures and automated priority-load controllers.',
        }
    if any(k in lower for k in ['forest', 'tree', 'climate', 'air', 'soil', 'biodiversity', 'carbon']):
        return {
            'field': 'Forestry, Climate & Ecology',
            'focus': 'native reforestation, satellite/drone canopy monitoring, and soil carbon restoration',
            'metrics': (
                "1) Increase native sapling survival rate above 82% across pilot hectares.\n"
                "2) Map canopy & soil moisture quarterly using remote sensing.\n"
                "3) Engage 500+ community forest stewards and local schools."
            ),
            'tags': 'Forestry, Climate Action, Remote Sensing, Biodiversity',
            'skills': 'Ecology, GIS & Drone Mapping, Soil Science, Community Forestry',
            'risks': 'Dry-season sapling mortality and grazing pressure in open plots.',
            'mitigation': 'Pair hydrogel root retention with community-managed agroforestry buffers.',
        }
    if any(k in lower for k in ['health', 'clinic', 'medical', 'nutrition', 'telemedicine', 'maternal']):
        return {
            'field': 'Public Health & MedTech',
            'focus': 'point-of-care diagnostics, cold-chain reliability, and offline-first telemedicine workflows',
            'metrics': (
                "1) Cut diagnostic turnaround time by 50% across rural clinics.\n"
                "2) Serve 5,000+ patients during the 6-month pilot.\n"
                "3) Achieve 90%+ frontline health worker adoption."
            ),
            'tags': 'Public Health, MedTech, Diagnostics, Telemedicine',
            'skills': 'Biomedical Engineering, Clinical Informatics, Regulatory QA, Community Health',
            'risks': 'Intermittent cellular connectivity and clinical device calibration drift.',
            'mitigation': 'Build offline-first sync queues and automated monthly calibration alerts.',
        }
    if any(k in lower for k in ['mobility', 'traffic', 'transport', 'bus', 'ev', 'road', 'urban']):
        return {
            'field': 'Urban Mobility & Smart Cities',
            'focus': 'multimodal transit optimization, EV last-mile charging, and pedestrian safety analytics',
            'metrics': (
                "1) Reduce peak-corridor commute delays by 25% in target zones.\n"
                "2) Increase shared/EV last-mile ridership by 35%.\n"
                "3) Publish open GTFS & safety telemetry dashboards."
            ),
            'tags': 'Urban Mobility, Smart Cities, Transit AI, Clean Transport',
            'skills': 'Transport Engineering, Computer Vision, Edge Telemetry, Urban Planning',
            'risks': 'Fragmented municipal data formats and weather-related sensor noise.',
            'mitigation': 'Adopt open GTFS/OCPI standards and multi-sensor fusion.',
        }
    if any(k in lower for k in ['waste', 'plastic', 'recycle', 'agri', 'crop', 'farmer', 'food']):
        return {
            'field': 'Circular Economy & AgriTech',
            'focus': 'circular waste-to-value processing, solar cold chains, and precision crop advisory',
            'metrics': (
                "1) Divert 60+ tons of municipal/agri waste into reusable feedstock.\n"
                "2) Reduce post-harvest spoilage by 40% for participating farmers.\n"
                "3) Generate measurable net income uplift for local cooperatives."
            ),
            'tags': 'Circular Economy, AgriTech, Zero Waste, Cold Chain',
            'skills': 'Bioprocessing, Supply Chain IoT, Agronomy, Industrial Design',
            'risks': 'Inconsistent feedstock sorting and seasonal volume swings.',
            'mitigation': 'Incentivize source segregation via cooperative buy-back hubs.',
        }
    return {
        'field': 'Civic Innovation & Sustainability',
        'focus': 'evidence-based civic engineering, open telemetry, and university-industry co-deployment',
        'metrics': (
            "1) Deliver measurable service improvements for 2,500+ residents within 6 months.\n"
            "2) Validate a field-ready prototype with university & industry partners.\n"
            "3) Publish open replication benchmarks."
        ),
        'tags': 'Civic Tech, R&D Pilot, Open Innovation, Community Impact',
        'skills': 'Systems Engineering, Field Research, Data Analytics, Product Manufacturing',
        'risks': 'Scope creep during transition from lab prototype to field deployment.',
        'mitigation': 'Lock 3 clear milestone gates with shared KPIs before field rollout.',
    }


def ask_civicbridge_agent(query, user=None, provider='auto'):
    """Ground-aware CivicBridge AI Copilot supporting Gemini, Grok, and Built-in AI."""
    clean_query = (query or '').strip()
    if not clean_query:
        return {
            'reply': (
                "Hi! I'm **CivicBridge AI**, your multi-field collaboration copilot. Ask me about "
                "Water, Clean Energy, Forestry & Climate, Healthcare, Urban Mobility, or AgriTech "
                "challenges — or ask me to recommend university labs and industry partners."
            ),
            'cards': [],
            'suggestions': [
                'Find water or clean energy challenges',
                'Recommend top university partners',
                'Show active pilots',
                'How does TRL scoring work?',
            ],
            'engine': 'CivicBridge Built-in AI',
        }

    q_lower = clean_query.lower()
    tokens = [t for t in _tokenize(clean_query) if t not in {
        'find', 'show', 'what', 'which', 'how', 'the', 'and', 'for', 'with',
        'civicbridge', 'help', 'can', 'you', 'give', 'tell', 'about', 'are', 'idea', 'ideas',
    }]

    cards = []
    suggestions = [
        'Find challenges needing partners',
        'Top verified universities',
        'Suggest forestry & climate pilot ideas',
        'How does TRL scoring work?',
    ]

    challenge_qs = Challenge.objects.select_related('category').annotate(
        vote_count=Count('votes', distinct=True),
        solution_count=Count('solutions', distinct=True),
    )
    org_qs = Organization.objects.all()
    partnership_qs = Partnership.objects.select_related('challenge', 'lead_university', 'industry_partner')

    # Gather matching DB cards for grounding
    if any(w in q_lower for w in ['university', 'universities', 'industry', 'partner', 'partners', 'sponsor', 'lab', 'org']):
        filtered_orgs = org_qs
        if 'university' in q_lower or 'universities' in q_lower or 'lab' in q_lower:
            filtered_orgs = filtered_orgs.filter(org_type=Organization.OrgType.UNIVERSITY)
        elif 'industry' in q_lower or 'sponsor' in q_lower:
            filtered_orgs = filtered_orgs.filter(org_type=Organization.OrgType.INDUSTRY)
        if tokens:
            q_obj = Q()
            for tok in tokens:
                q_obj |= Q(name__icontains=tok) | Q(sector__icontains=tok) | Q(focus_areas__icontains=tok) | Q(location__icontains=tok)
            matched_orgs = list(filtered_orgs.filter(q_obj).distinct()[:4]) or list(filtered_orgs[:4])
        else:
            matched_orgs = list(filtered_orgs[:4])
        for org in matched_orgs:
            cards.append({
                'kind': org.get_org_type_display(),
                'title': org.name,
                'meta': f"{org.sector or 'Multidisciplinary'} · {org.location or 'Global'}",
                'url': reverse('accounts:organization_detail', kwargs={'slug': org.slug}),
            })
        builtin_reply = (
            f"I found **{len(cards)} partner organization(s)** matching your query. "
            "Inspect their capabilities or invite them into a challenge consortium."
        )
    elif any(w in q_lower for w in ['pilot', 'pilots', 'active', 'milestone', 'project']):
        for p in partnership_qs.order_by('-created_at')[:4]:
            cards.append({
                'kind': p.get_status_display(),
                'title': p.title,
                'meta': f"{p.completion_percentage()}% milestones complete · {p.challenge.title[:40]}",
                'url': reverse('challenges:partnership_detail', kwargs={'pk': p.pk}),
            })
        builtin_reply = f"Here are **{len(cards)} active University–Industry pilot(s)** currently tracked on CivicBridge."
    elif 'trl' in q_lower:
        builtin_reply = (
            "**Technology Readiness Level (TRL 1–9)** measures solution maturity on CivicBridge:\n"
            "• **TRL 1–3:** Research & lab proof-of-concept.\n"
            "• **TRL 4–6:** Validated prototype ready for industry co-funding.\n"
            "• **TRL 7–9:** Field pilot & community-scale deployment."
        )
    else:
        matched_challenges = challenge_qs
        if tokens:
            q_obj = Q()
            for tok in tokens:
                q_obj |= (
                    Q(title__icontains=tok)
                    | Q(summary__icontains=tok)
                    | Q(tags__icontains=tok)
                    | Q(location__icontains=tok)
                    | Q(category__name__icontains=tok)
                )
            matched_challenges = challenge_qs.filter(q_obj).distinct()
        if 'need' in q_lower or 'open' in q_lower:
            matched_challenges = matched_challenges.filter(
                status__in=[Challenge.Status.OPEN, Challenge.Status.IN_REVIEW]
            )
        matched_list = list(matched_challenges.order_by('-vote_count', '-created_at')[:4])
        if not matched_list:
            matched_list = list(challenge_qs.order_by('-vote_count', '-created_at')[:3])
        for ch in matched_list:
            cards.append({
                'kind': ch.category.name,
                'title': ch.title,
                'meta': f"{ch.get_status_display()} · {ch.vote_count} votes · {ch.solution_count} proposals",
                'url': reverse('challenges:challenge_detail', kwargs={'slug': ch.slug}),
            })
        domain_prof = _detect_domain_profile(clean_query)
        builtin_reply = (
            f"**{domain_prof['field']} Insight:** Focus on {domain_prof['focus']}.\n"
            f"I matched **{len(cards)} challenge(s)** on CivicBridge related to your request."
        )

    system_context = (
        "You are CivicBridge AI, an expert copilot for a platform connecting societal challenges "
        "with universities and industry partners across Water, Clean Energy, Forestry/Climate, "
        "Public Health, Urban Mobility, and AgriTech. "
        f"Live DB summary: {Challenge.objects.count()} challenges, {Organization.objects.count()} organizations, "
        f"{Partnership.objects.count()} partnerships. Grounded items: {[c['title'] for c in cards]}. "
        "Give a concise, practical, helpful response (under 140 words)."
    )
    llm_reply, engine = _run_llm(clean_query, system_context=system_context, provider=provider)

    return {
        'reply': llm_reply or builtin_reply,
        'cards': cards,
        'suggestions': suggestions,
        'engine': engine,
    }


def draft_challenge_with_ai(title, category_name='', location='', provider='auto'):
    """Generate structured summary, problem statement, impact metrics, and tags."""
    clean_title = (title or '').strip() or 'Community Sustainability Initiative'
    loc = (location or '').strip() or 'target local communities'
    cat = (category_name or '').strip() or 'Societal Innovation'
    profile = _detect_domain_profile(f"{clean_title} {cat}")

    summary = (
        f"Co-design and pilot a practical, scalable solution for \"{clean_title}\" in {loc}, "
        f"combining university R&D with industry deployment."
    )[:310]
    problem_statement = (
        f"Communities in {loc} face persistent infrastructure and operational challenges around {clean_title}. "
        f"Existing solutions are either cost-prohibitive or lack local maintainability.\n\n"
        f"Priority Technical Focus ({profile['field']}):\n"
        f"- {profile['focus']}\n"
        f"- Field-durable design with university validation and industry manufacturing support."
    )
    fallback = {
        'summary': summary,
        'problem_statement': problem_statement,
        'impact_metrics': profile['metrics'],
        'tags': profile['tags'],
        'engine': 'CivicBridge Built-in AI',
    }

    prompt = (
        f"Draft a societal challenge for CivicBridge.\n"
        f"Title: {clean_title}\nCategory: {cat}\nLocation: {loc}\n"
        'Return ONLY valid JSON with keys: "summary", "problem_statement", "impact_metrics", "tags".'
    )
    llm_text, engine = _run_llm(prompt, system_context='Return strict JSON only.', provider=provider)
    if llm_text:
        try:
            cleaned = re.sub(r'^```(?:json)?|```$', '', llm_text.strip(), flags=re.MULTILINE).strip()
            parsed = json.loads(cleaned)
            return {
                'summary': str(parsed.get('summary') or fallback['summary'])[:315],
                'problem_statement': str(parsed.get('problem_statement') or fallback['problem_statement']),
                'impact_metrics': str(parsed.get('impact_metrics') or fallback['impact_metrics']),
                'tags': str(parsed.get('tags') or fallback['tags'])[:250],
                'engine': engine,
            }
        except (ValueError, TypeError):
            pass
    return fallback


def draft_solution_with_ai(challenge, org_name='', provider='auto'):
    """Generate a structured R&D solution proposal tailored to a specific Challenge."""
    org_label = org_name.strip() if org_name else 'our multidisciplinary research & engineering team'
    profile = _detect_domain_profile(f"{challenge.title} {challenge.tags} {challenge.category.name}")
    fallback = {
        'title': f"Modular {profile['field'].split('&')[0].strip()} Pilot for {challenge.title[:75]}",
        'approach_summary': (
            f"{org_label} proposes a 3-stage collaborative R&D and deployment architecture addressing "
            f"\"{challenge.title}\" in {challenge.location}, focusing on {profile['focus']}."
        ),
        'methodology': (
            "Phase 1 — Lab Validation & Co-Design (Weeks 1–4): Baseline data audit, benchtop prototype, "
            "and stakeholder alignment.\n"
            "Phase 2 — Controlled Field Pilot (Weeks 5–10): Deploy pilot units with local civic leads "
            "and monitor telemetry KPIs.\n"
            "Phase 3 — Industry Scale & Handoff (Weeks 11–14): Cost optimization, operator training, and "
            "manufacturing readiness."
        ),
        'expected_timeline': '14 weeks (Lab Validation + Field Pilot)',
        'trl_level': 5,
        'engine': 'CivicBridge Built-in AI',
    }

    prompt = (
        f"Draft a university/industry R&D solution proposal for:\n"
        f"Challenge: {challenge.title}\nLocation: {challenge.location}\nSummary: {challenge.summary}\n"
        'Return ONLY valid JSON with keys: "title", "approach_summary", "methodology", "expected_timeline", "trl_level" (integer 1-9).'
    )
    llm_text, engine = _run_llm(prompt, system_context='Return strict JSON only.', provider=provider)
    if llm_text:
        try:
            cleaned = re.sub(r'^```(?:json)?|```$', '', llm_text.strip(), flags=re.MULTILINE).strip()
            parsed = json.loads(cleaned)
            trl = int(parsed.get('trl_level', 5))
            return {
                'title': str(parsed.get('title') or fallback['title'])[:190],
                'approach_summary': str(parsed.get('approach_summary') or fallback['approach_summary']),
                'methodology': str(parsed.get('methodology') or fallback['methodology']),
                'expected_timeline': str(parsed.get('expected_timeline') or fallback['expected_timeline'])[:110],
                'trl_level': max(1, min(9, trl)),
                'engine': engine,
            }
        except (ValueError, TypeError):
            pass
    return fallback


def analyze_challenge_feasibility(challenge, provider='auto'):
    """AI Feasibility, Risk & Resource Analyzer for Challenge Detail."""
    profile = _detect_domain_profile(f"{challenge.title} {challenge.tags} {challenge.category.name}")
    fallback = {
        'domain': profile['field'],
        'readiness_note': (
            f"High collaboration potential in {profile['field']}. Strongest pathway is pairing a "
            f"university lab for {profile['focus']} with an industry pilot sponsor."
        ),
        'skills_needed': profile['skills'],
        'key_risk': profile['risks'],
        'mitigation': profile['mitigation'],
        'engine': 'CivicBridge Built-in AI',
    }

    prompt = (
        f"Analyze technical feasibility & risks for CivicBridge challenge:\n"
        f"Title: {challenge.title}\nCategory: {challenge.category.name}\nLocation: {challenge.location}\n"
        f"Summary: {challenge.summary}\n"
        'Return ONLY valid JSON with keys: "domain", "readiness_note", "skills_needed", "key_risk", "mitigation".'
    )
    llm_text, engine = _run_llm(prompt, system_context='Return strict JSON only.', provider=provider)
    if llm_text:
        try:
            cleaned = re.sub(r'^```(?:json)?|```$', '', llm_text.strip(), flags=re.MULTILINE).strip()
            parsed = json.loads(cleaned)
            return {
                'domain': str(parsed.get('domain') or fallback['domain']),
                'readiness_note': str(parsed.get('readiness_note') or fallback['readiness_note']),
                'skills_needed': str(parsed.get('skills_needed') or fallback['skills_needed']),
                'key_risk': str(parsed.get('key_risk') or fallback['key_risk']),
                'mitigation': str(parsed.get('mitigation') or fallback['mitigation']),
                'engine': engine,
            }
        except (ValueError, TypeError):
            pass
    return fallback


def generate_partnership_milestones(partnership, provider='auto'):
    """Suggest 4 actionable execution milestones for a Partnership."""
    profile = _detect_domain_profile(f"{partnership.title} {partnership.challenge.title} {partnership.challenge.tags}")
    fallback_milestones = [
        {
            'title': 'Baseline Site & Telemetry Audit',
            'description': f"Audit field conditions in {partnership.challenge.location} and lock KPI targets for {profile['field']}.",
        },
        {
            'title': 'University Lab Prototype Validation',
            'description': f"Complete benchtop testing focused on {profile['focus']}.",
        },
        {
            'title': 'Industry Pilot Assembly & QA',
            'description': 'Fabricate pilot units, run safety checks, and train local field operators.',
        },
        {
            'title': 'Live Community Pilot & Impact Review',
            'description': 'Deploy in target community and publish verified 90-day outcome metrics.',
        },
    ]

    prompt = (
        f"Suggest 4 concrete project milestones for university-industry partnership '{partnership.title}' "
        f"solving '{partnership.challenge.title}'. "
        'Return ONLY a JSON array of 4 objects, each with "title" and "description".'
    )
    llm_text, engine = _run_llm(prompt, system_context='Return strict JSON array only.', provider=provider)
    if llm_text:
        try:
            cleaned = re.sub(r'^```(?:json)?|```$', '', llm_text.strip(), flags=re.MULTILINE).strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list) and len(parsed) >= 1:
                items = [
                    {
                        'title': str(m.get('title', 'Milestone'))[:160],
                        'description': str(m.get('description', '')),
                    }
                    for m in parsed[:4]
                ]
                return {'milestones': items, 'engine': engine}
        except (ValueError, TypeError):
            pass
    return {'milestones': fallback_milestones, 'engine': 'CivicBridge Built-in AI'}


def generate_challenge_ai_brief(challenge, recommended_partners):
    """Build an AI Matchmaking & Execution Brief for the Challenge Detail Smart Match tab."""
    unis = recommended_partners.get('universities') or []
    inds = recommended_partners.get('industries') or []

    top_uni = unis[0]['organization'].name if unis else 'a Partner University Lab'
    top_ind = inds[0]['organization'].name if inds else 'an Industry Deployment Sponsor'
    profile = _detect_domain_profile(f"{challenge.title} {challenge.tags} {challenge.category.name}")

    return {
        'headline': f"AI Recommended Consortium: {top_uni} × {top_ind}",
        'rationale': (
            f"For {profile['field']} in {challenge.location}, pairing {top_uni} ({profile['skills']}) "
            f"with {top_ind} for manufacturing and pilot co-funding maximizes field deployment success."
        ),
        'roadmap': [
            'Phase 1 (Weeks 1–3): Joint problem scoping & baseline telemetry audit',
            'Phase 2 (Weeks 4–9): University prototype validation & industry stress-testing',
            'Phase 3 (Weeks 10–14): Live community pilot & impact metric verification',
        ],
    }
