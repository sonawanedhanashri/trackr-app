from django.test import TestCase
from django.urls import reverse
from .models import JobApplication
from datetime import date

class JobApplicationModelTest(TestCase):
    def test_job_application_creation(self):
        job = JobApplication.objects.create(
            company_name="Google",
            job_role="Software Engineer",
            date_applied=date(2026, 6, 1),
            status="Applied",
            notes="Referral from a friend"
        )
        self.assertEqual(job.company_name, "Google")
        self.assertEqual(job.job_role, "Software Engineer")
        self.assertEqual(str(job), "Software Engineer at Google")

class JobApplicationViewsTest(TestCase):
    def setUp(self):
        # Create some test applications
        self.job1 = JobApplication.objects.create(
            company_name="Canva",
            job_role="Product Designer",
            date_applied=date(2026, 6, 10),
            status="Interview",
            notes="Portfolio presentation next week"
        )
        self.job2 = JobApplication.objects.create(
            company_name="Stripe",
            job_role="Backend Developer",
            date_applied=date(2026, 6, 12),
            status="Applied",
            notes="Take-home test completed"
        )

    def test_dashboard_view(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'tracker/dashboard.html')
        
        # Verify application data is in context
        self.assertEqual(len(response.context['applications']), 2)
        
        # Verify stats are correct
        stats = response.context['stats']
        self.assertEqual(stats['total'], 2)
        self.assertEqual(stats['interview'], 1)
        self.assertEqual(stats['applied'], 1)
        self.assertEqual(stats['offered'], 0)
        self.assertEqual(stats['rejected'], 0)

    def test_dashboard_filtering_and_search(self):
        # Test status filtering
        response = self.client.get(reverse('dashboard') + '?status=Interview')
        self.assertEqual(len(response.context['applications']), 1)
        self.assertEqual(response.context['applications'][0].company_name, "Canva")

        # Test search query
        response = self.client.get(reverse('dashboard') + '?search=Stripe')
        self.assertEqual(len(response.context['applications']), 1)
        self.assertEqual(response.context['applications'][0].company_name, "Stripe")

    def test_add_application_view(self):
        # Test valid post creates application and redirects
        response = self.client.post(reverse('add_application'), {
            'company_name': 'Netflix',
            'job_role': 'Core Engineer',
            'date_applied': '2026-06-14',
            'status': 'Offered',
            'notes': 'Great interview round!'
        })
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(JobApplication.objects.count(), 3)
        netflix_job = JobApplication.objects.get(company_name='Netflix')
        self.assertEqual(netflix_job.status, 'Offered')

        # Test invalid post (missing fields) doesn't create application
        response = self.client.post(reverse('add_application'), {
            'company_name': '',
            'job_role': 'Developer',
            'date_applied': '2026-06-14',
            'status': 'Applied'
        })
        self.assertEqual(JobApplication.objects.count(), 3)

    def test_edit_application_view(self):
        # Update Canva application
        response = self.client.post(reverse('edit_application', args=[self.job1.id]), {
            'company_name': 'Canva Inc',
            'job_role': 'Senior Product Designer',
            'date_applied': '2026-06-10',
            'status': 'Offered',
            'notes': 'Offered position!'
        })
        self.assertRedirects(response, reverse('dashboard'))
        self.job1.refresh_from_db()
        self.assertEqual(self.job1.company_name, "Canva Inc")
        self.assertEqual(self.job1.job_role, "Senior Product Designer")
        self.assertEqual(self.job1.status, "Offered")

    def test_delete_application_view(self):
        # Delete Stripe application
        response = self.client.post(reverse('delete_application', args=[self.job2.id]))
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(JobApplication.objects.count(), 1)
        with self.assertRaises(JobApplication.DoesNotExist):
            JobApplication.objects.get(pk=self.job2.id)
