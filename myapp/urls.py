# myapp/urls.py - COMPLETE VERSION

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # ==================== AUTHENTICATION ====================
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),  # JWT refresh
    
    # ==================== PROFILE ====================
    path('profile/', views.get_profile, name='get_profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('profile/delete/', views.delete_profile, name='delete_profile'),
    
    # ==================== ELECTIONS (Voter Access) ====================
    path('elections/', views.election_list, name='election_list'),
    path('elections/<int:pk>/', views.election_detail, name='election_detail'),
    
    # ==================== ELECTIONS (Admin Only) ====================
    path('elections/create/', views.create_election, name='create_election'),
    path('elections/<int:pk>/update/', views.update_election, name='update_election'),
    path('elections/<int:pk>/delete/', views.delete_election, name='delete_election'),
    path('admin/elections/', views.admin_election_list, name='admin_election_list'),
    
    # ==================== CANDIDATES (Public & Voter) ====================
    path('elections/<int:election_id>/candidates/', views.candidate_list, name='candidate_list'),
    path('candidates/<int:pk>/', views.candidate_detail, name='candidate_detail'),
    path('candidates/<int:pk>/full-details/', views.candidate_full_details, name='candidate_full_details'),
    
    # ==================== CANDIDATES (Admin Only) ====================
    path('candidates/create/', views.create_candidate, name='create_candidate'),
    path('candidates/<int:pk>/update/', views.update_candidate, name='update_candidate'),
    path('candidates/<int:pk>/delete/', views.delete_candidate, name='delete_candidate'),
    path('admin/candidates/', views.admin_candidate_list, name='admin_candidate_list'),
    
    # ==================== VOTING ====================
    path('elections/<int:election_id>/vote/', views.cast_vote, name='cast_vote'),
    path('elections/<int:election_id>/my-vote/', views.check_vote_status, name='check_vote_status'),
    path('my-votes/', views.my_votes, name='my_votes'),
    
    # ==================== RESULTS ====================
    path('elections/<int:election_id>/results/', views.election_results, name='election_results'),
    
    # ==================== ADMIN USER MANAGEMENT ====================
    path('admin/users/create/', views.admin_create_user, name='admin_create_user'),
    path('admin/users/', views.admin_user_list, name='admin_user_list'),
    path('admin/users/<int:user_id>/', views.admin_user_detail, name='admin_user_detail'),
    path('admin/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),

    # ==================== PARTY URLs ====================
    path('parties/', views.party_list, name='party_list'),
    path('parties/<int:pk>/', views.party_detail, name='party_detail'),
    path('parties/create/', views.create_party, name='create_party'),
    path('parties/<int:pk>/update/', views.update_party, name='update_party'),
    path('parties/<int:pk>/delete/', views.delete_party, name='delete_party'),
    
    # ==================== PARTY PROMISE URLs ====================
    path('party-promises/', views.party_promise_list, name='party_promise_list'),
    path('party-promises/<int:pk>/', views.party_promise_detail, name='party_promise_detail'),
    path('party-promises/create/', views.create_party_promise, name='create_party_promise'),
    path('party-promises/<int:pk>/update/', views.update_party_promise, name='update_party_promise'),
    path('party-promises/<int:pk>/delete/', views.delete_party_promise, name='delete_party_promise'),
]