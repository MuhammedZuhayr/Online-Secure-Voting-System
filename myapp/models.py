# myapp/models.py
from django.db import models
from django.contrib.auth.models import User, Group
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from rest_framework.authtoken.models import Token

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    voter_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    
    # NEW: Location field for location-based filtering
    location = models.CharField(max_length=100, blank=True, help_text="City or State")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_verified = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
        
        # NEW: Automatically add users to 'Voter' group by default
        voter_group, _ = Group.objects.get_or_create(name='Voter')
        instance.groups.add(voter_group)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()

@receiver(post_save, sender=User)
def create_auth_token(sender, instance=None, created=False, **kwargs):
    if created:
        Token.objects.create(user=instance)


class Election(models.Model):
    ELECTION_STATUS = [
        ('upcoming', 'Upcoming'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    
    status = models.CharField(max_length=20, choices=ELECTION_STATUS, default='upcoming')
    
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_elections')
    
    # NEW: Location field for location-based elections
    location = models.CharField(max_length=100, help_text="City or State where election is held")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    is_active = models.BooleanField(default=True)
    max_votes_per_user = models.IntegerField(default=1)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']


class Party(models.Model):
    party_name = models.CharField(max_length=200, unique=True)
    party_bio = models.TextField(blank=True)
    started_at = models.DateField(null=True, blank=True)
    leader_name = models.CharField(max_length=200, blank=True)
    symbol = models.ImageField(upload_to='party_symbols/', null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.party_name
    
    class Meta:
        ordering = ['party_name']
        verbose_name_plural = 'Parties'

class PartyPromise(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='party_promises')
    party = models.ForeignKey(Party, on_delete=models.CASCADE, related_name='promises')
    promise = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.party.party_name} - {self.election.title}"
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['election', 'party', 'promise']
        

class Candidate(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='candidates')
    name = models.CharField(max_length=200)
    party = models.CharField(max_length=100)
    party_ref = models.ForeignKey(Party, on_delete=models.SET_NULL, null=True, blank=True, related_name='candidates')
    symbol = models.ImageField(upload_to='symbols/', null=True, blank=True)
    bio = models.TextField(blank=True)
    manifesto = models.TextField(blank=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='candidacies')
    
    # MODIFIED: Make vote_count read-only (will be auto-calculated)
    vote_count = models.IntegerField(default=0, editable=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.election.title}"
    
    def get_party_name(self):
        if self.party_ref:
            return self.party_ref.party_name
        return self.party
    
    class Meta:
        ordering = ['-vote_count']
        unique_together = ['election', 'name']


class Vote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='votes')
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name='votes')
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name='received_votes')
    
    voted_at = models.DateTimeField(auto_now_add=True)
    
    # NEW: IP address for audit trail
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username} voted for {self.candidate.name}"
    
    class Meta:
        unique_together = ['user', 'election']
        
    def save(self, *args, **kwargs):
        # Check if this is a new vote (not an update)
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Auto-update candidate vote count
        if is_new:
            self.candidate.vote_count = self.candidate.received_votes.count()
            self.candidate.save()

# NEW: Signal to update vote count when vote is deleted
@receiver(post_delete, sender=Vote)
def update_vote_count_on_delete(sender, instance, **kwargs):
    instance.candidate.vote_count = instance.candidate.received_votes.count()
    instance.candidate.save()