from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("stories/<slug:slug>/", views.article_detail, name="article_detail"),
    path("topics/", views.topic_list, name="topic_list"),
    path("topics/<slug:slug>/", views.topic_detail, name="topic_detail"),
    path("watch/", views.watch, name="watch"),
    path("about/", views.about, name="about"),
    path("search/", views.search, name="search"),
]
