from django.conf import settings
from django.db import models
from django.utils import timezone

class Branch(models.Model):
    name = models.CharField(max_length=150, unique=True)
    location = models.CharField(max_length=255, blank=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    service_times = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["name"]
    def __str__(self): return self.name

class Profile(models.Model):
    ROLE_CHOICES = [
        ("member", "Member"), ("pastor", "Pastor"), ("secretary", "Secretary"),
        ("branch_admin", "Branch Administrator"), ("treasurer", "Treasurer"),
        ("media", "Media Team"), ("department_leader", "Department Leader"),
        ("central_admin", "Central Administrator"), ("super_admin", "Super Administrator"),
    ]
    STATUS_CHOICES = [("pending", "Pending approval"), ("active", "Active"), ("rejected", "Rejected")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL, related_name="profiles")
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default="member")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="pending")
    phone = models.CharField(max_length=30, blank=True)
    ministry = models.CharField(max_length=120, blank=True)
    joined_on = models.DateField(null=True, blank=True)
    def __str__(self): return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

class HeroSlide(models.Model):
    title = models.CharField(max_length=180)
    subtitle = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to="hero/")
    button_text = models.CharField(max_length=50, blank=True)
    button_url = models.CharField(max_length=250, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    class Meta: ordering = ["order", "id"]
    def __str__(self): return self.title

class Event(models.Model):
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=180)
    description = models.TextField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=180, blank=True)
    image = models.ImageField(upload_to="events/", blank=True, null=True)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    class Meta: ordering = ["starts_at"]
    def __str__(self): return self.title

class Attendance(models.Model):
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_records")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.SET_NULL)
    attended_on = models.DateField(default=timezone.localdate)
    service_name = models.CharField(max_length=120, default="Sunday Service")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="attendance_entered")
    notes = models.CharField(max_length=255, blank=True)
    class Meta:
        ordering = ["-attended_on"]
        constraints = [models.UniqueConstraint(fields=["member", "attended_on", "service_name"], name="unique_member_service_attendance")]
    def __str__(self): return f"{self.member} - {self.attended_on}"

class Contribution(models.Model):
    CATEGORY = [("tithe","Tithe"),("offering","Offering"),("donation","Donation"),("special","Special contribution"),("pledge","Pledge")]
    METHOD = [("cash","Cash"),("bank","Bank"),("mpesa","M-Pesa"),("other","Other")]
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="contributions")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="contributions")
    category = models.CharField(max_length=20, choices=CATEGORY)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=15, choices=METHOD, default="cash")
    reference = models.CharField(max_length=100, blank=True, db_index=True)
    contributed_at = models.DateTimeField(default=timezone.now)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="contributions_recorded")
    notes = models.TextField(blank=True)
    class Meta: ordering = ["-contributed_at"]
    def __str__(self): return f"{self.category} - {self.amount}"

class Expense(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="expenses")
    description = models.CharField(max_length=220)
    category = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_at = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=100, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-spent_at"]
    def __str__(self): return self.description

class MediaItem(models.Model):
    CATEGORY = [("worship","Worship"),("youth","Youth"),("events","Events"),("outreach","Outreach"),("choir","Choir"),("baptism","Baptism"),("conference","Conference"),("other","Other")]
    STATUS = [("pending","Pending review"),("approved","Approved"),("published","Published"),("rejected","Rejected"),("archived","Archived")]
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY, default="events")
    image = models.ImageField(upload_to="gallery/images/", blank=True, null=True)
    video_url = models.URLField(blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="pending")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_media")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]
    def __str__(self): return self.title

class Sermon(models.Model):
    title = models.CharField(max_length=180)
    preacher = models.CharField(max_length=150, blank=True)
    scripture = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    video_url = models.URLField(blank=True)
    audio_url = models.URLField(blank=True)
    preached_on = models.DateField(default=timezone.localdate)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL)
    is_published = models.BooleanField(default=False)
    def __str__(self): return self.title

class PrayerRequest(models.Model):
    STATUS = [("new","New"),("praying","Being prayed for"),("closed","Closed")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    request = models.TextField()
    is_confidential = models.BooleanField(default=True)
    status = models.CharField(max_length=15, choices=STATUS, default="new")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"Prayer request {self.pk}"

class Meeting(models.Model):
    AUDIENCE = [("public","Public"),("members","Members"),("branch","Branch members"),("department","Department")]
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    platform = models.CharField(max_length=20, choices=[("zoom","Zoom"),("google_meet","Google Meet")])
    meeting_url = models.URLField()
    starts_at = models.DateTimeField()
    audience = models.CharField(max_length=15, choices=AUDIENCE, default="members")
    department = models.CharField(max_length=120, blank=True)
    is_published = models.BooleanField(default=False)
    def __str__(self): return self.title

class Announcement(models.Model):
    title = models.CharField(max_length=180)
    body = models.TextField()
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=False)
    def __str__(self): return self.title

class MpesaPayment(models.Model):
    STATUS = [("initiated","Initiated"),("pending","Pending"),("paid","Paid"),("failed","Failed")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    phone = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    checkout_request_id = models.CharField(max_length=100, blank=True, unique=True, null=True)
    merchant_request_id = models.CharField(max_length=100, blank=True)
    external_reference = models.CharField(max_length=100, blank=True, unique=True, null=True)
    receipt_number = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="initiated")
    result_description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.phone} - {self.amount} ({self.status})"
