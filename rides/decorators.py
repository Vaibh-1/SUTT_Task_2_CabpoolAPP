from functools import wraps
from django.shortcuts import redirect

def fill_the_details_form_first(view_func):              
    @wraps(view_func)                    
    def wrapper(request, *args, **kwargs):    
        if not hasattr(request.user, "studentdetails"):                         
            return redirect("student_details")        
        return view_func(request, *args, **kwargs) 
    return wrapper
