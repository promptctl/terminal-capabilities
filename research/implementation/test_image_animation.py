import copy
import unittest

from image_animation_read import CONTROL, MARK, load, native


class AnimationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control = load(CONTROL)

    def test_missing_stimuli_with_retained_rasters_fail(self):
        for group,key in (("lost","cannot_advance"),("loop","composed"),("placeholder","wrong_id")):
            with self.subTest(group=group,key=key):
                challenged = copy.deepcopy(self.control)
                point = challenged["runs"]["direct"]["child"][group][key]
                _,mark,witness = bytes.fromhex(point["sent"]).partition(MARK)
                point["sent"] = (mark+witness).hex()
                with self.assertRaises(ValueError):
                    native(challenged)

    def test_frozen_playback_does_not_become_animation(self):
        challenged = copy.deepcopy(self.control)
        samples = challenged["runs"]["direct"]["child"]["loop"]["running"]["quartz"]
        first = samples[0].copy()
        for sample in samples:
            timestamp = sample["ns"]
            sample.update(first,ns=timestamp)
        with self.assertRaisesRegex(ValueError,"no terminal-paced progression"):
            native(challenged)

    def test_calibration_loss_with_valid_replies_fails(self):
        challenged = copy.deepcopy(self.control)
        challenged["runs"]["direct"]["child"]["placeholder"]["anchored"]["quartz"]["marker"] = [12,12,12]
        with self.assertRaisesRegex(ValueError,"calibrated witness"):
            native(challenged)


if __name__ == "__main__":
    unittest.main()
