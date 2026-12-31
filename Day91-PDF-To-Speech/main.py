import argparse
import re
from pathlib import Path
from gtts import gTTS
from pypdf import PdfReader


def extract_text(pdf_path: Path, start_page: int = 1, end_page: int | None = None) -> str:
    reader = PdfReader(str(pdf_path))
    total_pages = len(reader.pages)

    start_idx = max(0, start_page - 1)
    end_idx = total_pages if end_page is None else min(total_pages, end_page)

    chunks: list[str] = []
    for i in range(start_idx, end_idx):
        text = reader.pages[i].extract_text() or ""
        # Normalize hyphenated line breaks and excessive whitespace for smoother speech
        text = re.sub(r"-\s*\n\s*", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            chunks.append(text)

    return "\n\n".join(chunks)


def pdf_to_speech(
    pdf_path: Path,
    output_mp3: Path,
    lang: str = "en",
    start_page: int = 1,
    end_page: int | None = None,
) -> None:
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    text = extract_text(pdf_path, start_page=start_page, end_page=end_page)
    if not text:
        raise ValueError("No extractable text found. If this is a scanned PDF, run OCR first.")

    tts = gTTS(text=text, lang=lang, slow=False)
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    tts.save(str(output_mp3))
    print(f"Saved audio to: {output_mp3}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a PDF file into an MP3 audiobook.")
    parser.add_argument("pdf", type=Path, help="Path to the input PDF file")
    parser.add_argument("-o", "--output", type=Path, default=Path("output.mp3"), help="Output MP3 path")
    parser.add_argument("--lang", default="en", help="Language code for gTTS (e.g., en, hi, mr)")
    parser.add_argument("--start", type=int, default=1, help="First page to read (1-indexed)")
    parser.add_argument("--end", type=int, default=None, help="Last page to read (inclusive)")
    args = parser.parse_args()

    pdf_to_speech(
        pdf_path=args.pdf,
        output_mp3=args.output,
        lang=args.lang,
        start_page=args.start,
        end_page=args.end,
    )


if __name__ == "__main__":
    main()