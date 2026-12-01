from .models import Branch
def site_context(request):
    return {"active_branches": Branch.objects.filter(is_active=True)}
