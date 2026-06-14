from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from .models import JobApplication, UserProfile
from datetime import datetime
import datetime as dt
import calendar
import json

@login_required
def dashboard(request):
    # Get all applications for the logged-in user
    applications = JobApplication.objects.filter(user=request.user).order_by('-date_applied', '-created_at')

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

    # Compute status metrics for request.user
    user_apps = JobApplication.objects.filter(user=request.user)
    stats = {
        'total': user_apps.count(),
        'applied': user_apps.filter(status='Applied').count(),
        'interview': user_apps.filter(status='Interview').count(),
        'rejected': user_apps.filter(status='Rejected').count(),
        'offered': user_apps.filter(status='Offered').count(),
    }

    # Pass the status choices for dropdowns
    status_choices = JobApplication.STATUS_CHOICES

    # Compile Chart.js datasets
    # 1. Status Pie Chart
    chart_status_labels = ['Applied', 'Interview', 'Offered', 'Rejected']
    chart_status_data = [stats['applied'], stats['interview'], stats['offered'], stats['rejected']]
    
    # 2. Applications per month (Last 6 months)
    months_labels = []
    months_data = []
    today = dt.date.today()
    for i in range(5, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        
        month_name = calendar.month_name[m][:3]
        months_labels.append(f"{month_name} {y}")
        
        count = JobApplication.objects.filter(
            user=request.user,
            date_applied__year=y,
            date_applied__month=m
        ).count()
        months_data.append(count)

    context = {
        'applications': applications,
        'stats': stats,
        'status_choices': status_choices,
        'search_query': search_query,
        'status_filter': status_filter,
        # JSON strings for javascript consumption
        'chart_status_labels': json.dumps(chart_status_labels),
        'chart_status_data': json.dumps(chart_status_data),
        'chart_months_labels': json.dumps(months_labels),
        'chart_months_data': json.dumps(months_data),
    }
    return render(request, 'tracker/dashboard.html', context)

@login_required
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
                user=request.user,
                company_name=company_name,
                job_role=job_role,
                date_applied=date_applied,
                status=status,
                notes=notes
            )
            
            # Send email notification
            if request.user.email:
                subject = f"Job Application Tracked: {job_role} at {company_name}"
                message = (
                    f"Hi {request.user.username},\n\n"
                    f"You have successfully added a new job application to Trackr.!\n\n"
                    f"• Company: {company_name}\n"
                    f"• Role: {job_role}\n"
                    f"• Date Applied: {date_applied}\n"
                    f"• Status: {status}\n"
                    f"• Notes: {notes if notes else 'None'}\n\n"
                    f"We're rooting for you! We'll help you track your progress.\n\n"
                    f"Best regards,\n"
                    f"The Trackr. Team"
                )
                try:
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [request.user.email],
                        fail_silently=True
                    )
                except Exception as mail_err:
                    print(f"Error sending email: {mail_err}")
            
            messages.success(request, f"Successfully added application for {job_role} at {company_name}!")
        except ValueError:
            messages.error(request, "Invalid date format. Please use YYYY-MM-DD.")
        except Exception as e:
            messages.error(request, f"Error saving application: {e}")

    return redirect('dashboard')

@login_required
def edit_application(request, pk):
    application = get_object_or_404(JobApplication, pk=pk, user=request.user)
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

@login_required
def delete_application(request, pk):
    application = get_object_or_404(JobApplication, pk=pk, user=request.user)
    if request.method == 'POST':
        try:
            company_name = application.company_name
            job_role = application.job_role
            application.delete()
            messages.success(request, f"Successfully deleted application for {job_role} at {company_name}.")
        except Exception as e:
            messages.error(request, f"Error deleting application: {e}")
    return redirect('dashboard')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username_or_email = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = None
        if '@' in username_or_email:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        else:
            user = authenticate(username=username_or_email, password=password)

        if user is not None:
            login(request, user)
            
            # Claim all unowned jobs for this user (migrating existing data!)
            unowned_jobs = JobApplication.objects.filter(user__isnull=True)
            if unowned_jobs.exists():
                unowned_jobs.update(user=user)
                
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'tracker/login.html')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')

        if not username or not email or not password:
            messages.error(request, "All fields are required.")
            return render(request, 'tracker/register.html')

        if password != password_confirm:
            messages.error(request, "Passwords do not match.")
            return render(request, 'tracker/register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username is already taken.")
            return render(request, 'tracker/register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")
            return render(request, 'tracker/register.html')

        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            
            # Claim all unowned jobs for this user (migrating existing data!)
            unowned_jobs = JobApplication.objects.filter(user__isnull=True)
            if unowned_jobs.exists():
                unowned_jobs.update(user=user)
                
            messages.success(request, f"Account created! Welcome to Trackr., {username}!")
            return redirect('dashboard')
        except Exception as e:
            messages.error(request, f"Error creating account: {e}")

    return render(request, 'tracker/register.html')

def logout_view(request):
    logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect('login')

@login_required
def profile_view(request):
    # Ensure profile exists (fallback)
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        
        bio = request.POST.get('bio', '').strip()
        location = request.POST.get('location', '').strip()
        title = request.POST.get('title', '').strip()
        github = request.POST.get('github_profile', '').strip()
        linkedin = request.POST.get('linkedin_profile', '').strip()

        if email:
            # Check unique email
            if User.objects.filter(email=email).exclude(pk=request.user.pk).exists():
                messages.error(request, "Email is already registered by another user.")
                return redirect('profile')
            request.user.email = email
            
        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.save()

        profile.bio = bio
        profile.location = location
        profile.title = title
        profile.github_profile = github
        profile.linkedin_profile = linkedin

        if 'avatar' in request.FILES:
            profile.avatar = request.FILES['avatar']

        profile.save()
        messages.success(request, "Your profile has been successfully updated!")
        return redirect('profile')

    # Calculate statistics
    user_jobs = JobApplication.objects.filter(user=request.user)
    total_count = user_jobs.count()
    applied_count = user_jobs.filter(status='Applied').count()
    interview_count = user_jobs.filter(status='Interview').count()
    offered_count = user_jobs.filter(status='Offered').count()
    rejected_count = user_jobs.filter(status='Rejected').count()

    interview_rate = 0
    offer_rate = 0
    rejection_rate = 0
    applied_pct = 0
    interview_pct = 0
    offered_pct = 0
    rejected_pct = 0
    
    if total_count > 0:
        interview_rate = round((interview_count / total_count) * 100)
        offer_rate = round((offered_count / total_count) * 100)
        rejection_rate = round((rejected_count / total_count) * 100)
        applied_pct = round((applied_count / total_count) * 100)
        interview_pct = round((interview_count / total_count) * 100)
        offered_pct = round((offered_count / total_count) * 100)
        rejected_pct = round((rejected_count / total_count) * 100)

    stats = {
        'total': total_count,
        'applied': applied_count,
        'interview': interview_count,
        'offered': offered_count,
        'rejected': rejected_count,
        'interview_rate': interview_rate,
        'offer_rate': offer_rate,
        'rejection_rate': rejection_rate,
        'applied_pct': applied_pct,
        'interview_pct': interview_pct,
        'offered_pct': offered_pct,
        'rejected_pct': rejected_pct,
    }

    context = {
        'profile': profile,
        'stats': stats,
    }
    return render(request, 'tracker/profile.html', context)
