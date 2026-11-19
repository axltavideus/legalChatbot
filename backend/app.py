"""Hugging Face Spaces entry point for LexIndo Backend API.
Mounts FastAPI application to Gradio for 100% free hosting without credit card.
"""
import os
import sys

# Ensure current directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gradio as gr
from main import app as fastapi_app

# Interactive Status & Playground UI for Hugging Face Space landing page
with gr.Blocks(title="LexIndo API Server") as demo:
    gr.Markdown("# ⚖️ LexIndo Backend API")
    gr.Markdown(
        "**Asisten Riset Hukum Indonesia berbasis RAG**<br><br>"
        "🚀 **Server Status:** Online & Siap Melayani Panggilan API<br>"
        "📖 **Swagger API Docs:** Tersedia di [`/docs`](/docs)<br>"
        "🩺 **Health Check:** Tersedia di [`/health`](/health)<br>"
        "🤖 **AI Model:** Google Gemini / Mode Deterministik Standalone"
    )

# Mount Gradio onto FastAPI: Gradio tampil di halaman utama (/),
# sementara seluruh endpoint FastAPI (/api/*, /docs, /health) tetap berjalan normal.
app = gr.mount_gradio_app(fastapi_app, demo, path="/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
