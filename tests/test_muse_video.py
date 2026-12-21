import unittest
from unittest.mock import Mock
from fatovia.muse_video import measure

def box(name, payload):
    return (8+len(payload)).to_bytes(4,'big')+name+payload

def sample(ms=58000, offset=0, sound=True):
    def timing(t):
        return bytes(12)+(1000).to_bytes(4,'big')+t.to_bytes(4,'big')
    def track(kind,t):
        media=box(b'hdlr',bytes(8)+kind)+box(b'mdhd',timing(t))
        return box(b'trak',box(b'mdia',media))
    movie=box(b'mvhd',timing(ms))+track(b'vide',ms)
    if sound:movie+=track(b'soun',ms+offset)
    return box(b'moov',movie)+box(b'mdat',b'x')

class ReelTiming(unittest.TestCase):
    def test_duration(self):
        path=Mock()
        path.read_bytes.return_value=sample(57875)
        self.assertEqual(measure(path)['duration_seconds'],57.875)
        path.read_bytes.return_value=sample(120000)
        self.assertEqual(measure(path)['duration_seconds'],120)
        for invalid in (sample(120001),sample(offset=-450),sample(sound=False),sample()[:-1]):
            path.read_bytes.return_value=invalid
            with self.assertRaises(ValueError):
                measure(path)
