import os
import json
import requests
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import GeneratedResume

def home(request):
    return render(request, 'index.html')

def generate_resume(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    webhook_url = os.getenv('N8N_WEBHOOK_URL')
    if not webhook_url:
        return JsonResponse({'error': 'Server configuration error'}, status=500)

    # ১. প্রথমেই ডেটাবেসে 'processing' স্ট্যাটাস দিয়ে রেকর্ড তৈরি করুন
    resume = GeneratedResume.objects.create(
        name=request.POST.get('Name', ''),
        email=request.POST.get('Email', ''),
        job_role=request.POST.get('JobRole', ''),
        status='processing'
    )

    # ২. resume_id সহ ফর্মের ডেটা n8n-এ পাঠান
    form_data = {
        'resume_id': str(resume.id),
        'Name': resume.name,
        'Email': resume.email,
        'Phone': request.POST.get('Phone', ''),
        'JobRole': resume.job_role,
        'Skills': request.POST.get('Skills', ''),
        'Experience': request.POST.get('Experience', ''),
    }

    files = {}
    if 'certificate' in request.FILES:
        uploaded_file = request.FILES['certificate']
        files['certificate'] = (
            uploaded_file.name,
            uploaded_file.read(),
            uploaded_file.content_type
        )

    try:
        # n8n Webhook 'Immediately' রেসপন্স করবে, তাই ১০ সেকেন্ড টাইমআউটই যথেষ্ট
        n8n_response = requests.post(
            webhook_url,
            data=form_data,
            files=files if files else None,
            timeout=10
        )
        n8n_response.raise_for_status()
        
        # ফ্রন্টএন্ডকে resume_id ফেরত দিন যাতে সে পোলিং করতে পারে
        return JsonResponse({'status': 'processing', 'resume_id': resume.id})
        
    except requests.exceptions.RequestException:
        resume.delete()
        return JsonResponse({'error': 'Failed to start AI service.'}, status=502)

@csrf_exempt
def n8n_callback(request):
    """n8n কাজ শেষ করে এই URL-এ রিজিউমের HTML পাঠাবে"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            resume_id = data.get('resume_id')
            html_output = data.get('html_content')

            resume = GeneratedResume.objects.get(id=resume_id)
            resume.html_content = html_output
            resume.status = 'completed'
            resume.save()
            return JsonResponse({'status': 'saved'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid method'}, status=405)

def check_resume_status(request, resume_id):
    """ফ্রন্টএন্ড প্রতি ৫ সেকেন্ড পরপর চেক করবে কাজ শেষ হয়েছে কি না"""
    resume = get_object_or_404(GeneratedResume, id=resume_id)
    if resume.status == 'completed':
        return JsonResponse({'status': 'completed', 'html': resume.html_content})
    return JsonResponse({'status': 'processing'})
