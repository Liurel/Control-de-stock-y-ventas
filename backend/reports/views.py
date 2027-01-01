from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner
from config.validation import validated
from reports import services
from reports.serializers import BreakdownSerializer, PeriodSerializer


class SummaryView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        return Response(services.get_summary(**validated(PeriodSerializer, request.query_params)))


class BreakdownView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        options = validated(BreakdownSerializer, request.query_params)
        return Response(services.get_breakdown(**options))
