import math
from typing import List, Tuple, Dict, Any

class BoundingBoxCalculator:
    """
    Thuật toán tính toán và ánh xạ Bounding Box từ Patch Tokens kích hoạt (SigLIP Grid 32x32)
    sang hệ tọa độ thực tế của hình ảnh/PDF Resolution (DPI 300).
    """

    @staticmethod
    def calculate_bbox(selected_patch_indices: List[int], img_w: int, img_h: int, grid_size: Tuple[int, int] = (32, 32)) -> List[int]:
        """
        Chuyển đổi danh sách patch index [0..1023] thành bounding box [x_min, y_min, x_max, y_max].
        """
        if not selected_patch_indices:
            # Mặc định vùng trung tâm nếu không có patch cụ thể
            return [int(img_w * 0.1), int(img_h * 0.1), int(img_w * 0.9), int(img_h * 0.4)]

        grid_w, grid_h = grid_size
        patch_w = img_w / grid_w
        patch_h = img_h / grid_h

        cols = [idx % grid_w for idx in selected_patch_indices]
        rows = [idx // grid_w for idx in selected_patch_indices]

        min_col, max_col = max(0, min(cols)), min(grid_w - 1, max(cols))
        min_row, max_row = max(0, min(rows)), min(grid_h - 1, max(rows))

        x_min = int(min_col * patch_w)
        y_min = int(min_row * patch_h)
        x_max = int((max_col + 1) * patch_w)
        y_max = int((max_row + 1) * patch_h)

        # Padding nhẹ 5% để bao quát ngữ cảnh
        pad_x = int((x_max - x_min) * 0.05)
        pad_y = int((y_max - y_min) * 0.05)

        x_min = max(0, x_min - pad_x)
        y_min = max(0, y_min - pad_y)
        x_max = min(img_w, x_max + pad_x)
        y_max = min(img_h, y_max + pad_y)

        return [x_min, y_min, x_max, y_max]

    @staticmethod
    def normalize_bbox(bbox: List[int], img_w: int, img_h: int) -> List[float]:
        """
        Chuẩn hóa Bounding Box về tỉ lệ [0.0, 1.0] để render Responsive trên mọi kích thước màn hình.
        """
        x_min, y_min, x_max, y_max = bbox
        return [
            round(x_min / max(1, img_w), 4),
            round(y_min / max(1, img_h), 4),
            round(x_max / max(1, img_w), 4),
            round(y_max / max(1, img_h), 4)
        ]

    @staticmethod
    def calculate_patch_heatmap(query_embedding, patch_embeddings, top_k_patches: int = 12) -> List[int]:
        """
        Tính toán các Patch có điểm Cosine Similarity cao nhất với Query Vector.
        """
        import numpy as np
        if len(patch_embeddings) == 0:
            return []
        
        q = np.array(query_embedding)
        patches = np.array(patch_embeddings)
        
        # Cosine similarity
        q_norm = np.linalg.norm(q) + 1e-8
        p_norms = np.linalg.norm(patches, axis=1) + 1e-8
        sims = np.dot(patches, q) / (p_norms * q_norm)
        
        top_indices = np.argsort(sims)[::-1][:top_k_patches]
        return [int(idx) for idx in top_indices]
