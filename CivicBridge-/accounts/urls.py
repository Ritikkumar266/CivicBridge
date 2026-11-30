from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('register/', views.register_view, name='register'),
    path('account-info/', views.account_info_view, name='account_info'),
    path('profile/', views.profile_view, name='profile'),
    path('organizations/', views.organization_list_view, name='organization_list'),
    path('organizations/new/', views.organization_create_view, name='organization_create'),
    path('organizations/<slug:slug>/', views.organization_detail_view, name='organization_detail'),
]
