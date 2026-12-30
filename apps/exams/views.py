"""Views for Exam management and marks recording."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from apps.academics.models import Subject
from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin
from apps.exams.forms import ExamForm, ExamResultForm
from apps.exams.models import Exam, ExamResult


class ExamListView(StudentOwnershipMixin, ListView):
    """List upcoming and completed exams with recorded marks summary."""

    model = Exam
    template_name = "exams/exam_list.html"
    context_object_name = "exams"
    paginate_by = 12

    def get_queryset(self):
        qs = super().get_queryset().select_related("subject", "result")
        subject_id = self.request.GET.get("subject", "")
        status = self.request.GET.get("status", "")
        if subject_id.isdigit():
            qs = qs.filter(subject_id=int(subject_id))
        if status == "upcoming":
            qs = qs.filter(is_completed=False)
        elif status == "completed":
            qs = qs.filter(is_completed=True)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_exams = Exam.objects.filter(student=self.request.user).select_related("result")
        results = [e.result for e in all_exams if hasattr(e, "result")]
        avg_pct = round(sum(r.percentage for r in results) / len(results), 1) if results else None

        context.update(
            {
                "subjects": Subject.objects.filter(student=self.request.user),
                "selected_subject": self.request.GET.get("subject", ""),
                "selected_status": self.request.GET.get("status", ""),
                "upcoming_count": all_exams.filter(is_completed=False).count(),
                "completed_count": all_exams.filter(is_completed=True).count(),
                "average_percentage": avg_pct,
            }
        )
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class ExamCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Schedule a new Exam."""

    model = Exam
    form_class = ExamForm
    template_name = "exams/exam_form.html"
    success_url = reverse_lazy("exams:list")
    success_message = "Exam scheduled successfully."


class ExamUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Update a student-owned Exam."""

    model = Exam
    form_class = ExamForm
    template_name = "exams/exam_form.html"
    success_url = reverse_lazy("exams:list")
    success_message = "Exam details updated."


class ExamDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned Exam via POST."""

    def post(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk, student=request.user)
        title = exam.title
        exam.delete()
        messages.success(request, f"Exam '{title}' removed.")
        return redirect("exams:list")


class ExamResultUpsertView(LoginRequiredMixin, View):
    """Create or update marks for a student-owned Exam."""

    template_name = "exams/exam_result_form.html"

    def get(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk, student=request.user)
        result = getattr(exam, "result", None)
        form = ExamResultForm(instance=result)
        return render(request, self.template_name, {"exam": exam, "form": form})

    def post(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk, student=request.user)
        result = getattr(exam, "result", None)
        form = ExamResultForm(request.POST, instance=result)
        if form.is_valid():
            with transaction.atomic():
                res_obj = form.save(commit=False)
                res_obj.exam = exam
                res_obj.save()
                if not exam.is_completed:
                    exam.is_completed = True
                    exam.save(update_fields=["is_completed", "updated_at"])
            messages.success(request, f"Marks saved for '{exam.title}'.")
            return redirect("exams:list")

        messages.error(request, "Please fix the marks validation errors below.")
        return render(request, self.template_name, {"exam": exam, "form": form})
