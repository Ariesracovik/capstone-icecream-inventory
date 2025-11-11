import re 
from django.http import HttpResponseNotFound


ADMIN_RE = re.compile(r"^/admin(?:/|$)")

class AdminAccessMiddleware:
    """
    Middleware to restrict access to admin pages to users with admin role only.
    """


    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if ADMIN_RE.match(request.path_info): 
            if not (request.user.is_authenticated and request.user.is_staff): 
                return HttpResponseNotFound()
        return self.get_response(request)