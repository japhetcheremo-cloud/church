from django.contrib import admin
from .models import *
admin.site.site_header = "Cheremo Worship Centre Administration"
admin.site.site_title = "Cheremo Administration"
admin.site.index_title = "Church management"

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name","location","phone","is_active")
    search_fields = ("name","location")
    list_filter = ("is_active",)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user","role","branch","status","phone")
    list_filter = ("role","status","branch")
    search_fields = ("user__username","user__first_name","user__last_name","phone")
    actions = ["approve_members"]
    @admin.action(description="Approve selected member applications")
    def approve_members(self, request, queryset):
        queryset.update(status="active")

for model in [HeroSlide, Event, Attendance, Contribution, Expense, MediaItem, Sermon, PrayerRequest, Meeting, Announcement, MpesaPayment]:
    admin.site.register(model)
