"""Models package."""
# CRITICAL: Import torch patch FIRST before any other imports
# This applies monkey patch to torch.load
import os
import sys

# Add backend directory to path for absolute import
_backend_dir = os.path.dirname(os.path.dirname(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# Import torch patch - this will monkey patch torch.load
try:
    import torch_patch  # noqa: F401
except ImportError:
    # If import fails, apply patch directly here
    import torch
    os.environ['TORCH_LOAD_WEIGHTS_ONLY'] = 'false'
    _original_torch_load = torch.load
    
    def _patched_torch_load(f, map_location=None, pickle_module=None, 
                           weights_only=None, **kwargs):
        return _original_torch_load(f, map_location=map_location, 
                                   pickle_module=pickle_module,
                                   weights_only=False, **kwargs)
    torch.load = _patched_torch_load

import torch

# Also try to add common classes as safe globals (backup solution)
try:
    from torch.nn.modules.container import Sequential, ModuleList, ModuleDict
    from torch.nn.modules.conv import Conv2d
    from torch.nn.modules.batchnorm import BatchNorm2d
    from torch.nn.modules.activation import ReLU, SiLU, GELU
    from torch.nn.modules.pooling import MaxPool2d, AdaptiveAvgPool2d
    
    if hasattr(torch.serialization, 'add_safe_globals'):
        torch.serialization.add_safe_globals([
            Sequential,
            ModuleList,
            ModuleDict,
            Conv2d,
            BatchNorm2d,
            ReLU,
            SiLU,
            GELU,
            MaxPool2d,
            AdaptiveAvgPool2d,
        ])
except (ImportError, AttributeError):
    pass

# Try to add Ultralytics classes
try:
    from ultralytics.nn.tasks import DetectionModel, SegmentationModel
    from ultralytics.nn.modules import Conv, C2f, SPPF, Detect, Segment, C2, Bottleneck
    
    if hasattr(torch.serialization, 'add_safe_globals'):
        torch.serialization.add_safe_globals([
            DetectionModel,
            SegmentationModel,
            Conv,
            C2f,
            C2,
            SPPF,
            Detect,
            Segment,
            Bottleneck,
        ])
except (ImportError, AttributeError):
    pass

from .yolo_detector import YOLODetector
from .yolo_segmenter import YOLOSegmenter

__all__ = ["YOLODetector", "YOLOSegmenter"]
