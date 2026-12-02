import json
from decimal import Decimal, InvalidOperation
from uuid import uuid4
from django.db import transaction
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
from .payhero import stk_push, get_transaction_status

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
        payment = None
        try:
            amount = Decimal(request.POST.get("amount", "0"))
            if amount <= 0 or amount != amount.to_integral_value():
                raise InvalidOperation()
            branch = Branch.objects.get(pk=request.POST.get("branch"))
            phone = request.POST.get("phone", "").strip()
            external_reference = f"CHEREMO-{uuid4().hex[:16].upper()}"

            # Create the local record first so every PayHero request has a
            # matching transaction record in this application.
            payment = MpesaPayment.objects.create(
                user=request.user,
                branch=branch,
                phone=phone,
                amount=amount,
                external_reference=external_reference,
                status="initiated",
                result_description="Sending payment request to PayHero.",
            )
            response = stk_push(
                phone,
                amount,
                external_reference,
                customer_name=request.user.get_full_name() or request.user.username,
            )
            payment.checkout_request_id = response.get("CheckoutRequestID", "")
            payment.merchant_request_id = response.get("reference", "")
            payment.status = "pending"
            payment.result_description = "STK Push sent. Complete the prompt on your phone."
            payment.save(update_fields=[
                "checkout_request_id", "merchant_request_id", "status", "result_description"
            ])
            messages.success(request, "M-Pesa prompt sent. Enter your PIN on your phone to complete your contribution.")
            return redirect("give")
        except (ValueError, InvalidOperation, Branch.DoesNotExist) as exc:
            if payment and payment.status == "initiated":
                payment.status = "failed"
                payment.result_description = str(exc)
                payment.save(update_fields=["status", "result_description"])
            messages.error(request, str(exc))
        except Exception as exc:
            if payment and payment.status == "initiated":
                payment.status = "failed"
                payment.result_description = "Payment request could not be started."
                payment.save(update_fields=["status", "result_description"])
            messages.error(request, f"PayHero payment request could not be started: {exc}")
    return render(request, "core/give.html", {"branches": branches})


@csrf_exempt
def mpesa_callback(request):
    """Receive PayHero callback and verify successful transactions with PayHero."""
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    try:
        data = json.loads(request.body.decode("utf-8"))
        result = data.get("response") or {}
        external_reference = result.get("ExternalReference")
        checkout_id = result.get("CheckoutRequestID")
        payment = None
        if external_reference:
            payment = MpesaPayment.objects.filter(external_reference=external_reference).first()
        if payment is None and checkout_id:
            payment = MpesaPayment.objects.filter(checkout_request_id=checkout_id).first()
        if payment is None:
            return JsonResponse({"status": "ignored", "message": "Unknown payment reference"}, status=200)

        # A callback alone is not treated as proof of payment. Confirm the
        # transaction directly against PayHero before crediting the church.
        callback_success = (
            str(result.get("Status", "")).lower() == "success"
            and str(result.get("ResultCode", "")) == "0"
        )
        if callback_success:
            verified = get_transaction_status(payment.merchant_request_id)
            if str(verified.get("status", "")).upper() != "SUCCESS":
                return JsonResponse({"status": "pending", "message": "Awaiting PayHero confirmation"}, status=200)

            receipt = str(result.get("MpesaReceiptNumber") or verified.get("provider_reference") or "")
            with transaction.atomic():
                locked_payment = MpesaPayment.objects.select_for_update().get(pk=payment.pk)
                if locked_payment.status != "paid":
                    locked_payment.receipt_number = receipt
                    locked_payment.status = "paid"
                    locked_payment.result_description = result.get("ResultDesc", "Payment confirmed by PayHero.")
                    locked_payment.save(update_fields=["receipt_number", "status", "result_description"])
                    if receipt and not Contribution.objects.filter(reference=receipt).exists():
                        Contribution.objects.create(
                            reference=receipt,
                            branch=locked_payment.branch,
                            member=locked_payment.user,
                            category="donation",
                            amount=locked_payment.amount,
                            method="mpesa",
                            recorded_by=locked_payment.user,
                            notes="Verified M-Pesa online giving via PayHero",
                        )
        else:
            # Do not downgrade an already-confirmed payment on a duplicate or
            # late failure notification.
            if payment.status != "paid":
                payment.status = "failed"
                payment.result_description = result.get("ResultDesc", "PayHero reported an unsuccessful payment.")
                payment.save(update_fields=["status", "result_description"])

        return JsonResponse({"status": "ok"})
    except Exception:
        # Return 200 to prevent endless webhook retries; the pending payment
        # remains visible for reconciliation if PayHero could not be queried.
        return JsonResponse({"status": "received"}, status=200)

