import requests
import json

url = 'http://127.0.0.1:8000/api/documents/batch-process-item/'
for did in [4, 5, 6, 7, 8]:
    try:
        res = requests.post(url, json={'doc_id': did, 'mode': 'fast_sync'}, timeout=60)
        data = res.json()
        detail = data.get('detail', {})
        print(f"Doc {did}: success={data.get('success')} | chunks={detail.get('chunks_count')} | vectors={detail.get('vectors_indexed')} | msg={detail.get('message')} | err={detail.get('error')}")
    except Exception as e:
        print(f"Doc {did} request error: {e}")
