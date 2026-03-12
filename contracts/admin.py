from django.contrib import admin
from contracts.models import EmploymentContract, ExternalContract, Position

admin.site.register(EmploymentContract)
admin.site.register(Position)
admin.site.register(ExternalContract)
