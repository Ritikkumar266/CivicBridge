from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Organization
from challenges.matching import recommend_partners_for_challenge
from challenges.models import (
    Category,
    Challenge,
    ChallengeBookmark,
    ChallengeVote,
    FundingPledge,
    Milestone,
    Partnership,
    SolutionProposal,
)

User = get_user_model()


class CivicBridgePlatformTests(TestCase):
    def setUp(self):
        self.uni_org = Organization.objects.create(
            name='Test Tech University Lab',
            org_type=Organization.OrgType.UNIVERSITY,
            sector='Clean Water',
            location='Chennai',
        )
        self.ind_org = Organization.objects.create(
            name='GreenScale Corp',
            org_type=Organization.OrgType.INDUSTRY,
            sector='Manufacturing',
            location='Pune',
        )
        self.citizen = User.objects.create_user(
            username='citizen1',
            password='password123',
            role=User.Role.CITIZEN,
            first_name='Asha',
            last_name='Rao',
        )
        self.researcher = User.objects.create_user(
            username='researcher1',
            password='password123',
            role=User.Role.UNIVERSITY,
            organization=self.uni_org,
        )
        self.industry_user = User.objects.create_user(
            username='industry1',
            password='password123',
            role=User.Role.INDUSTRY,
            organization=self.ind_org,
        )
        self.category = Category.objects.create(name='Clean Water', icon='droplet', color='sky')
        self.challenge = Challenge.objects.create(
            title='Rural Borewell Filtration',
            summary='Need low-maintenance filtration for village schools.',
            problem_statement='High fluoride levels in borewells.',
            impact_metrics='Reduce fluoride below 1.0 mg/L.',
            category=self.category,
            author=self.citizen,
            location='Rajasthan',
            urgency=Challenge.Urgency.CRITICAL,
            funding_goal=Decimal('10000.00'),
            funding_pledged=Decimal('4500.00'),
        )

    def test_challenge_funding_progress_pct(self):
        self.assertEqual(self.challenge.funding_progress_pct, 45)

    def test_public_pages_render(self):
        for url_name in ['challenges:home', 'challenges:challenge_list', 'challenges:partnership_list', 'accounts:organization_list']:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200)

        detail_resp = self.client.get(
            reverse('challenges:challenge_detail', kwargs={'slug': self.challenge.slug})
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Rural Borewell Filtration')

    def test_challenge_create_requires_login_and_creates_record(self):
        url = reverse('challenges:challenge_create')
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.login(username='citizen1', password='password123')
        resp = self.client.post(
            url,
            {
                'title': 'Solar Vaccine Coolers',
                'category': self.category.pk,
                'urgency': Challenge.Urgency.HIGH,
                'location': 'Odisha',
                'target_beneficiaries': '15 clinics',
                'summary': 'Keep vaccines cold during outages.',
                'problem_statement': 'Frequent 10-hour grid cuts.',
                'impact_metrics': '99% uptime.',
                'funding_goal': '20000.00',
                'tags': 'Solar, Healthcare',
            },
        )
        self.assertEqual(resp.status_code, 302)
        created = Challenge.objects.get(title='Solar Vaccine Coolers')
        self.assertTrue(ChallengeVote.objects.filter(challenge=created, user=self.citizen).exists())

    def test_ajax_vote_toggle(self):
        self.client.login(username='researcher1', password='password123')
        vote_url = reverse('challenges:challenge_vote', kwargs={'slug': self.challenge.slug})

        resp_add = self.client.post(vote_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_add.status_code, 200)
        self.assertJSONEqual(resp_add.content, {'voted': True, 'vote_count': 1})

        resp_remove = self.client.post(vote_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_remove.status_code, 200)
        self.assertJSONEqual(resp_remove.content, {'voted': False, 'vote_count': 0})

    def test_solution_proposal_and_partnership_workflow(self):
        self.client.login(username='researcher1', password='password123')
        propose_url = reverse('challenges:solution_create', kwargs={'slug': self.challenge.slug})
        resp = self.client.post(
            propose_url,
            {
                'title': 'Gravity Biochar Filter',
                'organization': self.uni_org.pk,
                'approach_summary': 'Low-power adsorption column.',
                'methodology': 'Two-stage media column.',
                'expected_timeline': '12 weeks',
                'estimated_budget': '12000.00',
                'trl_level': 6,
            },
        )
        self.assertEqual(resp.status_code, 302)
        solution = SolutionProposal.objects.get(title='Gravity Biochar Filter')
        self.challenge.refresh_from_db()
        self.assertEqual(self.challenge.status, Challenge.Status.IN_REVIEW)

        # Only challenge author or staff can update solution status
        status_url = reverse('challenges:solution_status', kwargs={'solution_id': solution.pk})
        forbidden_resp = self.client.post(status_url, {'status': SolutionProposal.Status.SHORTLISTED})
        self.assertEqual(forbidden_resp.status_code, 403)

        self.client.login(username='citizen1', password='password123')
        ok_resp = self.client.post(status_url, {'status': SolutionProposal.Status.SHORTLISTED})
        self.assertEqual(ok_resp.status_code, 302)
        solution.refresh_from_db()
        self.assertEqual(solution.status, SolutionProposal.Status.SHORTLISTED)

        # Industry user forms a partnership around the solution
        self.client.login(username='industry1', password='password123')
        partner_url = reverse('challenges:partnership_create', kwargs={'slug': self.challenge.slug})
        p_resp = self.client.post(
            partner_url,
            {
                'title': 'Clean Water Pilot Consortium',
                'solution': solution.pk,
                'lead_university': self.uni_org.pk,
                'industry_partner': self.ind_org.pk,
                'commitment_type': Partnership.CommitmentType.PILOT_DEPLOYMENT,
                'resource_commitment': '$15,000 + 2 Engineers',
                'summary': 'Field deployment across 5 schools.',
                'start_date': date.today().isoformat(),
                'target_end_date': (date.today() + timedelta(days=60)).isoformat(),
            },
        )
        self.assertEqual(p_resp.status_code, 302)
        partnership = Partnership.objects.get(title='Clean Water Pilot Consortium')
        self.challenge.refresh_from_db()
        solution.refresh_from_db()
        self.assertEqual(self.challenge.status, Challenge.Status.MATCHED)
        self.assertEqual(solution.status, SolutionProposal.Status.SELECTED)
        self.assertEqual(partnership.milestones.count(), 1)

        # Update milestone status to completed
        milestone = partnership.milestones.first()
        m_url = reverse('challenges:milestone_status', kwargs={'milestone_id': milestone.pk})
        self.client.post(m_url, {'status': Milestone.Status.COMPLETED})
        milestone.refresh_from_db()
        self.assertIsNotNone(milestone.completed_at)
        self.assertEqual(partnership.completion_percentage, 100)

    def test_json_api_endpoints(self):
        for api_name in ['challenges:api_challenges', 'challenges:api_partnerships', 'challenges:api_organizations']:
            resp = self.client.get(reverse(api_name))
            self.assertEqual(resp.status_code, 200)

    def test_bookmark_pledge_matching_and_quick_search(self):
        self.client.login(username='industry1', password='password123')

        # AJAX bookmark toggle
        bm_url = reverse('challenges:challenge_bookmark', kwargs={'slug': self.challenge.slug})
        bm_add = self.client.post(bm_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertJSONEqual(bm_add.content, {'saved': True})
        self.assertTrue(ChallengeBookmark.objects.filter(challenge=self.challenge, user=self.industry_user).exists())

        bm_del = self.client.post(bm_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertJSONEqual(bm_del.content, {'saved': False})

        # Pledge funding
        pledge_url = reverse('challenges:challenge_pledge', kwargs={'slug': self.challenge.slug})
        p_resp = self.client.post(pledge_url, {'amount': '2500.00', 'note': 'Sensor pilot kit'})
        self.assertEqual(p_resp.status_code, 302)
        self.challenge.refresh_from_db()
        self.assertEqual(self.challenge.funding_pledged, Decimal('7000.00'))
        self.assertTrue(FundingPledge.objects.filter(challenge=self.challenge, sponsor=self.industry_user).exists())

        # Smart matchmaking
        matches = recommend_partners_for_challenge(self.challenge)
        self.assertEqual(matches['universities'][0]['organization'], self.uni_org)

        # Quick search API
        qs_resp = self.client.get(reverse('challenges:api_quick_search'), {'q': 'Borewell'})
        self.assertEqual(qs_resp.status_code, 200)
        self.assertIn('Rural Borewell Filtration', qs_resp.json()['results'][0]['title'])

    def test_register_shows_account_info_and_admin_dashboard(self):
        # Register new user -> auto signs in -> redirects to account info
        reg_resp = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new_innovator',
                'first_name': 'Kiran',
                'last_name': 'Patel',
                'email': 'kiran@example.org',
                'role': User.Role.CITIZEN,
                'title': 'Civic Organizer',
                'location': 'Surat',
                'expertise_tags': 'Clean Water, Community',
                'password1': 'StrongPass@2026',
                'password2': 'StrongPass@2026',
            },
        )
        self.assertRedirects(reg_resp, reverse('accounts:account_info'))
        info_resp = self.client.get(reverse('accounts:account_info'))
        self.assertEqual(info_resp.status_code, 200)
        self.assertContains(info_resp, 'new_innovator')
        self.assertContains(info_resp, 'kiran@example.org')

        # Non-admin cannot access admin dashboard
        self.assertEqual(self.client.get(reverse('challenges:admin_dashboard')).status_code, 403)
        self.client.logout()

        # Admin user login -> redirects to admin dashboard
        admin_user = User.objects.create_superuser(
            username='Admin',
            email='admin@civicbridge.org',
            password='Admin@123',
            role=User.Role.ADMIN,
        )
        login_resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'Admin', 'password': 'Admin@123'},
        )
        self.assertRedirects(login_resp, reverse('challenges:admin_dashboard'))

        dash_resp = self.client.get(reverse('challenges:admin_dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Admin Control Center')

        # Admin can verify an organization and feature a challenge
        self.client.post(reverse('challenges:admin_toggle_org_verify', kwargs={'org_id': self.uni_org.pk}))
        self.client.post(
            reverse('challenges:admin_update_challenge', kwargs={'challenge_id': self.challenge.pk}),
            {'action': 'toggle_featured'},
        )
        self.challenge.refresh_from_db()
        self.assertTrue(self.challenge.is_featured)
        self.assertEqual(admin_user.username, 'Admin')

    def test_ai_agent_and_copilot_endpoints(self):
        # AI Studio page loads and introduces CivicBridge AI
        studio_resp = self.client.get(reverse('challenges:ai_agent'))
        self.assertEqual(studio_resp.status_code, 200)
        self.assertContains(studio_resp, 'CivicBridge AI')

        # AI chat endpoint answers queries grounded in live records
        chat_resp = self.client.post(
            reverse('challenges:api_ai_chat'),
            data='{"message": "Find water challenges"}',
            content_type='application/json',
        )
        self.assertEqual(chat_resp.status_code, 200)
        chat_data = chat_resp.json()
        self.assertIn('reply', chat_data)
        self.assertTrue(len(chat_data['cards']) >= 1)

        # Authenticated users can auto-draft challenges & solutions with AI
        self.client.login(username='researcher1', password='password123')
        draft_c_resp = self.client.post(
            reverse('challenges:api_ai_draft_challenge'),
            data='{"title": "Solar Water Filtration", "location": "Pune"}',
            content_type='application/json',
        )
        self.assertEqual(draft_c_resp.status_code, 200)
        draft_c = draft_c_resp.json()
        self.assertIn('summary', draft_c)
        self.assertIn('problem_statement', draft_c)
        self.assertIn('impact_metrics', draft_c)

        draft_s_resp = self.client.post(
            reverse('challenges:api_ai_draft_solution', kwargs={'slug': self.challenge.slug}),
            data='{}',
            content_type='application/json',
        )
        self.assertEqual(draft_s_resp.status_code, 200)
        draft_s = draft_s_resp.json()
        self.assertIn('methodology', draft_s)
        self.assertEqual(draft_s['trl_level'], 5)

        # AI feasibility analyzer endpoint
        analyze_resp = self.client.post(
            reverse('challenges:api_ai_analyze_challenge', kwargs={'slug': self.challenge.slug}),
            data='{"provider": "grok"}',
            content_type='application/json',
        )
        self.assertEqual(analyze_resp.status_code, 200)
        analyze_data = analyze_resp.json()
        self.assertIn('skills_needed', analyze_data)
        self.assertIn('mitigation', analyze_data)

        # AI milestone suggester endpoint
        partnership = Partnership.objects.create(
            title='Water R&D Test Pilot',
            challenge=self.challenge,
            lead_university=self.uni_org,
            industry_partner=self.ind_org,
            resource_commitment='$10k',
            created_by=self.researcher,
        )
        ms_resp = self.client.post(
            reverse('challenges:api_ai_generate_milestones', kwargs={'pk': partnership.pk}),
            data='{"provider": "gemini"}',
            content_type='application/json',
        )
        self.assertEqual(ms_resp.status_code, 200)
        ms_data = ms_resp.json()
        self.assertEqual(len(ms_data['milestones']), 4)
