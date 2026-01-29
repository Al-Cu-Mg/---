"""
Monkey patch for torch.load to fix weights_only issue with YOLO models.
This module should be imported BEFORE any YOLO model loading.
"""
import os
import torch

# Set environment variable
os.environ['TORCH_LOAD_WEIGHTS_ONLY'] = 'false'

# Store original torch.load
_original_torch_load = torch.load

def _patched_torch_load(f, map_location=None, pickle_module=None, 
                       weights_only=None, **kwargs):
    """
    Patched torch.load that always disables weights_only check.
    This is safe for YOLO models from Ultralytics.
    """
    # Force weights_only to False regardless of what was passed
    return _original_torch_load(
        f, 
        map_location=map_location, 
        pickle_module=pickle_module,
        weights_only=False,  # Always False
        **kwargs
    )

# Apply monkey patch
torch.load = _patched_torch_load

# Also try to add safe globals
try:
    if hasattr(torch.serialization, 'add_safe_globals'):
        # Add PyTorch classes
        from torch.nn.modules.container import Sequential, ModuleList, ModuleDict
        from torch.nn.modules.conv import Conv2d
        from torch.nn.modules.batchnorm import BatchNorm2d
        from torch.nn.modules.activation import ReLU, SiLU, GELU
        from torch.nn.modules.pooling import MaxPool2d, AdaptiveAvgPool2d
        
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
        
        # Add Ultralytics classes
        try:
            from ultralytics.nn.tasks import DetectionModel, SegmentationModel
            from ultralytics.nn.modules import Conv, C2f, C2, SPPF, Detect, Segment, Bottleneck
            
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
        except ImportError:
            pass
except AttributeError:
    pass
