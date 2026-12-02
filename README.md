# Cheremo Worship Centre

A Django church website and management starter with a working public site, member registration and portal, branch-aware administration, attendance, finance records, events, sermons, media review, prayer requests, meetings and a PayHero M-Pesa STK Push integration.

## Important scope and setup notes

This is a functional first release foundation. It includes real database models, forms, views, admin workflows and templates for the features listed below. It is not yet a production-audited church ERP: before public launch, configure hosting, HTTPS, email delivery, backups, PayHero API credentials, a public callback URL, and review role/branch permissions with the church. The public Watch Live page currently provides a YouTube hand-off placeholder; configure the actual channel/embed when the church supplies it. Google Meet and Zoom meetings are managed by entering their links in admin.

## Requirements
- Python 3.10+
- Windows PowerShell, macOS or Linux

## Install on Windows PowerShell
```powershell
cd C:\path\to\Cheremo_Worship_Centre
py -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```
Open http://127.0.0.1:8000/ and admin at http://127.0.0.1:8000/admin/.

## First-time configuration
1. Sign in to `/admin/`.
2. Create the church branches.
3. Create Hero Slides (upload images, add titles, subtitles, button links, set active and order).
4. Add events, sermons, announcements and meetings.
5. Add staff users under Users, then create/update their Profiles with role, branch and active status.
6. Review member applications in Profiles; set approved profiles to Active and assign their branch.
7. Record physical giving and expenses through the admin console.
8. Media uploads are created as Pending. A reviewer should change status to Approved/Published and set `approved_by` as appropriate.

## PayHero M-Pesa payments
The giving form uses PayHero's M-Pesa STK Push API (`POST https://backend.payhero.co.ke/api/v2/payments`). The Basic Auth token and channel ID are read only by the Django server from environment variables; they are never sent to the browser.

Add these entries to your existing server-side `.env` file (do not overwrite your existing `SECRET_KEY`, database, or host settings):

```env
PAYHERO_BASIC_AUTH="Basic PASTE_YOUR_COMPLETE_PAYHERO_BASIC_AUTH_TOKEN_HERE"
PAYHERO_CHANNEL_ID=YOUR_NUMERIC_CHANNEL_ID
PAYHERO_CALLBACK_URL=https://yourdomain.com/payments/payhero/callback/
```

Get the Basic Auth token from PayHero Dashboard → API Keys, and the numeric channel ID from Payment Channels → My Payment Channels. The callback URL must be the public HTTPS address of this Django application. After deploying the updated code, run `python manage.py migrate` to add the PayHero external-reference field, then restart the application. Test with a small payment before accepting normal contributions. Successful callbacks are checked against PayHero's transaction-status endpoint before a contribution is recorded, and duplicate callbacks do not create duplicate contributions.

Keep the `.env` file private and out of Git. Never paste API credentials into templates or browser-side JavaScript.

## Notes on access control
- Membership registration creates a Pending profile; pending users cannot enter the portal.
- Central admin roles see church-wide dashboard summaries.
- Branch staff dashboard summaries are scoped to their assigned branch.
- Members can view their own giving and attendance.
- Django admin is the data-management interface in this release. Only trusted staff should receive Django staff access. Configure Django admin permissions carefully; the simplified default admin registration is intended for initial local testing and requires permission hardening before production.
- Use separate staff accounts, strong passwords and HTTPS in production.

## Included features
- Pink responsive website with automatic/manual hero carousel.
- Public about, branches, events, sermons, gallery, live, giving, contact and prayer pages.
- Member application, login/logout, pending approval, member dashboard, own attendance and own giving.
- Branch-aware records and management models.
- Events, attendance, contributions, expenses, media review, sermons, prayer requests, meetings, announcements.
- PayHero M-Pesa STK Push request, callback handling and transaction-status verification.
