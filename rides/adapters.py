from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from django.shortcuts import redirect   # or render

class BitsOnlyAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        email = sociallogin.user.email
        if email.endswith("@pilani.bits-pilani.ac.in"):
            pass
        else:
            raise ImmediateHttpResponse(redirect("bits_login_only")) # ill make it redirect to a page which shows please use your bits email id and a option to login again