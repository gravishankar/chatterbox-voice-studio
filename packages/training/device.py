"""
MPS-first device detection for Apple Silicon.
Always resolves to 'mps' on Apple Silicon, 'cpu' as fallback.
Sets PYTORCH_ENABLE_MPS_FALLBACK=1 when MPS is selected.
"""
import logging
import os
from typing import Dict

import torch

logger = logging.getLogger(__name__)


def resolve_device() -> str:
    """
    Detect the best available device.
    Returns 'mps' on Apple Silicon, 'cpu' otherwise.
    Sets MPS fallback env var automatically.
    """
    if torch.backends.mps.is_available():
        os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
        logger.info("Device: mps | Fallback: enabled | MPS_FALLBACK=1")
        return "mps"

    logger.warning(
        "Device: cpu | MPS not available. "
        "Check: python -c 'import torch; print(torch.backends.mps.is_available())'"
    )
    return "cpu"


def get_memory_info() -> Dict[str, object]:
    """Return unified memory stats for MPS device."""
    if torch.backends.mps.is_available():
        return {
            "device": "mps",
            "allocated_mb": round(torch.mps.current_allocated_memory() / 1e6, 2),
            "driver_allocated_mb": round(torch.mps.driver_allocated_memory() / 1e6, 2),
        }
    return {"device": "cpu", "allocated_mb": None, "driver_allocated_mb": None}


def log_device_summary(batch_size: int = 4, grad_accum: int = 4) -> str:
    """Log and return a device summary string for training runs."""
    device = resolve_device()
    mem = get_memory_info()
    summary = (
        f"Device: {device} | "
        f"Batch: {batch_size} | "
        f"Grad accum: {grad_accum} | "
        f"Effective batch: {batch_size * grad_accum} | "
        f"Allocated: {mem.get('allocated_mb')} MB"
    )
    logger.info(summary)
    return summary
