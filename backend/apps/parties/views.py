from rest_framework import permissions, viewsets

from .models import Party
from .serializers import PartySerializer


class PartyViewSet(viewsets.ModelViewSet):
    queryset = Party.objects.all()
    serializer_class = PartySerializer
    permission_classes = [permissions.DjangoModelPermissions]
