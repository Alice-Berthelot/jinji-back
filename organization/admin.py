from django.contrib import admin
from organization.models import Team, EmployeeTeam, Department

admin.site.register(Team)
admin.site.register(EmployeeTeam)
admin.site.register(Department)

