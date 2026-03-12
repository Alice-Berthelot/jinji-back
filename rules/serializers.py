from pypdf import PdfReader
from rest_framework import serializers
from .models import HRPolicy


class HRPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = HRPolicy
        fields = "__all__"


class LeaveRequestTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = HRPolicy
        fields = [
            "id",
            "leave_request_template",
        ]

    def get_file(self, obj):
        request = self.context.get("request")
        if request:
            return request.build_absolute_uri(obj.leave_request_template.url)
        return obj.leave_request_template.url
    
    def validate_leave_request_template(self, file):

        if not file.name.lower().endswith(".pdf"):
            raise serializers.ValidationError("File extension must be .pdf")

        try:
            PdfReader(file)
        except Exception:
            raise serializers.ValidationError("Invalid or corrupted PDF")

        file.seek(0)

        return file
