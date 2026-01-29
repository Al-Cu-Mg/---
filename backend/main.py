"""Main FastAPI application."""
import os
import sys

# CRITICAL: Fix for PyTorch weights_only loading issue - disable for YOLO models
# Must be set BEFORE importing any modules that use torch
os.environ['TORCH_LOAD_WEIGHTS_ONLY'] = 'false'

# Add backend to path and import torch patch FIRST
_backend_dir = os.path.dirname(__file__)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# Import torch patch to apply monkey patch before any YOLO imports
try:
    import torch_patch  # noqa: F401
except ImportError:
    # Fallback: apply patch directly
    import torch
    _original_torch_load = torch.load
    def _patched_torch_load(f, map_location=None, pickle_module=None, 
                           weights_only=None, **kwargs):
        return _original_torch_load(f, map_location=map_location, 
                                   pickle_module=pickle_module,
                                   weights_only=False, **kwargs)
    torch.load = _patched_torch_load

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response

from .api.routes import router

# Create FastAPI app
app = FastAPI(
    title="Ship Monitoring System",
    description="Система мониторинга судов в порту с использованием YOLO",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router)

# Mount static files
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
static_path = os.path.join(frontend_path, "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/")
async def root():
    """Serve frontend index page."""
    index_path = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Ship Monitoring System API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/favicon.ico")
@app.get("/apple-touch-icon.png")
@app.get("/apple-touch-icon-precomposed.png")
async def favicon():
    """Avoid 404 for browser favicon requests."""
    return Response(status_code=204)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
