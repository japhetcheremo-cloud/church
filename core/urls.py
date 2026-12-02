from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("branches/", views.branches, name="branches"),
    path("events/", views.events, name="events"),
    path("sermons/", views.sermons, name="sermons"),
    path("gallery/", views.gallery, name="gallery"),
    path("watch-live/", views.watch_live, name="watch_live"),
    path("give/", views.give, name="give"),
    path("prayer-request/", views.prayer_request, name="prayer_request"),
    path("contact/", views.contact, name="contact"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("my-attendance/", views.my_attendance, name="my_attendance"),
    path("my-giving/", views.my_giving, name="my_giving"),
    path("meetings/", views.meetings, name="meetings"),
    path("media/upload/", views.upload_media, name="upload_media"),
    path("payments/payhero/callback/", views.mpesa_callback, name="payhero_callback"),
]
