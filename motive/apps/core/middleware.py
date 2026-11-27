from django.conf import settings

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://js.stripe.com",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob: https:",
    "media-src 'self' https:",
    "frame-src https://www.google.com https://js.stripe.com https://checkout.stripe.com https://www.youtube-nocookie.com https://player.vimeo.com",
    "connect-src 'self' https://api.stripe.com",
    "form-action 'self' https://checkout.stripe.com",
    "base-uri 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
])

# Staff-only API reference (Redoc) loads its bundle from jsDelivr and runs a blob worker.
API_DOCS_CSP = CSP.replace("script-src 'self'", "script-src 'self' https://cdn.jsdelivr.net") + "; worker-src blob:"


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith("/api/v1/docs"):
            response.headers.setdefault("Content-Security-Policy", API_DOCS_CSP)
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(self)")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        path = request.path
        if path.startswith(("/dashboard", "/account", "/cart", "/checkout", "/api/")):
            response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
            if path.startswith(("/dashboard", "/account", "/checkout")):
                response.headers.setdefault("Cache-Control", "no-store")
        if settings.ENVIRONMENT == "staging":
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response
