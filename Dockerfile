FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    vim \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "notebooklm-py[headless]" img2pdf pypdf pyyaml

ENV EDITOR=vim
ENV VISUAL=vim
ENV NOTEBOOKLM_HOME=/root/.notebooklm

WORKDIR /workspace

CMD ["bash"]
