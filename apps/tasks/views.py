"""Views for Task and Assignment CRUD, filtering, and quick completion."""
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from apps.academics.models import Subject
from apps.achievements.services import evaluate_badges_for_student
from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin, safe_redirect
from apps.tasks.forms import TaskForm
from apps.tasks.models import Task


class TaskListView(StudentOwnershipMixin, ListView):
    """List student tasks with search, status/priority/subject filters, and pagination."""

    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"
    paginate_by = 10

    def get_queryset(self):
        qs = super().get_queryset().select_related("subject")
        query = self.request.GET.get("q", "").strip()
        status = self.request.GET.get("status", "")
        priority = self.request.GET.get("priority", "")
        subject_id = self.request.GET.get("subject", "")

        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query))
        if status in dict(Task.STATUS_CHOICES):
            qs = qs.filter(status=status)
        if priority in dict(Task.PRIORITY_CHOICES):
            qs = qs.filter(priority=priority)
        if subject_id.isdigit():
            qs = qs.filter(subject_id=int(subject_id))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_tasks = Task.objects.filter(student=self.request.user)
        now = timezone.now()
        context.update(
            {
                "subjects": Subject.objects.filter(student=self.request.user, is_archived=False),
                "search_query": self.request.GET.get("q", "").strip(),
                "selected_status": self.request.GET.get("status", ""),
                "selected_priority": self.request.GET.get("priority", ""),
                "selected_subject": self.request.GET.get("subject", ""),
                "total_count": all_tasks.count(),
                "pending_count": all_tasks.exclude(status="completed").count(),
                "overdue_count": all_tasks.exclude(status="completed").filter(due_date__lt=now).count(),
                "completed_count": all_tasks.filter(status="completed").count(),
            }
        )
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class TaskCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a new student-owned Task."""

    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_url = reverse_lazy("tasks:list")
    success_message = "Task created successfully."


class TaskUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Edit an existing student-owned Task."""

    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_url = reverse_lazy("tasks:list")
    success_message = "Task updated successfully."


class TaskDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned Task via POST only."""

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, student=request.user)
        title = task.title
        task.delete()
        messages.success(request, f"Task '{title}' deleted.")
        return redirect("tasks:list")


class TaskToggleStatusView(StudentOwnershipMixin, View):
    """Toggle task completion status via POST."""

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, student=request.user)
        if task.status == "completed":
            task.status = "todo"
            msg = f"'{task.title}' moved back to To Do."
        else:
            task.status = "completed"
            msg = f"Great job! '{task.title}' marked as completed."
        task.save()
        messages.success(request, msg)
        if task.status == "completed":
            for badge in evaluate_badges_for_student(request.user):
                messages.success(request, f"Achievement unlocked: {badge.name}!")
        return safe_redirect(request, "tasks:list")
