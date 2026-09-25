from django.contrib import admin
from core.models import (
    Document, DocumentPage, Chunk, Expert, Case, Knowledge,
    Interview, InterviewMessage, KnowledgeGap, DigitalThreadNode,
    SpecCategory, DeviationAlert, Feedback
)

@admin.register(SpecCategory)
class SpecCategoryAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'unit', 'created_at')
    search_fields = ('code', 'name', 'description')

@admin.register(DeviationAlert)
class DeviationAlertAdmin(admin.ModelAdmin):
    list_display = ('alert_code', 'param_name', 'category', 'severity', 'risk_score', 'is_resolved')
    list_filter = ('severity', 'is_resolved', 'category')
    search_fields = ('alert_code', 'param_name', 'title')

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('doc_code', 'title', 'doc_type', 'status', 'created_at')
    list_filter = ('doc_type', 'status')
    search_fields = ('doc_code', 'title')

@admin.register(Expert)
class ExpertAdmin(admin.ModelAdmin):
    list_display = ('expert_code', 'name', 'department', 'position', 'experience_years')
    search_fields = ('expert_code', 'name')

@admin.register(Knowledge)
class KnowledgeAdmin(admin.ModelAdmin):
    list_display = ('knowledge_code', 'title', 'category', 'knowledge_type', 'status', 'confidence', 'created_at')
    list_filter = ('status', 'category', 'knowledge_type')
    search_fields = ('knowledge_code', 'title', 'content')

@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ('case_code', 'title', 'machine', 'category', 'created_at')
    list_filter = ('machine', 'category')
    search_fields = ('case_code', 'title', 'symptom', 'solution')
