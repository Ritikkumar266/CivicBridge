from django.urls import path

from . import api_views, views

app_name = 'challenges'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-dashboard/users/<int:user_id>/verify/', views.admin_toggle_user_verify_view, name='admin_toggle_user_verify'),
    path('admin-dashboard/orgs/<int:org_id>/verify/', views.admin_toggle_org_verify_view, name='admin_toggle_org_verify'),
    path('admin-dashboard/challenges/<int:challenge_id>/update/', views.admin_update_challenge_view, name='admin_update_challenge'),
    path('admin-dashboard/partnerships/<int:partnership_id>/update/', views.admin_update_partnership_view, name='admin_update_partnership'),
    path('challenges/', views.challenge_list_view, name='challenge_list'),
    path('challenges/new/', views.challenge_create_view, name='challenge_create'),
    path('challenges/<slug:slug>/', views.challenge_detail_view, name='challenge_detail'),
    path('challenges/<slug:slug>/edit/', views.challenge_edit_view, name='challenge_edit'),
    path('challenges/<slug:slug>/vote/', views.toggle_challenge_vote_view, name='challenge_vote'),
    path('challenges/<slug:slug>/bookmark/', views.toggle_challenge_bookmark_view, name='challenge_bookmark'),
    path('challenges/<slug:slug>/pledge/', views.pledge_challenge_view, name='challenge_pledge'),
    path('challenges/<slug:slug>/propose/', views.solution_create_view, name='solution_create'),
    path('challenges/<slug:slug>/partner/', views.partnership_create_view, name='partnership_create'),
    path('solutions/<int:solution_id>/vote/', views.toggle_solution_vote_view, name='solution_vote'),
    path('solutions/<int:solution_id>/status/', views.solution_update_status_view, name='solution_status'),
    path('partnerships/', views.partnership_list_view, name='partnership_list'),
    path('partnerships/<int:pk>/', views.partnership_detail_view, name='partnership_detail'),
    path('milestones/<int:milestone_id>/status/', views.milestone_update_status_view, name='milestone_status'),
    # AI Agent & Copilots
    path('ai-agent/', views.ai_agent_view, name='ai_agent'),
    path('api/ai-agent/chat/', views.api_ai_chat_view, name='api_ai_chat'),
    path('api/ai-agent/draft-challenge/', views.api_ai_draft_challenge_view, name='api_ai_draft_challenge'),
    path('api/ai-agent/draft-solution/<slug:slug>/', views.api_ai_draft_solution_view, name='api_ai_draft_solution'),
    path('api/ai-agent/analyze-challenge/<slug:slug>/', views.api_ai_analyze_challenge_view, name='api_ai_analyze_challenge'),
    path('api/ai-agent/generate-milestones/<int:pk>/', views.api_ai_generate_milestones_view, name='api_ai_generate_milestones'),
    # JSON REST API endpoints
    path('api/quick-search/', views.quick_search_api_view, name='api_quick_search'),
    path('api/challenges/', api_views.ChallengeListAPIView.as_view(), name='api_challenges'),
    path('api/partnerships/', api_views.PartnershipListAPIView.as_view(), name='api_partnerships'),
    path('api/organizations/', api_views.OrganizationListAPIView.as_view(), name='api_organizations'),
]
