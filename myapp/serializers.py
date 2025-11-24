# myapp/serializers.py

from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Profile, Election, Candidate, Vote

# USER SERIALIZER
class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
    
    def get_role(self, obj):
        if obj.groups.filter(name='Admin').exists():
            return 'Admin'
        elif obj.groups.filter(name='Voter').exists():
            return 'Voter'
        return 'Unknown'

# PROFILE SERIALIZER
class ProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Profile
        fields = ['id', 'user', 'phone_number', 'date_of_birth', 'address', 
                  'profile_picture', 'voter_id', 'location', 'is_verified', 'created_at']

# REGISTRATION SERIALIZER
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True, label="Confirm Password")
    location = serializers.CharField(required=False, write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2', 'first_name', 'last_name', 'location']
    
    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords don't match")
        return data
    
    def create(self, validated_data):
        validated_data.pop('password2')
        location = validated_data.pop('location', '')
        
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        
        # Update profile with location
        if location:
            user.profile.location = location
            user.profile.save()
        
        return user

# NEW: ADMIN USER CREATION SERIALIZER
class AdminCreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    location = serializers.CharField(required=False)
    voter_id = serializers.CharField(required=False)
    role = serializers.ChoiceField(choices=['Admin', 'Voter'], default='Voter')
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 
                  'location', 'voter_id', 'role']
    
    def create(self, validated_data):
        location = validated_data.pop('location', '')
        voter_id = validated_data.pop('voter_id', '')
        role = validated_data.pop('role', 'Voter')
        
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        
        # Update profile
        user.profile.location = location
        user.profile.voter_id = voter_id
        user.profile.save()
        
        # Assign role
        from django.contrib.auth.models import Group
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.clear()
        user.groups.add(group)
        
        return user

# CANDIDATE SERIALIZER
class CandidateSerializer(serializers.ModelSerializer):
    election_title = serializers.CharField(source='election.title', read_only=True)
    election_location = serializers.CharField(source='election.location', read_only=True)
    
    class Meta:
        model = Candidate
        fields = ['id', 'election', 'election_title', 'election_location', 'name', 'party', 
                  'symbol', 'bio', 'manifesto', 'vote_count', 'created_at']
        read_only_fields = ['vote_count']

# ELECTION SERIALIZER
class ElectionSerializer(serializers.ModelSerializer):
    candidates = CandidateSerializer(many=True, read_only=True)
    candidate_count = serializers.SerializerMethodField()
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    total_votes = serializers.SerializerMethodField()
    
    class Meta:
        model = Election
        fields = ['id', 'title', 'description', 'start_date', 'end_date', 'status', 'location',
                  'created_by', 'created_by_username', 'is_active', 'max_votes_per_user',
                  'candidates', 'candidate_count', 'total_votes', 'created_at', 'updated_at']
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def get_candidate_count(self, obj):
        return obj.candidates.count()
    
    def get_total_votes(self, obj):
        return obj.votes.count()

# NEW: VOTE SERIALIZER
class VoteSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    candidate_name = serializers.CharField(source='candidate.name', read_only=True)
    election_title = serializers.CharField(source='election.title', read_only=True)
    
    class Meta:
        model = Vote
        fields = ['id', 'user', 'user_username', 'election', 'election_title', 
                  'candidate', 'candidate_name', 'voted_at']
        read_only_fields = ['user', 'voted_at']
    
    def validate(self, data):
        request = self.context.get('request')
        user = request.user
        election = data.get('election')
        candidate = data.get('candidate')
        
        # Check if user already voted in this election
        if Vote.objects.filter(user=user, election=election).exists():
            raise serializers.ValidationError("You have already voted in this election.")
        
        # Check if candidate belongs to the election
        if candidate.election != election:
            raise serializers.ValidationError("This candidate does not belong to the selected election.")
        
        # Check if election is ongoing
        from django.utils import timezone
        now = timezone.now()
        
        if election.status != 'ongoing':
            raise serializers.ValidationError("This election is not currently ongoing.")
        
        if now < election.start_date:
            raise serializers.ValidationError("This election has not started yet.")
        
        if now > election.end_date:
            raise serializers.ValidationError("This election has ended.")
        
        return data

# NEW: ELECTION RESULTS SERIALIZER
class ElectionResultsSerializer(serializers.ModelSerializer):
    candidates = serializers.SerializerMethodField()
    winner = serializers.SerializerMethodField()
    total_votes = serializers.SerializerMethodField()
    
    class Meta:
        model = Election
        fields = ['id', 'title', 'description', 'location', 'status', 'start_date', 
                  'end_date', 'total_votes', 'winner', 'candidates']
    
    def get_candidates(self, obj):
        candidates = obj.candidates.all().order_by('-vote_count')
        return [{
            'id': c.id,
            'name': c.name,
            'party': c.party,
            'vote_count': c.vote_count,
            'vote_percentage': round((c.vote_count / obj.votes.count() * 100), 2) if obj.votes.count() > 0 else 0
        } for c in candidates]
    
    def get_winner(self, obj):
        winner = obj.candidates.all().order_by('-vote_count').first()
        if not winner:
            return None
        
        total_votes = obj.votes.count()
        runner_up = obj.candidates.all().order_by('-vote_count')[1] if obj.candidates.count() > 1 else None
        
        return {
            'id': winner.id,
            'name': winner.name,
            'party': winner.party,
            'vote_count': winner.vote_count,
            'vote_percentage': round((winner.vote_count / total_votes * 100), 2) if total_votes > 0 else 0,
            'vote_difference': winner.vote_count - runner_up.vote_count if runner_up else winner.vote_count
        }
    
    def get_total_votes(self, obj):
        return obj.votes.count()