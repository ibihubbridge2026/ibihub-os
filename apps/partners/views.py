from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from apps.core.mixins import StaffRequiredMixin

from .forms import PartnerForm
from .models import Partner


class PartnerListView(StaffRequiredMixin, ListView):
    model = Partner
    template_name = 'ibihub/partners/partner_list.html'
    context_object_name = 'partners'
    paginate_by = 15


class PartnerCreateView(StaffRequiredMixin, CreateView):
    model = Partner
    form_class = PartnerForm
    template_name = 'ibihub/partners/partner_form.html'
    success_url = reverse_lazy('partners:list')

    def form_valid(self, form):
        messages.success(self.request, 'Partenaire enregistré.')
        return super().form_valid(form)


class PartnerUpdateView(StaffRequiredMixin, UpdateView):
    model = Partner
    form_class = PartnerForm
    template_name = 'ibihub/partners/partner_form.html'
    success_url = reverse_lazy('partners:list')

    def form_valid(self, form):
        messages.success(self.request, 'Partenaire mis à jour.')
        return super().form_valid(form)
