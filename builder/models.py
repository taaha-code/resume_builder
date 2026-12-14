from django.db import models

class GeneratedResume(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    job_role = models.CharField(max_length=150)
    html_content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.job_role}"
