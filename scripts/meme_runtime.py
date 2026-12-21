"""Use the same runtime as the installed skill, including when imported as a package."""
from importlib import import_module
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills'))
try:
    runtime = import_module('x-meme-reply.scripts.meme_runtime')
finally:
    sys.path.pop(0)

__all__ = ('LIMITS', 'MODEL_SLOTS', 'RUBRIC', 'Budget', 'CreationError', 'failure', 'available', 'choose_media', 'complete',
           'comparison_inputs', 'config', 'first_frame', 'identities', 'infer', 'inspect_media',
           'render', 'scored', 'timing', 'units', 'validate_text')
globals().update({name: getattr(runtime, name) for name in __all__})
