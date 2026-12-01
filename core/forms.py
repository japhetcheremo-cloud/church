from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Branch, PrayerRequest, Contribution, Attendance, Event, MediaItem

class SignupForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=30)
    branch = forms.ModelChoiceField(queryset=Branch.objects.filter(is_active=True))
    class Meta:
        model = User
        fields = ("username","first_name","last_name","email","phone","branch","password1","password2")

class PrayerForm(forms.ModelForm):
    class Meta:
        model = PrayerRequest
        fields = ("name","email","request","is_confidential")
        widgets = {"request": forms.Textarea(attrs={"rows":5})}

class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ("branch","member","category","amount","method","reference","notes")

class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ("member","branch","event","attended_on","service_name","notes")

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ("branch","title","description","starts_at","ends_at","venue","image","is_published")
        widgets = {"starts_at": forms.DateTimeInput(attrs={"type":"datetime-local"}),"ends_at": forms.DateTimeInput(attrs={"type":"datetime-local"})}

class MediaForm(forms.ModelForm):
    class Meta:
        model = MediaItem
        fields = ("branch","title","description","category","image","video_url")
