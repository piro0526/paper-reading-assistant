FROM mcr.microsoft.com/devcontainers/base:ubuntu-22.04

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        zsh \
    && rm -rf /var/lib/apt/lists/*

USER vscode
WORKDIR /workspaces

# vscode ユーザーの PATH に uv をインストール
RUN curl -fsSL https://astral.sh/uv/install.sh | sh

# UV path (vscodeユーザーのHOMEにインストールされる)
ENV PATH="/home/vscode/.local/bin:${PATH}"
