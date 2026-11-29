from django.shortcuts import render

from .models import (
    HomeBlock,
    Trip,
    SiteSettings,
    SiteStat,
)


def home(request):

    blocks = HomeBlock.objects.filter(
        is_active=True
    ).order_by(
        "order"
    )

    trips = Trip.objects.filter(
        is_active=True
    ).order_by(
        "order"
    )

    stats = SiteStat.objects.filter(
        is_active=True
    ).order_by(
        "order"
    )

    site_settings = SiteSettings.objects.first()

    context = {
        "blocks": blocks,
        "trips": trips,
        "stats": stats,
        "site_settings": site_settings,

        "registration_url": (
            getattr(site_settings, "registration_url", "")
            if site_settings else ""
        ),

        "community_url": (
            getattr(site_settings, "community_url", "")
            if site_settings else ""
        ),
    }

    return render(
        request,
        "home/home.html",
        context
    )