"""Create the Tableau Public data source for the frozen October comparison."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tableau'
TYPES = {
    'cn-standard': 'Contract',
    'cn-social': 'Social services',
    'can-standard': 'Award',
    'can-modif': 'Modification',
    'veat': 'Transparency',
    'pin-rtl': 'Prior information',
}

# Publication numbers with a populated generic deadline in the first TED response.
# Keep the original value alongside the lot date, even where they disagree.
GENERIC = {'674672-2026': '2026-11-25', '684659-2026': '2026-10-14',
           '686273-2026': '2026-07-10', '687343-2026': '2026-10-14'}
FINGERPRINT = 'ccb15212a66fcda70e2cb8380be023ed2f1d195f0e52b392279b4bed806cb31e'


def records():
    data = (ROOT / 'demo/snapshot.js').read_text(encoding='utf-8')
    snapshot = json.loads(data.strip().removeprefix('const snapshot = ').removesuffix(';'))
    if snapshot['sha256'] != FINGERPRINT:
        raise ValueError('This comparison requires the archived October snapshot.')
    for row in snapshot['rows']:
        number = row['id']
        earlier = GENERIC.get(number, '')
        selected = row['deadline'] or ''
        status = ('No date' if not selected else 'Review' if selected < row['date']
                  else 'Dated')
        yield [number, row['date'], row['date'][8:] + ' Oct', TYPES[row['kind']],
               row['buyer'], earlier, selected, status, 1, int(bool(earlier)),
               int(bool(selected)), int(status == 'Review'),
               'https://ted.europa.eu/en/notice/-/detail/' + number]


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    with (OUT / 'Notices.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Publication', 'Published', 'Day', 'Type', 'Buyer', 'GenericDate',
                         'TenderDate', 'Status', 'Notices', 'Generic', 'WithDate', 'Review', 'Source'])
        writer.writerows(records())
