from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import UserProfile, StudentResume, CareerTemplate
import json

class StudentResumeLimitTests(TestCase):
    def setUp(self):
        # Create career template
        self.career = CareerTemplate.objects.create(
            name="Sistemas",
            occupational_profile="Desarrollador de software junior.",
            study_plan="Algoritmos, bases de datos."
        )
        
        # Create student user 1
        self.student1 = User.objects.create_user(
            username="student1",
            email="student1@example.com",
            password="password123"
        )
        self.profile1 = UserProfile.objects.create(
            user=self.student1,
            document_type="CC",
            document_number="123456",
            hierarchy="ESTUDIANTE"
        )
        
        # Create student user 2
        self.student2 = User.objects.create_user(
            username="student2",
            email="student2@example.com",
            password="password123"
        )
        self.profile2 = UserProfile.objects.create(
            user=self.student2,
            document_type="CC",
            document_number="654321",
            hierarchy="ESTUDIANTE"
        )
        
        # Create admin user
        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="password123"
        )
        
    def test_dashboard_context_has_resumes(self):
        self.client.login(username="student1", password="password123")
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('resumes', response.context)
        self.assertEqual(len(response.context['resumes']), 0)
        
        # Create a resume
        resume = StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One"}
        )
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['resumes']), 1)
        self.assertEqual(response.context['resumes'][0], resume)

    def test_resume_limit_welcome_and_builder_redirect(self):
        self.client.login(username="student1", password="password123")
        
        # Access views when 0 resumes - should succeed (status 200)
        response = self.client.get(reverse('resume_welcome'))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse('resume_builder'))
        self.assertEqual(response.status_code, 200)
        
        # Create 1st resume
        StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One"}
        )
        
        # Access views when 1 resume - should succeed (status 200)
        response = self.client.get(reverse('resume_welcome'))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse('resume_builder'))
        self.assertEqual(response.status_code, 200)
        
        # Create 2nd resume
        StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One Resume 2"}
        )
        
        # Access views when 2 resumes - should redirect to dashboard
        response = self.client.get(reverse('resume_welcome'))
        self.assertRedirects(response, reverse('dashboard'))
        response = self.client.get(reverse('resume_builder'))
        self.assertRedirects(response, reverse('dashboard'))

    def test_resume_limit_save_endpoint(self):
        self.client.login(username="student1", password="password123")
        
        payload = {
            "career_id": self.career.id,
            "resume_data": {
                "full_name": "Student One",
                "study_status": "En Curso"
            }
        }
        
        # Save 1st resume
        response = self.client.post(
            reverse('resume_save'),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        
        # Save 2nd resume
        response = self.client.post(
            reverse('resume_save'),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        
        # Attempt to save 3rd resume
        response = self.client.post(
            reverse('resume_save'),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data['status'], 'error')
        self.assertIn('límite máximo', data['message'])

    def test_resume_delete_ownership_and_permission(self):
        # Create a resume owned by student 1
        cv = StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One"}
        )
        
        # Student 2 tries to delete student 1's resume - should be forbidden (403)
        self.client.login(username="student2", password="password123")
        response = self.client.post(reverse('resume_delete', args=[cv.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(StudentResume.objects.filter(id=cv.id).exists())
        self.client.logout()
        
        # Student 1 deletes their own resume - should succeed
        self.client.login(username="student1", password="password123")
        response = self.client.post(reverse('resume_delete', args=[cv.id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(StudentResume.objects.filter(id=cv.id).exists())
        self.client.logout()
        
        # Admin can delete any resume
        cv2 = StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One Resume 2"}
        )
        self.client.login(username="admin", password="password123")
        response = self.client.post(reverse('resume_delete', args=[cv2.id]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(StudentResume.objects.filter(id=cv2.id).exists())

    def test_deleting_resume_restores_capacity(self):
        self.client.login(username="student1", password="password123")
        
        # Create 2 resumes
        cv1 = StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One CV1"}
        )
        cv2 = StudentResume.objects.create(
            student=self.student1,
            career=self.career,
            resume_data={"full_name": "Student One CV2"}
        )
        
        # Verify limit is active
        response = self.client.get(reverse('resume_builder'))
        self.assertRedirects(response, reverse('dashboard'))
        
        # Delete one resume
        response = self.client.post(reverse('resume_delete', args=[cv1.id]))
        self.assertEqual(response.status_code, 200)
        
        # Verify capacity is restored (limit is now 1, so builder should be accessible)
        response = self.client.get(reverse('resume_builder'))
        self.assertEqual(response.status_code, 200)


class AdminDirectMessageTests(TestCase):
    def setUp(self):
        # Create career template
        self.career = CareerTemplate.objects.create(
            name="Sistemas",
            occupational_profile="Desarrollador de software junior.",
            study_plan="Algoritmos, bases de datos."
        )
        
        # Create student user 1
        self.student1 = User.objects.create_user(
            username="student1",
            email="student1@example.com",
            password="password123"
        )
        self.profile1 = UserProfile.objects.create(
            user=self.student1,
            document_type="CC",
            document_number="123456",
            hierarchy="ESTUDIANTE"
        )
        
        # Create student user 2
        self.student2 = User.objects.create_user(
            username="student2",
            email="student2@example.com",
            password="password123"
        )
        self.profile2 = UserProfile.objects.create(
            user=self.student2,
            document_type="CC",
            document_number="654321",
            hierarchy="ESTUDIANTE"
        )
        
        # Create admin user
        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="password123"
        )

    def test_send_message_to_multiple_students(self):
        self.client.login(username="admin", password="password123")
        
        # Verify no messages exist yet
        self.assertEqual(DirectMessage.objects.count(), 0)
        
        # Send message to student 1 and student 2
        response = self.client.post(
            reverse('send_direct_message'),
            data={
                'target_user_ids': [self.student1.id, self.student2.id],
                'content': 'Mensaje grupal de prueba'
            }
        )
        
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(DirectMessage.objects.count(), 2)
        
        msg1 = DirectMessage.objects.get(target_user=self.student1)
        self.assertEqual(msg1.content, 'Mensaje grupal de prueba')
        self.assertEqual(msg1.sender, self.admin)
        
        msg2 = DirectMessage.objects.get(target_user=self.student2)
        self.assertEqual(msg2.content, 'Mensaje grupal de prueba')
        self.assertEqual(msg2.sender, self.admin)

    def test_send_message_to_single_student_legacy_compatibility(self):
        self.client.login(username="admin", password="password123")
        
        # Send message using legacy field 'target_user_id'
        response = self.client.post(
            reverse('send_direct_message'),
            data={
                'target_user_id': self.student1.id,
                'content': 'Mensaje individual legado'
            }
        )
        
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(DirectMessage.objects.count(), 1)
        
        msg = DirectMessage.objects.first()
        self.assertEqual(msg.target_user, self.student1)
        self.assertEqual(msg.content, 'Mensaje individual legado')
        self.assertEqual(msg.sender, self.admin)

