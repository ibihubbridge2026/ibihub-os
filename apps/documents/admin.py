from django.contrib import admin

from .models import CompanyConfig, Document, LineItem


class LineItemInline(admin.TabularInline):
    model = LineItem
    extra = 0


@admin.register(CompanyConfig)
class CompanyConfigAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        if self.model.objects.exists():
            return False
        return super().has_add_permission(request)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('number', 'kind', 'partner', 'status', 'issue_date', 'created_at')
    list_filter = ('kind', 'status', 'issue_date')
    search_fields = ('number', 'partner__name')
    inlines = [LineItemInline]
    autocomplete_fields = ('partner', 'created_by')


@admin.register(LineItem)
class LineItemAdmin(admin.ModelAdmin):
    list_display = ('document', 'designation', 'quantity', 'unit_price')
