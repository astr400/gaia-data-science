"""CUDA device gate for exploration ML (capability ≥ 12 + finite matmul)."""

from __future__ import annotations


def resolve_device(*, min_capability: tuple[int, int] = (12, 0)) -> tuple[str, str]:
    """Return ``(device, note)`` for torch training.

    Uses CUDA only after ``torch.cuda`` reports a device at or above
    ``min_capability`` and a small matmul finishes with finite values.
    Otherwise returns ``cpu`` / ``cpu-numpy`` with a short reason string.
    """
    try:
        import torch
    except ImportError as exc:
        return "cpu-numpy", f"torch is not importable ({exc})"
    if not torch.cuda.is_available():
        return "cpu", "torch.cuda.is_available() is false"
    major, minor = torch.cuda.get_device_capability(0)
    name = torch.cuda.get_device_name(0)
    if (major, minor) < min_capability:
        return "cpu", f"{name} capability {major}.{minor} is below {min_capability[0]}.{min_capability[1]}"
    try:
        ones = torch.ones(8, 8, device="cuda")
        product = ones @ ones
        torch.cuda.synchronize()
        if not torch.isfinite(product).all():
            raise RuntimeError("non-finite CUDA matmul")
    except Exception as exc:
        return "cpu", f"CUDA matmul failed on {name}: {exc}"
    return "cuda", name
