import os
import requests
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from .models import GeneratedResume

def home(request):
    # লক্ষ্য করুন: এখানে আর কোনো Webhook URL টেমপ্লেটে পাঠানো হচ্ছে না!
    return render(request, 'index.html')

def generate_resume(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    webhook_url = os.getenv('N8N_WEBHOOK_URL')
    if not webhook_url:
        return JsonResponse({'error': 'Server configuration error'}, status=500)

    # ফর্মের ডেটা সংগ্রহ
    form_data = {
        'Name': request.POST.get('Name', ''),
        'Email': request.POST.get('Email', ''),
        'Phone': request.POST.get('Phone', ''),
        'JobRole': request.POST.get('JobRole', ''),
        'Skills': request.POST.get('Skills', ''),
        'Experience': request.POST.get('Experience', ''),
    }

    # ফাইল থাকলে সেটি প্যাকেজ করা
    files = {}
    if 'certificate' in request.FILES:
        uploaded_file = request.FILES['certificate']
        files['certificate'] = (
            uploaded_file.name,
            uploaded_file.read(),
            uploaded_file.content_type
        )

    try:
        # Django সার্ভার গোপনে n8n-এ রিকোয়েস্ট পাঠাচ্ছে
        n8n_response = requests.post(
            webhook_url,
            data=form_data,
            files=files if files else None,
            timeout=60
        )
        n8n_response.raise_for_status()

        html_output = n8n_response.text

        # ডেটাবেসে রেকর্ড সেভ করা (models.py এর ফিল্ড অনুযায়ী আপডেট করা হয়েছে)
        GeneratedResume.objects.create(
            name=form_data['Name'],
            email=form_data['Email'],
            job_role=form_data['JobRole'],
            html_content=html_output
        )

        return HttpResponse(html_output, content_type='text/html; charset=utf-8')

    except requests.exceptions.RequestException:
        return JsonResponse({'error': 'Failed to generate resume from AI service.'}, status=502)
