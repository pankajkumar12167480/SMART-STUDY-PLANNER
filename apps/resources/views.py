"""Views for StudyNote and StudyResource CRUD."""
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.academics.models import Subject
from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin
from apps.resources.forms import StudyNoteForm, StudyResourceForm
from apps.resources.models import StudyNote, StudyResource


class NoteListView(StudentOwnershipMixin, ListView):
    """List student notes with search, subject filter, and pagination."""

    model = StudyNote
    template_name = "resources/note_list.html"
    context_object_name = "notes"
    paginate_by = 9

    def get_queryset(self):
        qs = super().get_queryset().select_related("subject")
        query = self.request.GET.get("q", "").strip()
        subject_id = self.request.GET.get("subject", "")
        if query:
            qs = qs.filter(
                Q(title__icontains=query) | Q(content__icontains=query) | Q(tags__icontains=query)
            )
        if subject_id.isdigit():
            qs = qs.filter(subject_id=int(subject_id))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subjects"] = Subject.objects.filter(student=self.request.user)
        context["search_query"] = self.request.GET.get("q", "").strip()
        context["selected_subject"] = self.request.GET.get("subject", "")
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class NoteDetailView(StudentOwnershipMixin, DetailView):
    """Display a full study note owned by the student."""

    model = StudyNote
    template_name = "resources/note_detail.html"
    context_object_name = "note"


class NoteCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a StudyNote."""

    model = StudyNote
    form_class = StudyNoteForm
    template_name = "resources/note_form.html"
    success_url = reverse_lazy("resources:notes")
    success_message = "Study note saved."


class NoteUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Edit a student-owned StudyNote."""

    model = StudyNote
    form_class = StudyNoteForm
    template_name = "resources/note_form.html"
    success_message = "Study note updated."

    def get_success_url(self):
        return reverse_lazy("resources:note_detail", kwargs={"pk": self.object.pk})


class NoteDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned StudyNote via POST."""

    def post(self, request, pk):
        note = get_object_or_404(StudyNote, pk=pk, student=request.user)
        note.delete()
        messages.success(request, "Study note deleted.")
        return redirect("resources:notes")


class NotePinToggleView(StudentOwnershipMixin, View):
    """Toggle pinned state of a student-owned StudyNote via POST."""

    def post(self, request, pk):
        note = get_object_or_404(StudyNote, pk=pk, student=request.user)
        note.is_pinned = not note.is_pinned
        note.save(update_fields=["is_pinned", "updated_at"])
        messages.info(request, "Note pinned." if note.is_pinned else "Note unpinned.")
        return redirect("resources:notes")


class ResourceListView(StudentOwnershipMixin, ListView):
    """List uploaded files and external links scoped to the student."""

    model = StudyResource
    template_name = "resources/resource_list.html"
    context_object_name = "resources"
    paginate_by = 12

    def get_queryset(self):
        qs = super().get_queryset().select_related("subject")
        subject_id = self.request.GET.get("subject", "")
        if subject_id.isdigit():
            qs = qs.filter(subject_id=int(subject_id))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subjects"] = Subject.objects.filter(student=self.request.user)
        context["selected_subject"] = self.request.GET.get("subject", "")
        return context


class ResourceCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a StudyResource (file upload or external URL)."""

    model = StudyResource
    form_class = StudyResourceForm
    template_name = "resources/resource_form.html"
    success_url = reverse_lazy("resources:files")
    success_message = "Resource added."


class ResourceDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned StudyResource via POST."""

    def post(self, request, pk):
        resource = get_object_or_404(StudyResource, pk=pk, student=request.user)
        if resource.file:
            resource.file.delete(save=False)
        resource.delete()
        messages.success(request, "Resource deleted.")
        return redirect("resources:files")
