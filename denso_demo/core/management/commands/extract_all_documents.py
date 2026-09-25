import sys
import time

# Ensure safe UTF-8 output on Windows terminal
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from django.core.management.base import BaseCommand
from core.models import Document
from core.services import BatchDocumentExtractionService, QdrantVectorService


class Command(BaseCommand):
    help = "Tu dong trich xuat va dong bo toan bo kho tai lieu DENSO vao Qdrant Vector Database."

    def add_arguments(self, parser):
        parser.add_argument(
            '--mode',
            type=str,
            choices=['fast_sync', 'full'],
            default='fast_sync',
            help="Che do: 'fast_sync' (dong bo vector nhanh cho chunks) hoac 'full' (boc tach lai tu file goc)"
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help="Gioi han so luong tai lieu (vi du: --limit 10)"
        )
        parser.add_argument(
            '--doc-id',
            type=int,
            default=None,
            help="Chi xu ly tai lieu co ID cu the"
        )
        parser.add_argument(
            '--doc-code',
            type=str,
            default=None,
            help="Chi xu ly tai lieu co ma Code cu the (vi du: PA-DOC-001)"
        )

    def handle(self, *args, **options):
        mode = options['mode']
        limit = options['limit']
        doc_id = options['doc_id']
        doc_code = options['doc_code']

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS("DENSO FACTORY MIND - BATCH DOCUMENT EXTRACTION & QDRANT SYNC"))
        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(f"Mode: {mode.upper()}")

        doc_ids = None
        if doc_id:
            doc_ids = [doc_id]
        elif doc_code:
            d = Document.objects.filter(doc_code=doc_code).first()
            if not d:
                self.stdout.write(self.style.ERROR(f"Khong tim thay tai lieu {doc_code}!"))
                return
            doc_ids = [d.id]
        elif limit:
            doc_ids = list(Document.objects.all().order_by('id').values_list('id', flat=True)[:limit])

        start_time = time.time()

        def cli_progress(current, total, item):
            status = item.get('status')
            code = item.get('doc_code', '')
            title = str(item.get('title', ''))[:30]
            if status == 'SUCCESS':
                count = item.get('vectors_indexed', item.get('chunks_count', 0))
                neo_info = "Neo4j OK" if item.get('neo4j_synced') else (f"WARN: {item.get('neo4j_warning')}" if item.get('neo4j_warning') else "")
                self.stdout.write(self.style.SUCCESS(f" [{current}/{total}] [OK] {code} | {title:<30} | {count} chunks | {neo_info}"))
            elif status == 'SKIPPED':
                self.stdout.write(self.style.WARNING(f" [{current}/{total}] [SKIP] {code} | {title:<30} | Bo qua (0 chunks)"))
            else:
                err = str(item.get('error', 'Loi'))[:40]
                self.stdout.write(self.style.ERROR(f" [{current}/{total}] [FAIL] {code} | {title:<30} | {err}"))

        if mode == 'fast_sync':
            self.stdout.write(self.style.MIGRATE_HEADING("Dang quet chunks & sinh vector BAAI/bge-m3 nap vao Qdrant..."))
            results = BatchDocumentExtractionService.fast_sync_qdrant(doc_ids=doc_ids, progress_callback=cli_progress)
        else:
            self.stdout.write(self.style.MIGRATE_HEADING("Dang boc tach lai tu file goc qua Surya Layout & Bang bieu..."))
            results = BatchDocumentExtractionService.full_reextract_all(doc_ids=doc_ids, progress_callback=cli_progress)

        elapsed = time.time() - start_time

        self.stdout.write(self.style.SUCCESS("=" * 80))
        self.stdout.write(self.style.SUCCESS(f"[DONE] Hoan tat trong {elapsed:.2f} giay"))
        self.stdout.write(f"- Tong so tai lieu: {results.get('total_docs')}")
        self.stdout.write(self.style.SUCCESS(f"- Thanh cong: {results.get('processed_docs')}"))
        if results.get('failed_docs', 0) > 0:
            self.stdout.write(self.style.ERROR(f"- That bai: {results.get('failed_docs')}"))
        self.stdout.write(self.style.SUCCESS(f"- Tong diem vector trong Qdrant denso_chunks: {results.get('qdrant_collection_points')}"))
        self.stdout.write(self.style.SUCCESS("=" * 80))
