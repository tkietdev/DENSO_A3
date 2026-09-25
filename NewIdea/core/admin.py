from django.contrib import admin
from .models import ShopfloorInquiry, InquiryMessage

@admin.register(ShopfloorInquiry)
class ShopfloorInquiryAdmin(admin.ModelAdmin):
    list_display = ('ticket_code', 'machine', 'operator_name', 'assigned_expert', 'status', 'neo4j_synced', 'created_at')
    list_filter = ('status', 'neo4j_synced', 'machine')
    search_fields = ('ticket_code', 'question', 'expert_answer', 'operator_name')

@admin.register(InquiryMessage)
class InquiryMessageAdmin(admin.ModelAdmin):
    list_display = ('inquiry', 'sender_role', 'sender_name', 'created_at')
    list_filter = ('sender_role',)
