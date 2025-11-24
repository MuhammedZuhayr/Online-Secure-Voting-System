# myapp/management/commands/setup_groups.py
# Create this file in: myapp/management/commands/setup_groups.py

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission

class Command(BaseCommand):
    help = 'Create default user groups (Admin and Voter)'

    def handle(self, *args, **kwargs):
        # Create Admin group
        admin_group, created = Group.objects.get_or_create(name='Admin')
        if created:
            self.stdout.write(self.style.SUCCESS('Admin group created'))
        else:
            self.stdout.write(self.style.WARNING('Admin group already exists'))
        
        # Create Voter group
        voter_group, created = Group.objects.get_or_create(name='Voter')
        if created:
            self.stdout.write(self.style.SUCCESS('Voter group created'))
        else:
            self.stdout.write(self.style.WARNING('Voter group already exists'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ Groups setup completed successfully!'))
        self.stdout.write(self.style.SUCCESS('You can now assign users to Admin or Voter groups.'))