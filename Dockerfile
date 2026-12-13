# StudyLight — FastAPI + SQLite. LibreOffice is installed so legacy .doc/.ppt
# uploads can be converted to .docx/.pptx before parsing.
FROM python:3.12-slim

# LibreOffice headless does the legacy .doc/.ppt conversion (see convert.py).
# --no-install-recommends keeps the image smaller; fonts-liberation avoids
# missing-glyph boxes in converted files.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libreoffice-writer libreoffice-impress \
        fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Database and uploads live here; mount a volume to persist them.
ENV STUDY_DB=/data/study.db \
    UPLOAD_DIR=/data/uploads \
    SOFFICE_PATH=soffice
VOLUME ["/data"]

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
