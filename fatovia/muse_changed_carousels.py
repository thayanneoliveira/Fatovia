"""Skip only when every stored carousel row is exactly unchanged on push."""
import json
from pathlib import Path
import subprocess
import sys


def unchanged_carousels(before, after):
    if (before.get('date') != after.get('date') or
            before.get('context') != after.get('context')):
        return False
    def carousels(packet):
        return [r for r in packet['pieces'] if r['format'] == 'carousel']
    old, new = carousels(before), carousels(after)
    # Empty/unknown editions should not be interpreted as preserved proofs.
    old_reel = [r for r in before['pieces'] if r['format'] == 'reel']
    new_reel = [r for r in after['pieces'] if r['format'] == 'reel']
    return bool(old) and old == new and old_reel != new_reel


def main(day):
    path = f'production/politizei/issues/{day}.json'
    try:
        before = json.loads(subprocess.check_output(['git', 'show', f'HEAD^:{path}'], stderr=subprocess.DEVNULL))
        after = json.loads(Path(path).read_bytes())
        if not unchanged_carousels(before, after):
            return 1
        # If any unchanged carousel still needs a proof, normal production
        # must continue. A blocked piece or durable receipt accounts for it.
        for row in after['pieces']:
            if row['format'] == 'carousel' and not row['problems']:
                receipt = Path('data/muse_ready', day, row['slug'] + '.json')
                if not receipt.is_file():
                    return 1
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
