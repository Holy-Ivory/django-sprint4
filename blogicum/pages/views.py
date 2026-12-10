from django.views.generic import TemplateView

class AboutView(TemplateView):
    template_name = 'pages/about.html'

class RulesView(TemplateView):
    template_name = 'pages/rules.html'

from django.shortcuts import render

def custom_404(request, exception):
    return render(request, 'pages/404.html', status=404)

def custom_500(request):
    return render(request, 'pages/500.html', status=500)

def custom_403(request, exception):
    return render(request, 'pages/403csrf.html', status=403)