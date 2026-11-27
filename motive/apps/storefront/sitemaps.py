from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.catalog.models import Category, Product
from apps.content.models import Article, Page
from apps.gallery.models import Project
from apps.services.models import Service


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return ["storefront:home", "storefront:shop", "storefront:vehicles", "storefront:services",
                "storefront:builds", "storefront:contact", "storefront:quote", "storefront:customise",
                "storefront:faq", "storefront:news"]

    def location(self, item):
        return reverse(item)


class ProductSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return Product.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class CategorySitemap(Sitemap):
    def items(self):
        return Category.objects.filter(is_active=True)


class ServiceSitemap(Sitemap):
    def items(self):
        return Service.objects.filter(is_published=True)


class ProjectSitemap(Sitemap):
    def items(self):
        return Project.objects.filter(status=Project.PUBLISHED)


class PageSitemap(Sitemap):
    def items(self):
        return Page.objects.published()


class ArticleSitemap(Sitemap):
    def items(self):
        return Article.objects.published()


SITEMAPS = {"static": StaticSitemap, "products": ProductSitemap, "categories": CategorySitemap,
            "services": ServiceSitemap, "builds": ProjectSitemap, "pages": PageSitemap, "news": ArticleSitemap}
