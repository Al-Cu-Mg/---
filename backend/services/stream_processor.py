"""Stream processing service — YouTube and other URLs via yt-dlp + ffmpeg."""
import os
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')

import base64
import cv2
import subprocess
import tempfile
from typing import Dict, Optional, Tuple
from ..models.yolo_detector import YOLODetector
from ..models.yolo_segmenter import YOLOSegmenter


def get_stream_url(url: str) -> str:
    """
    Get direct video/stream URL from YouTube or other supported site using yt-dlp.
    Falls back to original URL if yt-dlp is not available.
    """
    url = (url or "").strip()
    if not url:
        raise ValueError("URL is empty")
    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "-g",
                "--no-check-certificate",
                "--no-warnings",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return url


def is_hls_or_unopenable(direct_url: str, duration_seconds: int) -> Tuple[bool, Optional[str]]:
    """
    Check if URL is HLS (m3u8) or if OpenCV cannot open it.
    Returns (use_ffmpeg, temp_file_path).
    If use_ffmpeg is True, temp_file_path is path to downloaded segment (or None if ffmpeg failed).
    """
    direct_url_lower = direct_url.lower()
    if "m3u8" in direct_url_lower or "googlevideo.com" in direct_url_lower or "manifest" in direct_url_lower:
        # HLS or DASH manifest — OpenCV won't open this; use ffmpeg
        try:
            fd, path = tempfile.mkstemp(suffix=".mp4")
            os.close(fd)
            t = max(10, min(300, duration_seconds or 60))
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel", "error",
                    "-i", direct_url,
                    "-t", str(t),
                    "-c", "copy",
                    "-f", "mp4",
                    path,
                ],
                capture_output=True,
                text=True,
                timeout=t + 60,
            )
            if proc.returncode == 0 and os.path.isfile(path):
                return (True, path)
            if os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            raise ValueError(
                "Для YouTube/HLS-стримов нужен ffmpeg. Установите: brew install ffmpeg (Mac) или apt install ffmpeg (Linux)."
            ) from e
        raise ValueError(
            "Не удалось скачать фрагмент стрима. Проверьте ссылку и наличие ffmpeg."
        )

    # Try OpenCV first
    cap = cv2.VideoCapture(direct_url)
    if cap.isOpened():
        cap.release()
        return (False, None)
    cap.release()
    # OpenCV failed — try ffmpeg as fallback
    try:
        fd, path = tempfile.mkstemp(suffix=".mp4")
        os.close(fd)
        t = max(10, min(300, duration_seconds or 60))
        proc = subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", direct_url, "-t", str(t), "-c", "copy", "-f", "mp4", path,
            ],
            capture_output=True,
            text=True,
            timeout=t + 60,
        )
        if proc.returncode == 0 and os.path.isfile(path):
            return (True, path)
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass
    except FileNotFoundError:
        pass
    return (False, None)


class StreamProcessor:
    """Process video stream from URL (YouTube, etc.)."""

    def __init__(self, frame_skip: int = 5, enable_segmentation: bool = False):
        self.detector = YOLODetector()
        self.segmenter = YOLOSegmenter() if enable_segmentation else None
        self.frame_skip = frame_skip
        self.enable_segmentation = enable_segmentation

    def process_stream(
        self,
        url: str,
        duration_seconds: Optional[int] = None,
        max_frames: Optional[int] = None,
        enable_segmentation: Optional[bool] = None,
    ) -> Dict:
        """
        Process stream from URL: get direct URL via yt-dlp; for HLS use ffmpeg to
        save a segment to temp file, then process with OpenCV.
        """
        url = (url or "").strip()
        if not url:
            raise ValueError("URL is empty")

        direct_url = get_stream_url(url)
        use_segmentation = (
            enable_segmentation
            if enable_segmentation is not None
            else self.enable_segmentation
        )

        use_ffmpeg_file = False
        temp_path: Optional[str] = None

        try:
            use_ffmpeg_file, temp_path = is_hls_or_unopenable(
                direct_url, duration_seconds or 60
            )
        except ValueError:
            raise

        if use_ffmpeg_file and temp_path:
            source = temp_path
        else:
            source = direct_url

        try:
            cap = cv2.VideoCapture(source)
            if not cap.isOpened():
                raise ValueError(
                    "Не удалось открыть поток. Для YouTube/стримов установите yt-dlp и ffmpeg."
                )

            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

            frame_results = []
            frame_highlights = []  # кадры с судами: скрин + метаданные
            max_highlights = 25
            total_ships = 0
            frame_number = 0
            processed_frames = 0
            max_frame_number = None
            if duration_seconds is not None and duration_seconds > 0:
                max_frame_number = int(duration_seconds * fps)
            if max_frames is not None and max_frames > 0:
                if max_frame_number is None:
                    max_frame_number = max_frames * self.frame_skip
                else:
                    max_frame_number = min(max_frame_number, max_frames * self.frame_skip)

            last_annotated_frame = None
            last_detections = []

            def format_time(sec: float) -> str:
                m = int(sec // 60)
                s = int(sec % 60)
                return f"{m}:{s:02d}"

            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                if max_frame_number is not None and frame_number >= max_frame_number:
                    break

                if frame_number % self.frame_skip == 0:
                    if use_segmentation and self.segmenter:
                        results = self.segmenter.segment(frame)
                        last_annotated_frame = self.segmenter.draw_segmentation(
                            frame, results["detections"]
                        )
                    else:
                        results = self.detector.detect(frame)
                        last_annotated_frame = self.detector.draw_detections(
                            frame, results["detections"]
                        )
                    last_detections = results["detections"]

                    ts = frame_number / fps
                    frame_results.append({
                        "frame_number": frame_number,
                        "timestamp": ts,
                        "ship_count": results["ship_count"],
                        "detections": results["detections"],
                        "avg_confidence": results["avg_confidence"],
                    })
                    total_ships += results["ship_count"]
                    processed_frames += 1

                    # сохраняем кадры, где есть суда, для отчёта и галереи
                    if results["ship_count"] > 0 and len(frame_highlights) < max_highlights:
                        _, buf = cv2.imencode(".jpg", last_annotated_frame)
                        frame_highlights.append({
                            "frame_number": frame_number,
                            "timestamp_sec": round(ts, 2),
                            "time_formatted": format_time(ts),
                            "ship_count": results["ship_count"],
                            "image_bytes": buf.tobytes(),
                            "detections": results["detections"],
                        })

                frame_number += 1

            cap.release()

            avg_confidence = 0.0
            all_conf = []
            for fr in frame_results:
                for d in fr.get("detections", []):
                    all_conf.append(d.get("confidence", 0))
            if all_conf:
                avg_confidence = sum(all_conf) / len(all_conf)

            last_frame_b64 = None
            if last_annotated_frame is not None:
                _, buf = cv2.imencode(".jpg", last_annotated_frame)
                last_frame_b64 = buf.tobytes()

            # в ответе — base64 для галереи (image_bytes не сериализуем в JSON)
            highlights_for_response = []
            for h in frame_highlights:
                img_b64 = base64.b64encode(h["image_bytes"]).decode("utf-8")
                highlights_for_response.append({
                    "frame_number": h["frame_number"],
                    "timestamp_sec": h["timestamp_sec"],
                    "time_formatted": h["time_formatted"],
                    "ship_count": h["ship_count"],
                    "image_base64": img_b64,
                    "detections": h["detections"],
                })

            return {
                "url": url,
                "video_info": {
                    "fps": fps,
                    "resolution": {"width": width, "height": height},
                    "total_frames_read": frame_number,
                    "processed_frames": processed_frames,
                },
                "statistics": {
                    "total_ships_detected": total_ships,
                    "avg_confidence": round(avg_confidence, 4),
                    "max_ships_in_frame": (
                        max(fr["ship_count"] for fr in frame_results)
                        if frame_results
                        else 0
                    ),
                },
                "frame_results": frame_results,
                "frame_highlights": highlights_for_response,
                "frame_highlights_raw": frame_highlights,  # с image_bytes для сохранения на диск
                "last_annotated_frame": last_frame_b64,
                "last_detections": last_detections,
            }
        finally:
            if temp_path and os.path.isfile(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
