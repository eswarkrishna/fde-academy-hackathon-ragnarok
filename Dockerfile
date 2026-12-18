# Packs the assistant and LaneSure's data into one container for Google Cloud Run or any container host.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt
# Fetch the small embedding model while building, so that a cold start does not download it.
ENV FASTEMBED_CACHE_PATH=/srv/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"
COPY . .
# Read and embed the documents now, so that a small free host starts in seconds. Changed files are read again at start-up.
RUN python app/warm.py
# Set your keys as secrets or environment variables on your host, never in this file.
ENV LLM_CHAIN="https://generativelanguage.googleapis.com/v1beta/openai/|gemini-3.5-flash-lite|GEMINI_API_KEY,https://generativelanguage.googleapis.com/v1beta/openai/|gemini-3.1-flash-lite|GEMINI_API_KEY,https://api.groq.com/openai/v1|openai/gpt-oss-120b|GROQ_API_KEY,https://api.groq.com/openai/v1|qwen/qwen3.8-27b|GROQ_API_KEY,https://api.groq.com/openai/v1|openai/gpt-oss-20b|GROQ_API_KEY,https://openrouter.ai/api/v1|google/gemma-4-31b-it:free|OPENROUTER_API_KEY"
CMD ["python", "app/app.py"]
