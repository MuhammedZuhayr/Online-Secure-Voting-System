# myapp/admin.py

from django.contrib import admin
from .models import Profile, Election, Candidate, Vote, Party, PartyPromise

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'voter_id', 'location', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'location', 'created_at')
    search_fields = ('user__username', 'voter_id', 'phone_number', 'location')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ('title', 'location', 'status', 'start_date', 'end_date', 'created_by', 'is_active')
    list_filter = ('status', 'location', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'location')
    readonly_fields = ('created_at', 'updated_at')
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Admins can see all elections
        return qs

@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ('name', 'party', 'election', 'vote_count')
    list_filter = ('election', 'party')
    search_fields = ('name', 'party')
    readonly_fields = ('vote_count', 'created_at', 'updated_at')  # Make vote_count read-only
    
    def get_readonly_fields(self, request, obj=None):
        # vote_count is always read-only
        return self.readonly_fields

@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'election', 'candidate', 'voted_at', 'ip_address')
    list_filter = ('election', 'voted_at')
    search_fields = ('user__username', 'candidate__name')
    readonly_fields = ('voted_at',)
    
    def has_add_permission(self, request):
        # Prevent manual vote creation in admin
        return False
    
    def has_change_permission(self, request, obj=None):
        # Prevent vote modification
        return False
    
@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ('party_name', 'leader_name', 'started_at', 'created_at')
    list_filter = ('started_at', 'created_at')
    search_fields = ('party_name', 'leader_name')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(PartyPromise)
class PartyPromiseAdmin(admin.ModelAdmin):
    list_display = ('party', 'election', 'promise', 'created_at')
    list_filter = ('party', 'election', 'created_at')
    search_fields = ('party__party_name', 'election__title', 'promise')
    readonly_fields = ('created_at', 'updated_at')