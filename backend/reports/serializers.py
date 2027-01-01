from datetime import date

from rest_framework import serializers

from catalog.models import Tag


def valid_year(value):
    if not date(2000, 1, 1) <= value <= date(2100, 12, 31):
        raise serializers.ValidationError("La fecha está fuera de rango.")


class PeriodSerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=["day", "week", "month", "year", "range"])
    date = serializers.DateField(required=False, validators=[valid_year])
    start = serializers.DateField(required=False, validators=[valid_year])
    end = serializers.DateField(required=False, validators=[valid_year])

    def validate(self, data):
        options = {"kind": data["period"]}
        if data["period"] != "range":
            return options | {"day": data.get("date")}
        for name in ("start", "end"):
            if name not in data:
                raise serializers.ValidationError({name: ["Falta la fecha."]})
        if data["start"] > data["end"]:
            raise serializers.ValidationError({"end": ["Tiene que ser posterior al inicio."]})
        return options | {"start": data["start"], "end": data["end"]}


class BreakdownSerializer(PeriodSerializer):
    by = serializers.ChoiceField(choices=["customer", "product", "tag"])
    tag_type = serializers.ChoiceField(choices=Tag.Type, required=False)

    def validate(self, data):
        options = super().validate(data) | {"by": data["by"]}
        if data["by"] != "tag":
            return options
        if "tag_type" not in data:
            raise serializers.ValidationError({"tag_type": ["Elegí un tipo de etiqueta."]})
        return options | {"tag_type": data["tag_type"]}
