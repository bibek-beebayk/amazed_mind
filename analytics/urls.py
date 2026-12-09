from django.urls import path
from . import views

urlpatterns = [
    path("a/e/", views.collect, name="analytics_collect"),
    path("analytics/", views.dashboard, name="analytics_dashboard"),
]
