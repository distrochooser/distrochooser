"""
distrochooser
Copyright (C) 2014-2026 Christoph Müller <distrochooser@chmr.eu>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.mixins import ListModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from web.models import GivenFeedback, Session
from web.rest.session import SessionSerializer
from web.rest.hooks import fire_hook
from kuusi.settings import KUUSI_URL


class CreateGivenFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = GivenFeedback
        fields = ("session", "text", "is_bug", "can_be_shared")


class GivenFeedbackSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ("result_id", "started", "language_code")


class GivenFeedbackSerializer(CreateGivenFeedbackSerializer):
    session = GivenFeedbackSessionSerializer()

    class Meta:
        model = GivenFeedback
        fields = ("text", "session", "can_be_shared", "is_bug", "feedback")


class GivenFeedbackViewset(ListModelMixin, GenericViewSet):
    queryset = (
        GivenFeedback.objects.filter(can_be_shared=True).filter(is_public=True)
    ).order_by("-session__started")
    serializer_class = GivenFeedbackSerializer

    @extend_schema(
        request=CreateGivenFeedbackSerializer,
        parameters=[
            OpenApiParameter(
                "session_pk",
                OpenApiTypes.STR,
                OpenApiParameter.PATH,
                description="The session resultid",
                required=True,
            )
        ],
        responses={
            status.HTTP_200_OK: GivenFeedbackSerializer,
        },
    )
    def create(self, request, session_pk) -> CreateGivenFeedbackSerializer:
        data = request.data
        text = data["text"]
        is_bug = data["is_bug"]
        can_be_shared = data["can_be_shared"]
        session: Session = Session.get(session_pk)

        result = GivenFeedback(
            session=session, text=text, is_bug=is_bug, can_be_shared=can_be_shared
        )
        result.save()

        session_link = KUUSI_URL + f"/{session.language_code}/{session.result_id}"

        public_flag_text = (
            "The user agreed to publish this feedback."
            if result.can_be_shared
            else "The user did not agree to publish their feedback."
        )
        public_flag_color = 5832536 if result.can_be_shared else 5789951
        title = f"{"Text Feedback" if not is_bug else "Bug Report"} #{result.pk}"
        fire_hook(
            text,
            session,
            title,
            5814783 if not is_bug else 12261914,
            session_link,
            [
                {
                    "color": public_flag_color,
                    "fields": [
                        {
                            "name": title,
                            "value": public_flag_text,
                        },
                    ],
                }
            ],
        )

        serializer = GivenFeedbackSerializer(result)

        serializer.context["session_pk"] = session_pk
        return Response(serializer.data)
