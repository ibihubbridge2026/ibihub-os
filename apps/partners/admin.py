from django.contrib import admin

from .models import Partner, PartnerInteraction


class PartnerInteractionInline(admin.TabularInline):
    model = PartnerInteraction
    extra = 0
    readonly_fields = ('created_at', 'created_by')


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'country', 'email', 'phone', 'created_at')
    search_fields = ('name', 'legal_name', 'email')
    inlines = [PartnerInteractionInline]


@admin.register(PartnerInteraction)
class PartnerInteractionAdmin(admin.ModelAdmin):
    list_display = ('partner', 'occurred_at', 'channel', 'summary')
    list_filter = ('channel',)
