"""Opt-in memory reductions for xylophone kernels and dense cymbal preparation."""
from dataclasses import replace

from .equipment_studio import EquipmentStudioConfig
from .percussion_preparation import AcousticPreparation
from .xylophone_dsp import XylophoneKernelProvider


class CompactBars(XylophoneKernelProvider):
    """Retain full pin verification, then store the prepared kernels in float32."""

    implementation_id = 'submediant.experimental-compact-bar-v1'

    def prepare(self, hits):
        kernels = super().prepare(hits)
        for pitch, values in kernels.items():
            compact = values.astype('<f4')
            compact.flags.writeable = False
            kernels[pitch] = compact
        return kernels


class ShortPlate(AcousticPreparation):
    """Distinguish smaller modal calculation blocks in the studio identity."""

    implementation_id = 'submediant.experimental-short-plate-chunks-v1'


class CompactBarsConfig(EquipmentStudioConfig):
    """Select compact kernel storage through the studio provider hook."""

    def get_xylophone_kernel_provider_class(self):
        return CompactBars


class ShortPlateConfig(EquipmentStudioConfig):
    """Halve the default block length while preserving host workspace limits."""

    def get_acoustic_preparation_class(self):
        return ShortPlate

    def get_preparation_options(self):
        return replace(super().get_preparation_options(), mode_block_frames=1024)
