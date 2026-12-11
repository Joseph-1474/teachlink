from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        LECTURER = "lecturer", "Lecturer"
        ADMIN = "admin", "Admin"
        
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    phone_number = models.CharField(max_length=20, blank=True)
    

class LecturerProfile(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        UNDER_REVIEW = "under_review", "Under review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"
        INACTIVE = "inactive", "Inactive"
        
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="lecturer_profile")
    qualifications = models.TextField(blank=True)
    teaching_experience = models.TextField(blank=True)
    evaluation_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    approval_status = models.CharField(
        max_length=20, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="reviewed_lecturer_profiles",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)
    
    def __str__(self):
        return self.user.username
    
    @property
    def meets_pass_mark(self):
        return (
            self.evaluation_score is not None
            and self.evaluation_score >= settings.LECTURER_PASS_SCORE
        )

    def clean(self):
        if(
            self.approval_status == self.ApprovalStatus.APPROVED
            and not self.meets_pass_mark
        ):
            raise ValidationError(
                f"A lecturer needs a score of at least "
                f"{settings.LECTURER_PASS_SCORE} to be approved."
            )