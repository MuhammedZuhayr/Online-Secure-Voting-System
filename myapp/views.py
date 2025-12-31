# myapp/views.py - COMPLETE VERSION
from django.shortcuts import render
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Profile, Election, Candidate, Vote, Party, PartyPromise
from .serializers import (
    UserSerializer, ProfileSerializer, RegisterSerializer,
    ElectionSerializer, CandidateSerializer, VoteSerializer,
    ElectionResultsSerializer, AdminCreateUserSerializer,PartySerializer, PartyPromiseSerializer
)
from .permissions import IsAdminUser, IsVoterUser


# ==================== AUTHENTICATION APIs ====================

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Register a new user (voter) with JWT tokens"""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data,
            'message': 'User registered successfully'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """Login user and return JWT tokens"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(username=username, password=password)
    
    if user:
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data,
            'message': 'Login successful'
        })
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """Logout user by blacklisting refresh token"""
    try:
        refresh_token = request.data.get("refresh")
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        return Response({'message': 'Logged out successfully'})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ==================== PROFILE APIs ====================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_profile(request):
    """Get current user's profile"""
    profile = request.user.profile
    serializer = ProfileSerializer(profile)
    return Response(serializer.data)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    """Update current user's profile"""
    profile = request.user.profile
    serializer = ProfileSerializer(profile, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_profile(request):
    """Delete current user's account"""
    user = request.user
    user.delete()
    return Response({'message': 'Account deleted successfully'}, status=status.HTTP_204_NO_CONTENT)


# ==================== ELECTION APIs (Voter) ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def election_list(request):
    """
    Get all active elections filtered by:
    - User's location (if authenticated)
    - Status (upcoming/ongoing)
    """
    elections = Election.objects.filter(is_active=True)
    
    # Filter by user's location if authenticated
    if request.user.is_authenticated and hasattr(request.user, 'profile'):
        user_location = request.user.profile.location
        if user_location:
            elections = elections.filter(location__iexact=user_location)
    
    # Filter by status (exclude completed unless requested)
    status_filter = request.query_params.get('status', None)
    if status_filter:
        elections = elections.filter(status=status_filter)
    else:
        # By default, show upcoming and ongoing elections
        elections = elections.exclude(status='completed')
    
    serializer = ElectionSerializer(elections, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def election_detail(request, pk):
    """Get election details"""
    try:
        election = Election.objects.get(pk=pk)
        
        # Check if user's location matches election location (if authenticated)
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            user_location = request.user.profile.location
            if user_location and election.location.lower() != user_location.lower():
                return Response({
                    'error': 'This election is not available in your location',
                    'your_location': user_location,
                    'election_location': election.location
                }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ElectionSerializer(election)
        return Response(serializer.data)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


# ==================== ELECTION APIs (Admin Only) ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def create_election(request):
    """Create new election (Admin only)"""
    serializer = ElectionSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_election(request, pk):
    """Update election (Admin only)"""
    try:
        election = Election.objects.get(pk=pk)
        serializer = ElectionSerializer(election, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_election(request, pk):
    """Delete election (Admin only)"""
    try:
        election = Election.objects.get(pk=pk)
        election.delete()
        return Response({'message': 'Election deleted'}, status=status.HTTP_204_NO_CONTENT)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_election_list(request):
    """Get all elections for admin (including inactive and all locations)"""
    elections = Election.objects.all()
    
    # Optional filters
    status_filter = request.query_params.get('status', None)
    location_filter = request.query_params.get('location', None)
    
    if status_filter:
        elections = elections.filter(status=status_filter)
    if location_filter:
        elections = elections.filter(location__icontains=location_filter)
    
    serializer = ElectionSerializer(elections, many=True)
    return Response(serializer.data)


# ==================== CANDIDATE APIs ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def candidate_list(request, election_id):
    """Get all candidates for an election"""
    try:
        election = Election.objects.get(pk=election_id)
        
        # Check location match for authenticated users
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            user_location = request.user.profile.location
            if user_location and election.location.lower() != user_location.lower():
                return Response({
                    'error': 'Candidates not available for your location'
                }, status=status.HTTP_403_FORBIDDEN)
        
        candidates = Candidate.objects.filter(election_id=election_id)
        serializer = CandidateSerializer(candidates, many=True)
        return Response(serializer.data)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([AllowAny])
def candidate_detail(request, pk):
    """Get candidate details"""
    try:
        candidate = Candidate.objects.get(pk=pk)
        serializer = CandidateSerializer(candidate)
        return Response(serializer.data)
    except Candidate.DoesNotExist:
        return Response({'error': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def create_candidate(request):
    """Create new candidate (Admin only)"""
    data = request.data.copy()
    
    # Handle party reference
    party_id = data.get('party')
    if party_id:
        try:
            party = Party.objects.get(pk=party_id)
            data['party'] = party.party_name  # Set the text field
            data['party_ref'] = party_id  # Set the foreign key
        except Party.DoesNotExist:
            return Response({'error': 'Party not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = CandidateSerializer(data=data, context={'request': request})
    if serializer.is_valid():
        candidate = serializer.save()
        
        # Set party_ref after save if provided
        if party_id:
            party = Party.objects.get(pk=party_id)
            candidate.party_ref = party
            candidate.party = party.party_name
            candidate.save()
        
        # Return with context for proper serialization
        return Response(
            CandidateSerializer(candidate, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_candidate(request, pk):
    """Update candidate (Admin only)"""
    try:
        candidate = Candidate.objects.get(pk=pk)
        
        # Handle party reference
        party_id = request.data.get('party')
        if party_id:
            try:
                party = Party.objects.get(pk=party_id)
                candidate.party_ref = party
                candidate.party = party.party_name  # Update the text field too
            except Party.DoesNotExist:
                return Response({'error': 'Party not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Update other fields
        if 'name' in request.data:
            candidate.name = request.data.get('name')
        if 'bio' in request.data:
            candidate.bio = request.data.get('bio')
        if 'manifesto' in request.data:
            candidate.manifesto = request.data.get('manifesto')
        
        candidate.save()
        
        # Return serialized data with request context for proper URL building
        serializer = CandidateSerializer(candidate, context={'request': request})
        return Response(serializer.data)
        
    except Candidate.DoesNotExist:
        return Response({'error': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_candidate(request, pk):
    """Delete candidate (Admin only)"""
    try:
        candidate = Candidate.objects.get(pk=pk)
        candidate.delete()
        return Response({'message': 'Candidate deleted'}, status=status.HTTP_204_NO_CONTENT)
    except Candidate.DoesNotExist:
        return Response({'error': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_candidate_list(request):
    """Get all candidates for admin (all elections)"""
    candidates = Candidate.objects.all()
    
    # Optional filters
    election_filter = request.query_params.get('election', None)
    party_filter = request.query_params.get('party', None)
    party_id_filter = request.query_params.get('party_id', None)  # ADD THIS
    
    if election_filter:
        candidates = candidates.filter(election_id=election_filter)
    if party_filter:
        candidates = candidates.filter(party__icontains=party_filter)
    if party_id_filter:  # ADD THIS BLOCK
        candidates = candidates.filter(party_ref_id=party_id_filter)
    
    serializer = CandidateSerializer(candidates, many=True, context={'request': request})
    return Response(serializer.data)


# ==================== VOTING APIs ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cast_vote(request, election_id):
    """
    Cast a vote in an election
    Voters can vote only once per election
    """
    try:
        election = Election.objects.get(pk=election_id)
        
        # Check if user's location matches election location
        user_location = request.user.profile.location
        if user_location.lower() != election.location.lower():
            return Response({
                'error': 'You cannot vote in elections outside your location',
                'your_location': user_location,
                'election_location': election.location
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Check if user already voted
        if Vote.objects.filter(user=request.user, election=election).exists():
            return Response({
                'error': 'You have already voted in this election'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Prepare vote data
        vote_data = {
            'election': election_id,
            'candidate': request.data.get('candidate')
        }
        
        serializer = VoteSerializer(data=vote_data, context={'request': request})
        if serializer.is_valid():
            # Get IP address
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')
            
            serializer.save(user=request.user, ip_address=ip)
            return Response({
                'message': 'Vote cast successfully',
                'vote': serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_vote_status(request, election_id):
    """Check if user has voted in a specific election"""
    try:
        election = Election.objects.get(pk=election_id)
        vote = Vote.objects.filter(user=request.user, election=election).first()
        
        if vote:
            return Response({
                'has_voted': True,
                'vote': VoteSerializer(vote).data
            })
        else:
            return Response({
                'has_voted': False,
                'message': 'You have not voted in this election yet'
            })
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_votes(request):
    """Get all votes cast by the current user"""
    votes = Vote.objects.filter(user=request.user)
    serializer = VoteSerializer(votes, many=True)
    return Response(serializer.data)


# ==================== RESULTS APIs ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def election_results(request, election_id):
    """
    Get election results
    Only available for completed elections
    """
    try:
        election = Election.objects.get(pk=election_id)
        
        # Check if election is completed or past end date
        now = timezone.now()
        if election.status != 'completed' and now < election.end_date:
            return Response({
                'error': 'Results are not available yet. Election is still ongoing.',
                'election_status': election.status,
                'end_date': election.end_date
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ElectionResultsSerializer(election)
        return Response(serializer.data)
    except Election.DoesNotExist:
        return Response({'error': 'Election not found'}, status=status.HTTP_404_NOT_FOUND)


# ==================== ADMIN USER MANAGEMENT APIs ====================

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_create_user(request):
    """Admin can create new users (voters or admins)"""
    serializer = AdminCreateUserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'profile': ProfileSerializer(user.profile).data,
            'message': 'User created successfully'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_user_list(request):
    """Admin can view all users"""
    users = User.objects.all()
    
    # Optional filters
    role_filter = request.query_params.get('role', None)
    location_filter = request.query_params.get('location', None)
    
    if role_filter:
        users = users.filter(groups__name=role_filter)
    if location_filter:
        users = users.filter(profile__location__icontains=location_filter)
    
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_user_detail(request, user_id):
    """Admin can view specific user details"""
    try:
        user = User.objects.get(pk=user_id)
        return Response({
            'user': UserSerializer(user).data,
            'profile': ProfileSerializer(user.profile).data,
            'votes_count': user.votes.count(),
            'votes': VoteSerializer(user.votes.all(), many=True).data
        })
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_delete_user(request, user_id):
    """Admin can delete users"""
    try:
        user = User.objects.get(pk=user_id)
        
        # Prevent admin from deleting themselves
        if user == request.user:
            return Response({'error': 'You cannot delete your own account'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        username = user.username
        user.delete()
        return Response({
            'message': f'User {username} deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    
# ==================== PARTY APIs ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def party_list(request):
    """Get all parties (Public access)"""
    parties = Party.objects.all()
    
    # Optional: Filter by search query
    search = request.query_params.get('search', None)
    if search:
        parties = parties.filter(party_name__icontains=search)
    
    serializer = PartySerializer(parties, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def party_detail(request, pk):
    """Get party details"""
    try:
        party = Party.objects.get(pk=pk)
        serializer = PartySerializer(party)
        return Response(serializer.data)
    except Party.DoesNotExist:
        return Response({'error': 'Party not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def create_party(request):
    """Create new party (Admin only)"""
    serializer = PartySerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_party(request, pk):
    """Update party (Admin only)"""
    try:
        party = Party.objects.get(pk=pk)
        serializer = PartySerializer(party, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Party.DoesNotExist:
        return Response({'error': 'Party not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_party(request, pk):
    """Delete party (Admin only)"""
    try:
        party = Party.objects.get(pk=pk)
        party.delete()
        return Response({'message': 'Party deleted'}, status=status.HTTP_204_NO_CONTENT)
    except Party.DoesNotExist:
        return Response({'error': 'Party not found'}, status=status.HTTP_404_NOT_FOUND)


# ==================== PARTY PROMISE APIs ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def party_promise_list(request):
    """Get all party promises (with filters)"""
    promises = PartyPromise.objects.all()
    
    # Filter by election
    election_id = request.query_params.get('election', None)
    if election_id:
        promises = promises.filter(election_id=election_id)
    
    # Filter by party
    party_id = request.query_params.get('party', None)
    if party_id:
        promises = promises.filter(party_id=party_id)
    
    serializer = PartyPromiseSerializer(promises, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def party_promise_detail(request, pk):
    """Get party promise details"""
    try:
        promise = PartyPromise.objects.get(pk=pk)
        serializer = PartyPromiseSerializer(promise)
        return Response(serializer.data)
    except PartyPromise.DoesNotExist:
        return Response({'error': 'Promise not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def create_party_promise(request):
    """Create party promise (Admin only)"""
    serializer = PartyPromiseSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_party_promise(request, pk):
    """Update party promise (Admin only)"""
    try:
        promise = PartyPromise.objects.get(pk=pk)
        serializer = PartyPromiseSerializer(promise, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except PartyPromise.DoesNotExist:
        return Response({'error': 'Promise not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_party_promise(request, pk):
    """Delete party promise (Admin only)"""
    try:
        promise = PartyPromise.objects.get(pk=pk)
        promise.delete()
        return Response({'message': 'Promise deleted'}, status=status.HTTP_204_NO_CONTENT)
    except PartyPromise.DoesNotExist:
        return Response({'error': 'Promise not found'}, status=status.HTTP_404_NOT_FOUND)
    
# myapp/views.py - ADD THIS NEW VIEW

@api_view(['GET'])
@permission_classes([AllowAny])
def candidate_full_details(request, pk):
    """
    Get complete candidate details including party info and promises
    Used for the voting popup
    """
    try:
        candidate = Candidate.objects.select_related('election', 'party_ref').get(pk=pk)
        
        # Check location match for authenticated users
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            user_location = request.user.profile.location
            if user_location and candidate.election.location.lower() != user_location.lower():
                return Response({
                    'error': 'This candidate is not available in your location'
                }, status=status.HTTP_403_FORBIDDEN)
        
        # Build response data
        response_data = {
            'id': candidate.id,
            'name': candidate.name,
            'bio': candidate.bio,
            'manifesto': candidate.manifesto,
            'vote_count': candidate.vote_count,
            'symbol': request.build_absolute_uri(candidate.symbol.url) if candidate.symbol else None,
            
            # Election info
            'election': {
                'id': candidate.election.id,
                'title': candidate.election.title,
                'description': candidate.election.description,
                'location': candidate.election.location,
                'start_date': candidate.election.start_date,
                'end_date': candidate.election.end_date,
                'status': candidate.election.status
            },
            
            # Party info
            'party': None,
            'party_promises': []
        }
        
        # Add party details if exists
        if candidate.party_ref:
            party = candidate.party_ref
            response_data['party'] = {
                'id': party.id,
                'party_name': party.party_name,
                'party_bio': party.party_bio,
                'leader_name': party.leader_name,
                'started_at': party.started_at,
                'symbol': request.build_absolute_uri(party.symbol.url) if party.symbol else None
            }
            
            # Get party promises for this election
            promises = PartyPromise.objects.filter(
                party=party,
                election=candidate.election
            )
            
            response_data['party_promises'] = [
                {
                    'id': p.id,
                    'promise': p.promise,
                    'created_at': p.created_at
                }
                for p in promises
            ]
        else:
            # Fallback to old party text field
            response_data['party'] = {
                'party_name': candidate.party,
                'party_bio': None,
                'leader_name': None,
                'started_at': None,
                'symbol': None
            }
        
        return Response(response_data)
        
    except Candidate.DoesNotExist:
        return Response({'error': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)
    
def serve_page(request, page='index.html'):
    """Serve any HTML page from templates"""
    return render(request, page)