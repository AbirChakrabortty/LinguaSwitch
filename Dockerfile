FROM python:3.12-slim
ENV PORT=7860 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/home/app OMP_NUM_THREADS=1
RUN useradd -m -u 1000 app
WORKDIR /home/app
ADD https://codeload.github.com/AbirChakrabortty/LinguaSwitch/tar.gz/264a84d43d7acbd5e12fbf7691d023dc93fc376f /tmp/project.tar.gz
RUN tar -xzf /tmp/project.tar.gz --strip-components=1 && \
    echo "2739624bfe868d09f105e1b52b40a75c0b33900ff62300bcea7451e3a66badad  MANIFEST.sha256" | sha256sum -c - && \
    sha256sum -c MANIFEST.sha256 && chmod -R a+rX /home/app
RUN pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt
USER app
RUN python -m unittest test
EXPOSE 7860
CMD ["python", "server.py"]
