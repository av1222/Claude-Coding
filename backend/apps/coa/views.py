from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response

from services.posting import PostingToGroupAccountError, UnbalancedEntryError, post_manual_journal_entry

from .models import Account, JournalEntry
from .serializers import AccountSerializer, JournalEntryCreateSerializer, JournalEntrySerializer


class AccountViewSet(viewsets.ModelViewSet):
    queryset = Account.objects.all()
    serializer_class = AccountSerializer
    permission_classes = [permissions.DjangoModelPermissions]


class JournalEntryViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    Journal entries are posted atomically on creation and are immutable
    afterwards — no update/destroy actions are exposed here. Corrections must
    be a new reversing entry (added once Phase 6 needs it), not an edit.
    """

    queryset = JournalEntry.objects.prefetch_related("lines").all()
    permission_classes = [permissions.DjangoModelPermissions]

    def get_serializer_class(self):
        if self.action == "create":
            return JournalEntryCreateSerializer
        return JournalEntrySerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            entry = post_manual_journal_entry(
                date=data["date"],
                narration=data.get("narration", ""),
                lines=data["lines"],
                created_by=request.user,
            )
        except (UnbalancedEntryError, PostingToGroupAccountError) as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(JournalEntrySerializer(entry).data, status=201)
