import json
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Sum
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import *
from .forms import SignupForm, PrayerForm, MediaForm
from .mpesa import stk_push

def home(request):
    slides = HeroSlide.objects.filter(is_active=True)
    if not slides.exists():
        slides = []
    return render(request, "core/home.html", {
        "slides": slides,
        "events": Event.objects.filter(is_published=True, starts_at__gte=timezone.now())[:3],
        "sermons": Sermon.objects.filter(is_published=True)[:3],
        "announcements": Announcement.objects.filter(is_published=True)[:3],
    })

def about(request): return render(request, "core/about.html")
def branches(request): return render(request, "core/branches.html", {"branches": Branch.objects.filter(is_active=True)})
def events(request): return render(request, "core/events.html", {"events": Event.objects.filter(is_published=True)})
def sermons(request): return render(request, "core/sermons.html", {"sermons": Sermon.objects.filter(is_published=True)})
def gallery(request): return render(request, "core/gallery.html", {"items": MediaItem.objects.filter(status="published")})
def watch_live(request): return render(request, "core/watch_live.html")

def prayer_request(request):
    form = PrayerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        if request.user.is_authenticated: item.user = request.user
        item.save()
        messages.success(request, "Your prayer request has been received.")
        return redirect("prayer_request")
    return render(request, "core/form_page.html", {"form": form, "heading": "Submit a Prayer Request"})

def contact(request):
    if request.method == "POST":
        messages.success(request, "Thank you. Your message has been received.")
        return redirect("contact")
    return render(request, "core/contact.html")

def register(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        profile = user.profile
        profile.phone = form.cleaned_data["phone"]
        profile.branch = form.cleaned_data["branch"]
        profile.status = "pending"
        profile.save()
        messages.success(request, "Application submitted. Your branch administrator must approve your membership before portal access.")
        return redirect("login")
    return render(request, "core/form_page.html", {"form": form, "heading": "Join Our Church"})

@login_required
def dashboard(request):
    profile = request.user.profile
    if not request.user.is_staff and profile.status != "active":
        return render(request, "core/pending.html")
    if profile.role in ["super_admin","central_admin"] or request.user.is_superuser:
        branch_scope = Branch.objects.all()
        member_scope = Profile.objects.all()
        contributions = Contribution.objects.all()
        expenses = Expense.objects.all()
    elif profile.role in ["branch_admin","pastor","treasurer","secretary","media","department_leader"]:
        branch_scope = Branch.objects.filter(pk=profile.branch_id) if profile.branch_id else Branch.objects.none()
        member_scope = Profile.objects.filter(branch=profile.branch)
        contributions = Contribution.objects.filter(branch=profile.branch)
        expenses = Expense.objects.filter(branch=profile.branch)
    else:
        return render(request, "core/member_dashboard.html", {
            "attendance": Attendance.objects.filter(member=request.user)[:8],
            "giving": Contribution.objects.filter(member=request.user)[:8],
            "meetings": Meeting.objects.filter(is_published=True, audience__in=["public","members"])[:5],
            "announcements": Announcement.objects.filter(is_published=True)[:5],
        })
    return render(request, "core/admin_dashboard.html", {
        "branches_count": branch_scope.count(), "members_count": member_scope.filter(status="active").count(),
        "pending_count": member_scope.filter(status="pending").count(),
        "income": contributions.aggregate(v=Sum("amount"))["v"] or 0,
        "expenses_total": expenses.aggregate(v=Sum("amount"))["v"] or 0,
        "recent_contributions": contributions[:8],
        "branch_scope": branch_scope,
    })

@login_required
def my_attendance(request):
    return render(request, "core/my_attendance.html", {"records": Attendance.objects.filter(member=request.user)})

@login_required
def my_giving(request):
    return render(request, "core/my_giving.html", {"records": Contribution.objects.filter(member=request.user)})

@login_required
def meetings(request):
    qs = Meeting.objects.filter(is_published=True)
    if request.user.is_authenticated:
        qs = qs.filter(audience__in=["public","members"])
        if hasattr(request.user, "profile") and request.user.profile.branch_id:
            qs = qs | Meeting.objects.filter(is_published=True, audience="branch", branch=request.user.profile.branch)
    return render(request, "core/meetings.html", {"meetings": qs.distinct()})

@login_required
def upload_media(request):
    profile = request.user.profile
    if profile.role not in ["media","department_leader","branch_admin","central_admin","super_admin"] and not request.user.is_superuser:
        messages.error(request, "You do not have permission to upload media.")
        return redirect("dashboard")
    form = MediaForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.uploaded_by = request.user
        item.status = "pending"
        item.save()
        messages.success(request, "Media uploaded and sent for approval.")
        return redirect("dashboard")
    return render(request, "core/form_page.html", {"form": form, "heading": "Upload Media"})

@login_required
def give(request):
    branches = Branch.objects.filter(is_active=True)
    if request.method == "POST":
        try:
            amount = Decimal(request.POST.get("amount", "0"))
            if amount <= 0: raise InvalidOperation()
            branch = Branch.objects.get(pk=request.POST.get("branch"))
            phone = request.POST.get("phone", "").strip()
            response = stk_push(phone, amount)
            payment = MpesaPayment.objects.create(
                user=request.user if request.user.is_authenticated else None, branch=branch, phone=phone, amount=amount,
                checkout_request_id=response.get("CheckoutRequestID"),
                merchant_request_id=response.get("MerchantRequestID"),
                status="pending", result_description=response.get("CustomerMessage","")
            )
            messages.success(request, response.get("CustomerMessage", "Check your phone to complete payment."))
            return redirect("give")
        except (ValueError, InvalidOperation, Branch.DoesNotExist) as exc:
            messages.error(request, str(exc))
        except Exception as exc:
            messages.error(request, f"M-Pesa request could not be started: {exc}")
    return render(request, "core/give.html", {"branches": branches})

@csrf_exempt
def mpesa_callback(request):
    if request.method != "POST": return HttpResponseBadRequest("POST required")
    try:
        data = json.loads(request.body.decode("utf-8"))
        body = data["Body"]["stkCallback"]
        checkout_id = body.get("CheckoutRequestID")
        payment = MpesaPayment.objects.get(checkout_request_id=checkout_id)
        payment.result_description = body.get("ResultDesc", "")
        if body.get("ResultCode") == 0:
            metadata = {x["Name"]: x.get("Value") for x in body.get("CallbackMetadata", {}).get("Item", [])}
            receipt = metadata.get("MpesaReceiptNumber", "")
            payment.receipt_number = str(receipt)
            payment.status = "paid"
            payment.save()
            if receipt and not Contribution.objects.filter(reference=str(receipt)).exists():
                Contribution.objects.create(
                    reference=str(receipt), branch=payment.branch, member=payment.user,
                    category="donation", amount=payment.amount, method="mpesa",
                    recorded_by=payment.user, notes="Verified M-Pesa online giving"
                )
        else:
            payment.status = "failed"
            payment.save()
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
    except Exception:
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Callback received"})
