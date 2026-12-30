"""Views for Subject CRUD and SyllabusTopic management."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, ProtectedError, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.academics.forms import SubjectForm, SyllabusTopicForm
from apps.academics.models import Subject, SyllabusTopic
from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin


class SubjectListView(StudentOwnershipMixin, ListView):
    """List student's subjects with search, archive filter, and topic progress."""

    model = Subject
    template_name = "academics/subject_list.html"
    context_object_name = "subjects"
    paginate_by = 9

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .annotate(
                topic_count=Count("topics", distinct=True),
                completed_topic_count=Count(
                    "topics", filter=Q(topics__is_completed=True), distinct=True
                ),
                logged_minutes=Sum("study_sessions__duration_minutes"),
            )
        )
        query = self.request.GET.get("q", "").strip()
        status_filter = self.request.GET.get("status", "active")

        if status_filter == "archived":
            qs = qs.filter(is_archived=True)
        elif status_filter == "all":
            pass
        else:
            qs = qs.filter(is_archived=False)

        if query:
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(code__icontains=query)
                | Q(instructor__icontains=query)
            )
        return qs.order_by("is_archived", "name", "id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.request.GET.get("q", "").strip()
        context["status_filter"] = self.request.GET.get("status", "active")
        return context


class SubjectDetailView(StudentOwnershipMixin, DetailView):
    """Display subject details, syllabus checklist, and related academic items."""

    model = Subject
    template_name = "academics/subject_detail.html"
    context_object_name = "subject"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        subject = self.object
        next_order = subject.topics.count() + 1
        context["topic_form"] = SyllabusTopicForm(initial={"order": next_order})
        context["topics"] = subject.topics.all()
        context["recent_tasks"] = subject.tasks.order_by("status", "due_date")[:5]
        context["upcoming_exams"] = subject.exams.order_by("exam_date")[:4]
        context["total_logged_minutes"] = (
            subject.study_sessions.aggregate(total=Sum("duration_minutes"))["total"] or 0
        )
        return context


class SubjectCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a new Subject owned by the logged-in student."""

    model = Subject
    form_class = SubjectForm
    template_name = "academics/subject_form.html"
    success_url = reverse_lazy("academics:list")
    success_message = "Subject added to your curriculum."


class SubjectUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Edit an existing student-owned Subject."""

    model = Subject
    form_class = SubjectForm
    template_name = "academics/subject_form.html"
    success_message = "Subject updated successfully."

    def get_success_url(self):
        return reverse_lazy("academics:detail", kwargs={"pk": self.object.pk})


class SubjectDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned Subject via POST only, protecting historical analytics."""

    def post(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk, student=request.user)
        name = subject.name
        try:
            subject.delete()
        except ProtectedError:
            messages.warning(
                request,
                f"Cannot delete '{name}' because it has historical study sessions or exams. "
                "Archive it instead to preserve your performance data.",
            )
            return redirect("academics:detail", pk=subject.pk)
        messages.success(request, f"Subject '{name}' and its related items were deleted.")
        return redirect("academics:list")


class SyllabusTopicCreateView(LoginRequiredMixin, View):
    """Add a syllabus topic to a student-owned subject via POST."""

    def post(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk, student=request.user)
        form = SyllabusTopicForm(request.POST)
        if form.is_valid():
            topic = form.save(commit=False)
            topic.subject = subject
            topic.save()
            messages.success(request, f"Added topic '{topic.title}'.")
        else:
            messages.error(request, "Could not add topic. Please provide a valid title.")
        return redirect("academics:detail", pk=subject.pk)


class SyllabusTopicToggleView(LoginRequiredMixin, View):
    """Toggle completion status of a syllabus topic owned by the student."""

    def post(self, request, topic_id):
        topic = get_object_or_404(SyllabusTopic, pk=topic_id, subject__student=request.user)
        topic.is_completed = not topic.is_completed
        topic.completed_at = timezone.now() if topic.is_completed else None
        topic.save(update_fields=["is_completed", "completed_at", "updated_at"])
        state_label = "completed" if topic.is_completed else "reopened"
        messages.success(request, f"Topic '{topic.title}' marked as {state_label}.")
        return redirect("academics:detail", pk=topic.subject.pk)


class SyllabusTopicDeleteView(LoginRequiredMixin, View):
    """Delete a syllabus topic owned by the student via POST."""

    def post(self, request, topic_id):
        topic = get_object_or_404(SyllabusTopic, pk=topic_id, subject__student=request.user)
        subject_pk = topic.subject.pk
        topic.delete()
        messages.info(request, "Syllabus topic removed.")
        return redirect("academics:detail", pk=subject_pk)
