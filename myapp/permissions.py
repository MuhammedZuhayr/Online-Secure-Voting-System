# myapp/permissions.py - NEW FILE
from rest_framework import permissions

class IsAdminUser(permissions.BasePermission):
    """
    Custom permission to only allow admin users.
    User must be in the 'Admin' group.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and \
               request.user.groups.filter(name='Admin').exists()

class IsVoterUser(permissions.BasePermission):
    """
    Custom permission to only allow voter users.
    User must be in the 'Voter' group.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and \
               request.user.groups.filter(name='Voter').exists()

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to allow read-only access to everyone,
    but write access only to admin users.
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to admin users
        return request.user and request.user.is_authenticated and \
               request.user.groups.filter(name='Admin').exists()