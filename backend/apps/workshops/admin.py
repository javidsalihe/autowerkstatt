from django.contrib import admin

from .models import (
    Closure,
    OpeningHours,
    Service,
    ServiceTranslation,
    Workshop,
    WorkshopMember,
)


class ServiceTranslationInline(admin.TabularInline):
    model = ServiceTranslation
    extra = 2


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "is_active")
    search_fields = ("name", "city")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(WorkshopMember)
class WorkshopMemberAdmin(admin.ModelAdmin):
    list_display = ("user", "workshop", "is_active")
    list_filter = ("workshop", "is_active")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("get_name", "workshop", "duration_minutes", "is_active")
    list_filter = ("workshop", "is_active")
    inlines = [ServiceTranslationInline]

    @admin.display(description="Name")
    def get_name(self, obj):
        translation = obj.translations.first()
        return translation.name if translation else f"Service #{obj.pk}"


@admin.register(OpeningHours)
class OpeningHoursAdmin(admin.ModelAdmin):
    list_display = ("workshop", "weekday", "opens_at", "closes_at")
    list_filter = ("workshop", "weekday")


@admin.register(Closure)
class ClosureAdmin(admin.ModelAdmin):
    list_display = ("workshop", "date", "reason")
    list_filter = ("workshop",)
