
from rest_framework import serializers

from apps.analytics.models import JobAlert, JobAlertMatch
from apps.jobs.serializers import JobSerializer


class JobAlertSerializer(serializers.ModelSerializer):

    class Meta:
        model = JobAlert

        fields = [
            "id",
            "name",
            "keywords",
            "locations",
            "skills",
            "experience_min",
            "experience_max",
            "work_mode",
            "frequency",
            "is_active",
            "last_notified_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "last_notified_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        experience_min = attrs.get(
            "experience_min",
            getattr(self.instance, "experience_min", None),
        )

        experience_max = attrs.get(
            "experience_max",
            getattr(self.instance, "experience_max", None),
        )

        if (
            experience_min is not None
            and experience_max is not None
            and experience_min > experience_max
        ):
            raise serializers.ValidationError({
                "experience_max": (
                    "Maximum experience must be greater than "
                    "or equal to minimum experience."
                )
            })

        return attrs

    def validate_keywords(self, value):
        return self.validate_string_list(value, "Keywords")

    def validate_locations(self, value):
        return self.validate_string_list(value, "Locations")

    def validate_skills(self, value):
        return self.validate_string_list(value, "Skills")

    @staticmethod
    def validate_string_list(value, field_name):
        if not isinstance(value, list):
            raise serializers.ValidationError(
                f"{field_name} must be a list."
            )

        return list(dict.fromkeys(
            item.strip()
            for item in value
            if isinstance(item, str) and item.strip()
        ))


class JobAlertMatchSerializer(serializers.ModelSerializer):

    job_details = JobSerializer(
        source="job",
        read_only=True,
    )

    class Meta:
        model = JobAlertMatch

        fields = [
            "id",
            "alert",
            "job",
            "job_details",
            "matched_at",
            "notified_at",
        ]

        read_only_fields = fields
