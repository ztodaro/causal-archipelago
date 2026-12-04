"""B2 on Gaia DR4: raw pulls for the 221 GOLD stars.

Each response is saved unedited, with its ADQL (.adql) and the UTC time it
was sent (.time). A request that fails for a technical reason is repeated;
nothing is filtered or edited here.

Usage: python b2_pull.py TARGETS_CSV PULLDIR [TAP_SYNC_URL]
"""
import csv, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

TAP = sys.argv[3] if len(sys.argv) > 3 else 'https://gea.esac.esa.int/tap-server/tap/sync'


def tap(out, adql, tries=4):
    out = Path(out)
    for k in range(tries):
        stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        r = subprocess.run(['curl', '-sS', '-m', '180', '-o', str(out), '-w', '%{http_code}', TAP,
                            '--data-urlencode', 'REQUEST=doQuery', '--data-urlencode', 'LANG=ADQL',
                            '--data-urlencode', 'FORMAT=csv', '--data-urlencode', 'QUERY=' + adql],
                           capture_output=True, text=True)
        code = r.stdout.strip()
        if code == '200':
            Path(str(out) + '.adql').write_text(adql + '\n')
            Path(str(out) + '.time').write_text(stamp + ' ' + TAP + '\n')
            n = sum(1 for _ in open(out)) - 1
            print(f'{out.name}: HTTP 200, {n} rows, sent {stamp}', flush=True)
            return n
        print(f'{out.name}: HTTP {code} {r.stderr.strip()[:120]} (try {k + 1})', flush=True)
        time.sleep(20)
    raise SystemExit(f'pull failed: {out.name}')


def main():
    targets = list(csv.DictReader(open(sys.argv[1])))
    pull = Path(sys.argv[2])
    pull.mkdir(parents=True, exist_ok=True)
    ids = [t['gaiadr3_source_id'] for t in targets if t['gaiadr3_source_id']]
    blank = [t for t in targets if not t['gaiadr3_source_id']]
    tap(pull / '01_dr3_neighbourhood.csv',
        'SELECT * FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN (' + ','.join(ids) + ')')
    for t in blank:
        tap(pull / f"02_cone_{t['sobject_id']}.csv",
            "SELECT * FROM gaiadr4.gaia_source WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), "
            f"CIRCLE('ICRS', {t['e8_ra']}, {t['e8_dec']}, {2.0 / 3600.0:.10f}))")
    # Every counterpart the neighbourhood table marks as a probable match, plus every cone source.
    dr4 = []
    for r in csv.DictReader(open(pull / '01_dr3_neighbourhood.csv', newline='')):
        if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
            dr4.append(r['source_id'].strip())
    cone_ids = []
    for t in blank:
        for r in csv.DictReader(open(pull / f"02_cone_{t['sobject_id']}.csv", newline='')):
            cone_ids.append(r['source_id'].strip())
    dr4 = sorted(set(dr4), key=int)
    allids = sorted(set(dr4) | set(cone_ids), key=int)
    tap(pull / '03_gaia_source.csv',
        'SELECT * FROM gaiadr4.gaia_source WHERE source_id IN (' + ','.join(dr4) + ')')
    tap(pull / '04_all_source_flags.csv',
        'SELECT * FROM gaiadr4.all_source_flags WHERE source_id IN (' + ','.join(allids) + ')')


if __name__ == '__main__':
    main()
