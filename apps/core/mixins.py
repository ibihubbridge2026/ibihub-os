from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Accès réservé aux comptes staff (plateforme interne)."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_active and user.is_staff
