import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import testslots


class Slots(unittest.TestCase):
    def run(self, result=None):
        with mock.patch.dict(os.environ):
            os.environ.pop("CI", None)
            os.environ.pop(testslots.HELD, None)
            return super().run(result)

    def take(self, folder, **kw):
        os.environ.pop(testslots.HELD, None)        # as another session would: not a child of the holder
        return testslots.acquire(slots=2, folder=folder, wait=0, pause=0, out=io.StringIO(), **kw)

    def test_a_third_run_does_not_start_and_a_freed_slot_is_taken(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = self.take(Path(d)), self.take(Path(d))
            try:
                with self.assertRaises(SystemExit):
                    self.take(Path(d))
                a.close()
                c = self.take(Path(d))
                self.assertIsNotNone(c)
                c.close()
            finally:
                a.close()
                b.close()

    def test_a_child_of_a_holder_and_ci_are_not_limited(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ[testslots.HELD] = "0"
            self.assertIsNone(testslots.acquire(slots=0, folder=Path(d), wait=0))
            del os.environ[testslots.HELD]
            os.environ["CI"] = "true"
            self.assertIsNone(testslots.acquire(slots=0, folder=Path(d), wait=0))


if __name__ == "__main__":
    unittest.main()
