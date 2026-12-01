# Cheremo Worship Centre

A Django church website and management starter with a working public site, member registration and portal, branch-aware administration, attendance, finance records, events, sermons, media review, prayer requests, meetings and an M-Pesa Daraja STK Push integration point.

## Important scope and setup notes

This is a functional first release foundation. It includes real database models, forms, views, admin workflows and templates for the features listed below. It is not yet a production-audited church ERP: before public launch, configure hosting, HTTPS, email delivery, backups, Daraja credentials, a public callback URL, and review role/branch permissions with the church. The public Watch Live page currently provides a YouTube hand-off placeholder; configure the actual channel/embed when the church supplies it. Google Meet and Zoom meetings are managed by entering their links in admin.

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

## M-Pesa
Set Daraja credentials in `.env`. Set `MPESA_CALLBACK_URL` to the publicly reachable HTTPS endpoint `/payments/mpesa/callback/`. The current integration uses the standard STK Push flow. Use sandbox credentials and test end-to-end before production. Safaricom callbacks must be validated against your Daraja configuration and network/security controls before live use. Do not rely on a callback endpoint exposed to the public internet without production hardening.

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
- M-Pesa STK Push request and callback processing.
