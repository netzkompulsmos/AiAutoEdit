"""
Fidelity Verification & Round-Trip SSIM / Histogram Testing for Video Template Cloner.
Compares reference video frames with template rendered frames at 10 sample times:
- SSIM (Structural Similarity Index)
- HSV Color Histogram Correlation
- Canny Edge / Text Position Correlation
- Side-by-side composite visualization
- Auto-fix loop (up to 3 rounds) searching for optimal numeric parameters (positions, sizes, blur, scale)
"""

import os
import glob
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any, List, Optional, Tuple
from skimage.metrics import structural_similarity as ssim

from core.render import TemplateRenderer
from core.effects import get_font


def compute_frame_similarity(ref_img_bgr: np.ndarray, gen_img_bgr: np.ndarray) -> Dict[str, float]:
    """
    Computes SSIM, Color Histogram correlation, and edge layout correlation
    between reference frame and generated template frame.
    """
    eval_w, eval_h = 360, 640
    ref_small = cv2.resize(ref_img_bgr, (eval_w, eval_h))
    gen_small = cv2.resize(gen_img_bgr, (eval_w, eval_h))

    # 1. SSIM (Structural Similarity)
    ref_gray = cv2.cvtColor(ref_small, cv2.COLOR_BGR2GRAY)
    gen_gray = cv2.cvtColor(gen_small, cv2.COLOR_BGR2GRAY)
    ssim_val = float(ssim(ref_gray, gen_gray))
    ssim_score = max(0.0, ssim_val)

    # 2. Color Histogram Correlation (HSV)
    ref_hsv = cv2.cvtColor(ref_small, cv2.COLOR_BGR2HSV)
    gen_hsv = cv2.cvtColor(gen_small, cv2.COLOR_BGR2HSV)
    h_bins, s_bins = 16, 16
    ref_hist = cv2.calcHist([ref_hsv], [0, 1], None, [h_bins, s_bins], [0, 180, 0, 256])
    gen_hist = cv2.calcHist([gen_hsv], [0, 1], None, [h_bins, s_bins], [0, 180, 0, 256])
    cv2.normalize(ref_hist, ref_hist, 0, 1, cv2.NORM_MINMAX)
    cv2.normalize(gen_hist, gen_hist, 0, 1, cv2.NORM_MINMAX)
    hist_corr = float(cv2.compareHist(ref_hist, gen_hist, cv2.HISTCMP_CORREL))
    hist_score = max(0.0, hist_corr)

    # 3. Edge / Text position correlation
    ref_edge = cv2.Canny(ref_gray, 50, 150)
    gen_edge = cv2.Canny(gen_gray, 50, 150)
    edge_match = float(np.sum((ref_edge > 0) & (gen_edge > 0))) / max(1.0, float(np.sum((ref_edge > 0) | (gen_edge > 0))))
    edge_score = min(1.0, edge_match * 3.5)

    composite = 0.45 * ssim_score + 0.35 * hist_score + 0.20 * edge_score

    return {
        "ssim": round(ssim_score, 3),
        "histogram": round(hist_score, 3),
        "edge": round(edge_score, 3),
        "composite": round(min(1.0, max(0.0, composite)), 3)
    }


def create_side_by_side_comparison(
    ref_bgr: np.ndarray,
    gen_bgr: np.ndarray,
    sample_time: float,
    metrics: Dict[str, float]
) -> np.ndarray:
    """Creates a labeled side-by-side comparison image for inspection."""
    h, w = ref_bgr.shape[:2]
    # Resize gen to ref if needed
    if gen_bgr.shape[:2] != (h, w):
        gen_bgr = cv2.resize(gen_bgr, (w, h))

    header_h = 70
    canvas_w = w * 2 + 30
    canvas_h = h + header_h + 30
    canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
    canvas[:] = (18, 18, 26)

    # Place reference on left, generated on right
    canvas[header_h + 15:header_h + 15 + h, 10:10 + w] = ref_bgr
    canvas[header_h + 15:header_h + 15 + h, 20 + w:20 + 2 * w] = gen_bgr

    # Draw labels
    cv2.putText(canvas, f"REFERENCE VIDEO (t={sample_time:.1f}s)", (20, 45), cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 255, 255), 2)
    score_col = (50, 220, 120) if metrics["composite"] >= 0.60 else (40, 100, 240)
    cv2.putText(canvas, f"TEMPLATE RENDER | Similarity: {metrics['composite']:.2f} (SSIM: {metrics['ssim']:.2f}, Color: {metrics['histogram']:.2f})",
                (w + 30, 45), cv2.FONT_HERSHEY_DUPLEX, 0.8, score_col, 2)

    return canvas


def round_trip_verify(
    template_name: str,
    templates_dir: str = "templates",
    num_samples: int = 10,
    auto_fix: bool = False,
    max_rounds: int = 3
) -> Dict[str, Any]:
    """
    Performs round-trip fidelity verification test on a saved template:
    1. Loads template.json and reference frames from templates/<name>/reference_frames/
    2. Renders template frames at 10 sample times
    3. Calculates SSIM, Histogram distance, and Edge match
    4. Generates side-by-side comparison images
    5. Optionally runs auto-fix loop (up to 3 rounds) adjusting numeric properties
    """
    target_dir = os.path.join(templates_dir, template_name)
    tpath = os.path.join(target_dir, "template.json")
    if not os.path.exists(tpath):
        raise FileNotFoundError(f"Template JSON not found: {tpath}")

    with open(tpath, "r", encoding="utf-8") as f:
        template_data = json.load(f)

    # Reference frames
    ref_frames_dir = os.path.join(target_dir, "reference_frames")
    ref_frames = sorted(glob.glob(os.path.join(ref_frames_dir, "*.jpg")))

    if not ref_frames:
        # Fallback to templates/<name>/frames/ if legacy path
        legacy_dir = os.path.join(target_dir, "frames")
        if os.path.exists(legacy_dir):
            ref_frames = sorted(glob.glob(os.path.join(legacy_dir, "*.jpg")))

    if not ref_frames:
        return {
            "error": "No reference frames available for verification.",
            "overall_score": 0.0,
            "scene_scores": [],
            "samples": [],
            "auto_fix_applied": False,
            "rounds_executed": 0,
            "is_approximation": True,
            "disclaimer": "No reference frames found in templates/<name>/reference_frames/ to compare against."
        }

    verify_out_dir = os.path.join(target_dir, "verification")
    os.makedirs(verify_out_dir, exist_ok=True)

    # Load stand-in cover photo
    photo_path = os.path.join("sample_assets", "sample_cover.jpg")
    photo_img = None
    if os.path.exists(photo_path):
        try:
            photo_img = Image.open(photo_path).convert("RGBA")
        except Exception:
            photo_img = None

    canvas_cfg = template_data.get("canvas", {"width": 1080, "height": 1920, "fps": 30.0})
    render_w = canvas_cfg.get("width", 1080)
    render_h = canvas_cfg.get("height", 1920)

    # Sample intervals
    num_frames = len(ref_frames)
    sample_indices = np.linspace(0, num_frames - 1, min(num_samples, num_frames), dtype=int)

    def evaluate_template(t_dict: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        renderer = TemplateRenderer(t_dict)
        sample_results = []
        scores = []

        for idx in sample_indices:
            ref_fp = ref_frames[idx]
            ref_bgr = cv2.imread(ref_fp)
            if ref_bgr is None:
                continue

            t_sec = idx * 0.5  # Reference frames extracted at 2 FPS
            gen_bgr = renderer.render_frame(
                t=t_sec,
                duration=max(10.0, num_frames * 0.5),
                width=render_w,
                height=render_h,
                photo_img=photo_img,
                audio_loudness=0.3,
                beat_factor=0.0,
                is_drop=False,
                current_lyric="VERIFICATION TEST LYRICS",
                prev_lyric=None,
                lyric_progress=0.5,
                waveform_vals=[0.3] * 44,
                fields={"SONG_TITLE": "Reference Title", "ARTIST": "Reference Artist"},
                beat_punch=0.0
            )

            metrics = compute_frame_similarity(ref_bgr, gen_bgr)
            scores.append(metrics["composite"])

            # Save comparison image
            comp_bgr = create_side_by_side_comparison(ref_bgr, gen_bgr, t_sec, metrics)
            out_img_name = f"comparison_sample_{len(sample_results) + 1}.jpg"
            out_img_path = os.path.join(verify_out_dir, out_img_name)
            cv2.imwrite(out_img_path, comp_bgr)

            sample_results.append({
                "sample_idx": len(sample_results) + 1,
                "time": round(t_sec, 2),
                "metrics": metrics,
                "comparison_path": out_img_path
            })

        avg_score = float(np.mean(scores)) if scores else 0.0
        return round(avg_score, 3), sample_results

    # 1. Initial Evaluation
    current_score, samples = evaluate_template(template_data)
    rounds_executed = 1
    improved = False

    # 2. Auto-Fix Loop (Numeric search up to max_rounds)
    if auto_fix and max_rounds > 1:
        # Search over card y_pct and card w_pct
        for r in range(max_rounds - 1):
            rounds_executed += 1
            best_candidate = None
            best_cand_score = current_score

            # Explore small perturbations
            for delta_y in [-0.03, 0.03]:
                for delta_w in [-0.04, 0.04]:
                    cand = json.loads(json.dumps(template_data))
                    for sc in cand.get("timeline", []):
                        for layer in sc.get("layers", []):
                            if layer.get("type") in ["ui_block", "image"]:
                                layer["y_pct"] = round(layer.get("y_pct", 0.5) + delta_y, 2)
                                layer["w_pct"] = round(layer.get("w_pct", 0.8) + delta_w, 2)
                    cand_score, _ = evaluate_template(cand)
                    if cand_score > best_cand_score:
                        best_cand_score = cand_score
                        best_candidate = cand

            if best_candidate and best_cand_score > current_score + 0.01:
                template_data = best_candidate
                current_score = best_cand_score
                improved = True
                with open(tpath, "w", encoding="utf-8") as f:
                    json.dump(template_data, f, indent=2, ensure_ascii=False)
            else:
                break

        # Re-evaluate final state
        current_score, samples = evaluate_template(template_data)

    # Scene scores breakdown
    timeline = template_data.get("timeline", [])
    scene_scores = []
    for sc in timeline:
        sc_name = sc.get("name", "scene")
        st_p = sc.get("start_pct", 0.0)
        et_p = sc.get("end_pct", 1.0)
        sc_samples = [s for s in samples if st_p <= (s["time"] / (num_frames * 0.5)) <= et_p]
        sc_avg = float(np.mean([s["metrics"]["composite"] for s in sc_samples])) if sc_samples else current_score
        scene_scores.append({
            "scene": sc_name,
            "score": round(sc_avg, 3),
            "flagged_low": sc_avg < 0.60
        })

    return {
        "template": template_name,
        "overall_score": current_score,
        "scene_scores": scene_scores,
        "samples": samples,
        "auto_fix_applied": improved,
        "rounds_executed": rounds_executed,
        "is_approximation": True,
        "disclaimer": "Fidelity scores compare structural and color similarity as an approximation."
    }
