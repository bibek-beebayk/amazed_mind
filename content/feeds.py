from django.contrib.syndication.views import Feed
from .models import Article


class LatestArticlesFeed(Feed):
    title = "Amazed Mind"
    link = "/"
    description = "Amazing facts and stories that blow your mind."

    def items(self):
        return Article.published.all()[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_pubdate(self, item):
        return item.published_at
