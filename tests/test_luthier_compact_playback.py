"""Equipment preparation overrides and their numerical boundaries."""
import unittest

import numpy as np

from submediant.equipment_studio import EquipmentStudioConfig
from submediant.luthier_compact_playback import CompactBarsConfig, ShortPlateConfig
from submediant.percussion_models import RideDefinition
from submediant.percussion_factory import PercussionKitFactory
from submediant.xylophone_dsp import XylophoneFactory, XylophoneKernelProvider
from submediant.xylophone_equipment import XylophoneDefinition
from test_luthier_families import equipment


class CompactPlaybackTests(unittest.TestCase):
    def test_kernel_storage_and_identity(self):
        standard = equipment(EquipmentStudioConfig)[0]
        compact = equipment(CompactBarsConfig)[0]
        definition = XylophoneDefinition('bars','Xylophone')
        hit = definition.profile.hit(69, definition.mallet)
        a,b = [inj.inject(XylophoneKernelProvider).prepare((hit,))[69]
               for inj in (standard,compact)]
        self.assertEqual(a.nbytes,2*b.nbytes)
        self.assertFalse(b.flags.writeable)
        np.testing.assert_array_equal(b,a.astype('<f4'))
        self.assertNotEqual(standard.inject(XylophoneFactory).implementation_identity(),
                            compact.inject(XylophoneFactory).implementation_identity())

    def test_small_blocks_preserve_dense_plate_motion(self):
        profile = RideDefinition('ride','Ride').profile
        a,b = [equipment(config)[0].inject(PercussionKitFactory).voices.preparation
               for config in (EquipmentStudioConfig,ShortPlateConfig)]
        self.assertEqual(a.options.mode_block_frames,2*b.options.mode_block_frames)
        self.assertNotEqual(a.implementation_id,b.implementation_id)
        full,short = [service.render(profile,47,.6) for service in (a,b)]
        np.testing.assert_allclose(full.total(),short.total(),rtol=0,atol=1e-12)
