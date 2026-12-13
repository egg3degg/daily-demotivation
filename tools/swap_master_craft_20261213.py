"""One-off: swap worn/abstract lines in far-out IG queue slots for the 2026-12-13 master-craft lines.
Uses queue_refill.render_swap (still-card render, slot length kept). Plan only unless --apply."""
import sys, json, datetime as dt
sys.path.insert(0, '.'); sys.path.insert(0, 'tools')
import queue_refill as QR, manual_queue as MQ, autopilot_config as apc, theme_mix as tm

SWAPS = {  # seq: new bank id
 49: 'q206', 51: 'q207', 52: 'q188', 54: 'q189', 56: 'q191', 57: 'q190', 61: 'q192', 62: 'q193',
 63: 'q194', 65: 'q195', 66: 'q196', 68: 'q197', 69: 'q198', 70: 'q199', 71: 'q200', 72: 'q201',
 73: 'q202', 74: 'q203', 76: 'q204', 77: 'q205', 78: 'q208', 81: 'q209', 82: 'q210',
}
apply = '--apply' in sys.argv
qst = MQ.load_qstate(); used = MQ.load_used()
bank = json.load(open('bank.json')); by = {q['id']: q for q in bank['quotes']}
now = dt.datetime.now(QR.IST)
protect = now + dt.timedelta(hours=float(apc.get('refill').get('swap_protect_hours', 24)))
items = {it['seq']: it for it in qst['items']}
queued = {it['qid'] for it in qst['items']}
usedids = set(used.get('used', []))
for seq, nid in SWAPS.items():
    it = items[seq]
    assert it['status'] != 'posted' and not it.get('ig'), seq
    assert QR.parse_local(it['planned']) > protect, (seq, it['planned'])
    assert nid not in queued and nid not in usedids, nid
    print(f"{'SWAP' if apply else 'would swap'} seq {seq} {it['planned']} {it['qid']} ({tm.theme_of({'id': it['qid'], 'text': it['text']})}) -> {nid} ({by[nid]['theme']}): {it['text']}  ==>  {by[nid]['text']}")
    if apply:
        rec = QR.render_swap(qst, it, by[nid])
        print('   rendered', rec['folder'], rec['files'], rec['audio'].get('seconds'), 's')
