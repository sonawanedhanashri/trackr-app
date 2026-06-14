from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from .models import JobApplication
from datetime import datetime

def dashboard(request):
    # Get all applications
    applications = JobApplication.objects.all().order_by('-date_applied', '-created_at')

    # Get query params for filtering
    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if search_query:
        applications = applications.filter(
            Q(company_name__icontains=search_query) |
            Q(job_role__icontains=search_query) |
            Q(notes__icontains=search_query)
        )

    if status_filter:
        applications = applications.filter(status=status_filter)

    # Compute status metrics (always global stats for the dashboard counters)
    all_apps = JobApplication.objects.all()
    stats = {
        'total': all_apps.count(),
        'applied': all_apps.filter(status='Applied').count(),
        'interview': all_apps.filter(status='Interview').count(),
        'rejected': all_apps.filter(status='Rejected').count(),
        'offered': all_apps.filter(status='Offered').count(),
    }

    # Pass the status choices for dropdowns
    status_choices = JobApplication.STATUS_CHOICES

    context = {
        'applications': applications,
        'stats': stats,
        'status_choices': status_choices,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    return render(request, 'tracker/dashboard.html', context)

def add_application(request):
    if request.method == 'POST':
        company_name = request.POST.get('company_name', '').strip()
        job_role = request.POST.get('job_role', '').strip()
        date_applied = request.POST.get('date_applied')
        status = request.POST.get('status', 'Applied')
        notes = request.POST.get('notes', '').strip()

        if not company_name or not job_role or not date_applied:
            messages.error(request, "Company Name, Job Role, and Date Applied are required.")
            return redirect('dashboard')

        try:
            # Validate date format
            datetime.strptime(date_applied, '%Y-%m-%d')
            JobApplication.objects.create(
                company_name=company_name,
                job_role=job_role,
                date_applied=date_applied,
                status=status,
                notes=notes
            )
            messages.success(request, f"Successfully added application for {job_role} at {company_name}!")
        except ValueError:
            messages.error(request, "Invalid date format. Please use YYYY-MM-DD.")
        except Exception as e:
            messages.error(request, f"Error saving application: {e}")

    return redirect('dashboard')

def edit_application(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    if request.method == 'POST':
        company_name = request.POST.get('company_name', '').strip()
        job_role = request.POST.get('job_role', '').strip()
        date_applied = request.POST.get('date_applied')
        status = request.POST.get('status')
        notes = request.POST.get('notes', '').strip()

        if not company_name or not job_role or not date_applied:
            messages.error(request, "Company Name, Job Role, and Date Applied are required.")
            return redirect('dashboard')

        try:
            datetime.strptime(date_applied, '%Y-%m-%d')
            application.company_name = company_name
            application.job_role = job_role
            application.date_applied = date_applied
            application.status = status
            application.notes = notes
            application.save()
            messages.success(request, f"Successfully updated application for {job_role} at {company_name}!")
        except ValueError:
            messages.error(request, "Invalid date format. Please use YYYY-MM-DD.")
        except Exception as e:
            messages.error(request, f"Error updating application: {e}")

    return redirect('dashboard')

def delete_application(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    if request.method == 'POST':
        try:
            company_name = application.company_name
            job_role = application.job_role
            application.delete()
            messages.success(request, f"Successfully deleted application for {job_role} at {company_name}.")
        except Exception as e:
            messages.error(request, f"Error deleting application: {e}")
    return redirect('dashboard')
