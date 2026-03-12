from django.contrib import admin
from .models import LeaveBalance, Leave, LeaveRequest, LeaveRequestReview

admin.site.register(LeaveBalance)
admin.site.register(Leave)
admin.site.register(LeaveRequest)
admin.site.register(LeaveRequestReview)