

from django.shortcuts import redirect, render 
from django.contrib import messages
from functools import wraps 
from .models import UserRole 



def manager_or_higher_required(view_func): 
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs): 
        user = request.user 

        if hasattr(user, 'role') and user.role in [UserRole.MANAGER, UserRole.ADMIN]: 
            return view_func(request, *args, **kwargs)
        
        messages.error(request, "You do not have permission to access this page.")
        return render(request, "inventory/403.html", status=403)
    
    return _wrapped_view