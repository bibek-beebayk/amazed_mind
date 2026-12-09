from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import SubscribeForm
from .models import Subscriber


@require_POST
def subscribe(request):
    form = SubscribeForm(request.POST)
    if form.is_valid():
        _, created = Subscriber.objects.get_or_create(email=form.cleaned_data["email"].lower())
        messages.success(request, "You're in! Watch your inbox." if created else "You're already on the list.")
    elif "website" in form.errors:
        messages.success(request, "You're in! Watch your inbox.")  # silently drop bots
    else:
        messages.error(request, "Please enter a valid email address.")
    nxt = request.POST.get("next", "/")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        nxt = "/"
    return redirect(nxt)
