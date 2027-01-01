"""Claudes låtsasportfölj. Skriver bara i claude.json. Inga riktiga ordrar.

python3 handla.py status kurser.json
python3 handla.py kop VOLV-B.ST 9 354.2 kurser.json --for "..." --emot "..."
python3 handla.py salj VOLV-B.ST 9 360 kurser.json --for "..." --emot "..."
python3 handla.py beslut "Vad jag gjorde eller varför jag väntade"

kurser.json: {"VOLV-B.ST": 354.2, ...} med kurs för minst alla innehav.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FIL = Path(__file__).with_name('claude.json')
AKTIER = {'VOLV-B.ST': 'Volvo B', '8TRA.ST': 'Traton', 'ERIC-B.ST': 'Ericsson B', 'SEB-A.ST': 'SEB A', 'INVE-B.ST': 'Investor B', 'ATCO-A.ST': 'Atlas Copco A', 'SAAB-B.ST': 'Saab B',
          'ABB.ST': 'ABB', 'ASSA-B.ST': 'Assa Abloy B', 'SAND.ST': 'Sandvik', 'HM-B.ST': 'H&M B', 'SWED-A.ST': 'Swedbank A', 'SHB-A.ST': 'Handelsbanken A', 'NDA-SE.ST': 'Nordea',
          'TELIA.ST': 'Telia', 'TEL2-B.ST': 'Tele2 B', 'ESSITY-B.ST': 'Essity B', 'EVO.ST': 'Evolution', 'ALFA.ST': 'Alfa Laval', 'NIBE-B.ST': 'Nibe B'}
KAPITAL, AVGIFT, MAX, STOPP = 100000.0, .0025, 3, .97


def rakna(affarer):
    kontanter, inne = KAPITAL, {}
    for a in affarer:
        t, n, k = a['id'], a['antal'], a['kurs']
        if a['typ'] == 'KÖP':
            g = inne.get(t, (0, 0))
            inne[t] = (g[0] + n, (g[0] * g[1] + n * k) / (g[0] + n))
            kontanter -= n * k * (1 + AVGIFT)
        else:
            inne[t] = (inne[t][0] - n, inne[t][1])
            kontanter += n * k * (1 - AVGIFT)
            if not inne[t][0]:
                del inne[t]
    return kontanter, inne


def main():
    p = argparse.ArgumentParser()
    u = p.add_subparsers(dest='vad', required=True)
    u.add_parser('status').add_argument('kurser')
    for v in ('kop', 'salj'):
        x = u.add_parser(v)
        x.add_argument('id', choices=AKTIER)
        x.add_argument('antal', type=int)
        x.add_argument('kurs', type=float)
        x.add_argument('kurser')
        x.add_argument('--for', dest='skal', required=True)
        x.add_argument('--emot', required=True)
    u.add_parser('beslut').add_argument('text')
    a = p.parse_args()
    d = json.loads(FIL.read_text(encoding='utf-8'))
    nu = datetime.now(ZoneInfo('Europe/Stockholm'))
    tid = nu.isoformat(timespec='seconds')
    if a.vad == 'beslut':
        d['beslut'].append({'tid': tid, 'text': a.text[:600]})
    else:
        kurser = json.loads(Path(a.kurser).read_text(encoding='utf-8'))
        kontanter, inne = rakna(d['affarer'])
        saknas = [t for t in inne if not kurser.get(t, 0) > 0]
        if saknas:
            sys.exit('Kurs saknas för ' + ', '.join(saknas))
        varde = kontanter + sum(n * kurser[t] for t, (n, _) in inne.items())
        if a.vad == 'status':
            print(f'Värde {varde:.0f} kr, kontanter {kontanter:.0f} kr, högst {varde / MAX:.0f} kr per aktie, {MAX - len(inne)} lediga platser')
            for t, (n, k) in inne.items():
                print(f'{t}: {n} st, köpt {k:.2f}, nu {kurser[t]:.2f}, {(kurser[t] / k - 1) * 100:+.1f} %', 'MÅSTE SÄLJAS' if kurser[t] <= k * STOPP else '')
            return
        if nu.weekday() > 4 or not '09:00' <= nu.strftime('%H:%M') < '17:25':
            sys.exit('Börsen är stängd. Ingen affär.')
        if a.antal < 1 or not a.kurs > 0:
            sys.exit('Antal och kurs måste vara större än noll.')
        if a.vad == 'kop':
            kostar, har = a.antal * a.kurs * (1 + AVGIFT), inne.get(a.id, (0, 0))[0]
            if a.id not in inne and len(inne) >= MAX:
                sys.exit(f'Högst {MAX} innehav.')
            if kostar > kontanter:
                sys.exit('Pengarna räcker inte.')
            if (har + a.antal) * a.kurs > varde / MAX:
                sys.exit(f'Högst {varde / MAX:.0f} kr i en aktie.')
        elif a.antal > inne.get(a.id, (0, 0))[0]:
            sys.exit('Så många aktier finns inte.')
        d['affarer'].append({'tid': tid, 'typ': 'KÖP' if a.vad == 'kop' else 'SÄLJ', 'id': a.id, 'antal': a.antal, 'kurs': a.kurs, 'skal': a.skal[:400], 'emot': a.emot[:400]})
    FIL.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('Sparat.')


if __name__ == '__main__':
    main()
