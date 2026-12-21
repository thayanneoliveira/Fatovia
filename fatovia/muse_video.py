"""Measure actual MP4 track durations without trusting generated prose or filenames."""
from fractions import Fraction
def boxes(data):
    pos=0
    while pos<len(data):
        size=int.from_bytes(data[pos:pos+4],'big')
        name=bytes(data[pos+4:pos+8])
        if size<8 or pos+size>len(data):raise ValueError('Invalid MP4 box')
        yield name,data[pos+8:pos+size]
        pos+=size

def duration(header):
    if not header or header[0] not in (0,1):raise ValueError('Invalid MP4 header')
    width=8 if header[0] else 4
    offset=4+width*2
    scale=int.from_bytes(header[offset:offset+4],'big')
    ticks=int.from_bytes(header[offset+4:offset+4+width],'big')
    if not scale or not ticks:raise ValueError('Missing MP4 timing')
    return Fraction(ticks,scale)

def measure(path):
    entries=dict(boxes(memoryview(path.read_bytes())))
    if not entries.get(b'mdat'):raise ValueError('Missing MP4 media')
    movie=list(boxes(entries[b'moov']))
    total=duration(dict(movie)[b'mvhd'])
    streams={}
    for box,track in movie:
        if box!=b'trak':continue
        media=dict(boxes(dict(boxes(track))[b'mdia']))
        kind=bytes(media[b'hdlr'][8:12])
        if kind in streams:raise ValueError('Ambiguous track')
        streams[kind]=duration(media[b'mdhd'])
    if not (15<=total<=120 and set(streams)=={b'vide',b'soun'} and
            all(abs(total-d)<.15 for d in streams.values())):
        raise ValueError('Invalid Reel duration or tracks')
    return dict(duration_seconds=float(total),video_seconds=float(streams[b'vide']),
                audio_seconds=float(streams[b'soun']))
