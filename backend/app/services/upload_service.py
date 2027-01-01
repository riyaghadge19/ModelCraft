import base64
import io
import logging
import os
import re
import subprocess
import tempfile

from zipfile import BadZipFile, ZipFile
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from docx import Document
import imageio_ffmpeg

from app.config import settings
from app.services.groq_client import create_groq_client

logger = logging.getLogger(__name__)

MAX_FILES = 5
MAX_IMAGES = 3
MAX_VIDEOS = 1

MAX_IMAGE_SIZE = 15 * 1024 * 1024
MAX_DOCUMENT_SIZE = 15 * 1024 * 1024
MAX_VIDEO_SIZE = 100 * 1024 * 1024

MAX_VIDEO_SECONDS = 120
MAX_PDF_PAGES = 30
MAX_DOCUMENT_CHARS = 80000

IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def extract_video_frames(data, filename):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    with tempfile.TemporaryDirectory() as temp_dir:
        input_path = os.path.join(temp_dir, "input_video")
        with open(input_path, "wb") as file:
            file.write(data)

        probe = subprocess.run(
            [ffmpeg, "-i", input_path],
            capture_output=True,
            text=True,
            timeout=30
        )

        output = probe.stderr or ""
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", output)

        if not match:
            raise ValueError(
                f"{filename} is not a supported or readable video."
            )

        duration = (
            int(match.group(1)) * 3600
            + int(match.group(2)) * 60
            + float(match.group(3))
        )

        if duration <= 0 or duration > MAX_VIDEO_SECONDS:
            raise ValueError(
                f"{filename} must be a video no longer than 2 minutes."
            )

        timestamps = sorted(set([
            min(1.0, duration / 4),
            duration / 2,
            max(0.0, duration - 1)
        ]))

        frames = []

        for timestamp in timestamps:
            result = subprocess.run(
                [
                    ffmpeg, "-y",
                    "-ss", str(timestamp),
                    "-i", input_path,
                    "-frames:v", "1",
                    "-vf", "scale=1280:-2",
                    "-f", "image2pipe",
                    "-vcodec", "mjpeg",
                    "pipe:1"
                ],
                capture_output=True,
                timeout=30
            )

            if result.returncode != 0 or not result.stdout:
                continue

            try:
                with Image.open(io.BytesIO(result.stdout)) as image:
                    image.verify()

                with Image.open(io.BytesIO(result.stdout)) as image:
                    image = image.convert("RGB")
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=85)

                encoded = base64.b64encode(
                    buffer.getvalue()
                ).decode("ascii")

                frames.append({
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/jpeg;base64," + encoded
                    }
                })

            except (OSError, UnidentifiedImageError):
                continue

        if not frames:
            raise ValueError(
                f"Could not extract readable frames from {filename}."
            )

        return frames, round(duration, 2)


def extract_docx(data, filename):
    try:
        document = Document(io.BytesIO(data))

        sections = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                sections.append(text)

        for table_number, table in enumerate(document.tables, start=1):
            sections.append(f"Table {table_number}:")
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                sections.append(" | ".join(cells))

        extracted = "\n".join(sections).strip()

        if not extracted:
            extracted = "No readable text was found in this document."

        return f"Word document: {filename}\n{extracted[:MAX_DOCUMENT_CHARS]}"

    except (BadZipFile, KeyError, ValueError, Exception) as exc:
        logger.exception("DOCX extraction failed: %s", filename)
        raise ValueError(
            f"Unable to read Word document: {filename}"
        ) from exc




def is_docx(data):
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            return "word/document.xml" in archive.namelist()
    except (BadZipFile, OSError, ValueError):
        return False


def is_supported_video(data):
    if len(data) < 12 or data[4:8] != b"ftyp":
        return False

    supported_brands = {
        b"isom", b"iso2", b"mp41", b"mp42",
        b"avc1", b"qt  ", b"M4V "
    }
    return data[8:12] in supported_brands

def process_uploads(files, user_message=""):
    if not files:
        raise ValueError("Attach at least one file.")

    if len(files) > MAX_FILES:
        raise ValueError("You can upload a maximum of 5 files.")

    image_parts = []
    pdf_parts = []
    docx_parts = []
    video_parts = []
    attachment_names = []

    image_count = 0
    pdf_count = 0
    docx_count = 0
    video_count = 0
    video_durations = []

    for filename, content_type, data in files:
        name = filename or "unnamed_file"
        attachment_names.append(name)

        if not data:
            raise ValueError(f"{name} is empty.")

        if data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff") or data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            if len(data) > MAX_IMAGE_SIZE:
                raise ValueError(f"{name} exceeds the 15 MB image limit.")

            try:
                with Image.open(io.BytesIO(data)) as image:
                    image.verify()

                with Image.open(io.BytesIO(data)) as image:
                    if image.format not in IMAGE_FORMATS:
                        raise ValueError(
                            f"{name} uses an unsupported image format."
                        )

                    image = image.convert("RGB")
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=90)

                encoded = base64.b64encode(
                    buffer.getvalue()
                ).decode("ascii")

                image_parts.append({
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/jpeg;base64," + encoded
                    }
                })
                image_count += 1

            except (UnidentifiedImageError, OSError) as exc:
                raise ValueError(
                    f"{name} is not a valid supported image."
                ) from exc

        elif data.startswith(b"%PDF-"):
            if len(data) > MAX_DOCUMENT_SIZE:
                raise ValueError(f"{name} exceeds the 15 MB document limit.")

            try:
                reader = PdfReader(io.BytesIO(data))

                if reader.is_encrypted:
                    raise ValueError(
                        f"{name} is password-protected."
                    )

                if len(reader.pages) > MAX_PDF_PAGES:
                    raise ValueError(
                        f"{name} exceeds the 30-page PDF limit."
                    )

                extracted = []

                for page_number, page in enumerate(reader.pages, start=1):
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        extracted.append(
                            f"Page {page_number}:\n{page_text}"
                        )

                pdf_text = "\n\n".join(extracted).strip()

                if not pdf_text:
                    pdf_text = (
                        "No selectable text was found. "
                        "Scanned PDF OCR is not currently supported."
                    )

                pdf_parts.append(
                    f"PDF attachment: {name}\n{pdf_text[:MAX_DOCUMENT_CHARS]}"
                )
                pdf_count += 1

            except ValueError:
                raise
            except Exception as exc:
                logger.exception("PDF extraction failed: %s", name)
                raise ValueError(
                    f"Unable to read PDF: {name}"
                ) from exc

        elif is_docx(data):
            if len(data) > MAX_DOCUMENT_SIZE:
                raise ValueError(f"{name} exceeds the 15 MB document limit.")

            docx_parts.append(extract_docx(data, name))
            docx_count += 1

        elif is_supported_video(data):
            if len(data) > MAX_VIDEO_SIZE:
                raise ValueError(f"{name} exceeds the 100 MB video limit.")

            video_parts_for_file, duration = extract_video_frames(data, name)
            video_parts.extend(video_parts_for_file)
            video_durations.append(duration)
            video_count += 1

        else:
            raise ValueError(
                f"Unsupported or unrecognized file: {name}. "
                "Supported formats: JPG, JPEG, PNG, WEBP, MP4, MOV, DOCX and PDF."
            )

    if image_count > MAX_IMAGES:
        raise ValueError("A maximum of 3 images can be analyzed per request.")

    if video_count > MAX_VIDEOS:
        raise ValueError("Only one video can be analyzed per request.")

    vision_parts = image_parts + video_parts
    image_analysis = ""

    if vision_parts:
        client = create_groq_client()

        prompt = (
            "Analyze the supplied images and video frames carefully. "
            "Describe visible content, readable text, important details "
            "and uncertainty. Do not invent information. "
            "For video frames, explain the visible sequence and changes "
            "between frames. The frames are samples, not continuous footage. "
            "Do not infer audio or events that are not visible.\n\n"
            "User's request:\n" + (user_message or "Describe the attachments.")
        )

        content = [{"type": "text", "text": prompt}] + vision_parts

        response = client.chat.completions.create(
            model=settings.vision_model,
            messages=[{"role": "user", "content": content}],
            max_completion_tokens=1600
        )

        image_analysis = response.choices[0].message.content or ""

        if not image_analysis.strip():
            raise RuntimeError("Vision model returned an empty response.")

    context_parts = []

    if image_analysis:
        context_parts.append(
            "AI visual analysis (interpretation, not verified fact):\n"
            + image_analysis
        )

    context_parts.extend(pdf_parts)
    context_parts.extend(docx_parts)

    return {
        "attachment_names": attachment_names,
        "attachment_context": "\n\n".join(context_parts),
        "image_count": image_count,
        "pdf_count": pdf_count,
        "docx_count": docx_count,
        "video_count": video_count,
        "video_durations": video_durations
    }
