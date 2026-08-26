"""The public audit page — TEACH, productized.

One shareable link per business (/audit?biz=ID) that shows the owner their
own scorecard: what customers can't find, what nearby competitors already
have, and what fixing it looks like. Show it on your phone in their shop;
text them the link afterwards. Read-only, no key needed.
"""
import html

from db import init_db


STYLE = """
:root{--ink:#1c2b33;--dim:#5c7079;--moss:#3e7d4e;--amber:#c77b28;--red:#b02e20;
--line:#dde5e8;--bg:#f8fafb}
*{box-sizing:border-box;margin:0}
body{font-family:'Segoe UI',system-ui,sans-serif;color:var(--ink);
     background:var(--bg);max-width:640px;margin:0 auto;padding:22px 18px 40px;
     line-height:1.55}
h1{font-family:Georgia,serif;font-size:26px;margin:4px 0 2px}
.sub{color:var(--dim);font-size:13.5px;margin-bottom:18px}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;
      padding:16px 18px;margin-bottom:14px}
.score{font-family:Georgia,serif;font-size:56px;font-weight:bold;line-height:1}
.lbl{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:1px}
.row{display:flex;justify-content:space-between;padding:6px 0;
     border-bottom:1px dashed var(--line);font-size:14px}
.row:last-child{border-bottom:none}
.ok{color:var(--moss);font-weight:700} .miss{color:var(--red);font-weight:700}
.gap{background:#fdf3ec;border:1px solid #f0d9c3;border-radius:10px;
     padding:10px 13px;margin:7px 0;font-size:13.5px}
.note{font-size:12px;color:var(--dim)}
.cta{background:var(--moss);color:#fff;border-radius:12px;padding:14px 16px;
     text-align:center;font-size:15px;font-weight:600}
h2{font-size:15px;margin-bottom:8px;letter-spacing:.5px}
.foot{font-size:11px;color:var(--dim);margin-top:22px;text-align:center}
"""


def _esc(x) -> str:
    return html.escape(str(x if x is not None else "—"))


def render(con, biz_id: int) -> str:
    row = con.execute("SELECT * FROM businesses WHERE id=?", (biz_id,)).fetchone()
    if row is None:
        raise ValueError(f"business {biz_id} not found")
    b = dict(row)
    peers = con.execute(
        """SELECT COUNT(*) AS n, ROUND(AVG(digital_score)) AS avg,
                  SUM(CASE WHEN website IS NOT NULL AND website != '' THEN 1
                      ELSE 0 END) AS with_web
           FROM businesses WHERE sector=? AND suburb=? AND id != ?""",
        (b["sector"], b["suburb"], biz_id)).fetchone()
    checks = [
        ("A website customers can find", bool((b["website"] or "").strip())),
        ("A phone number online", bool((b["phone"] or "").strip())),
        ("Opening hours online", bool((b["opening_hours"] or "").strip())),
        ("An email for enquiries", bool((b["email"] or "").strip())),
    ]
    score = b["digital_score"]
    colour = "var(--moss)" if score >= 75 else (
        "var(--amber)" if score >= 30 else "var(--red)")
    check_rows = "".join(
        f"<div class='row'><span>{_esc(label)}</span>"
        f"<span class='{'ok' if ok else 'miss'}'>{'✓ yes' if ok else '✗ missing'}</span></div>"
        for label, ok in checks)
    missing = [label for label, ok in checks if not ok]
    gaps = "".join(
        f"<div class='gap'>Right now, a customer searching for a "
        f"{_esc(b['category'])} in {_esc(b['suburb'])} cannot see: "
        f"<b>{_esc(m).lower()}</b>.</div>" for m in missing[:3]) or (
        "<div class='gap' style='background:#eef7f0;border-color:#cfe6d5'>"
        "Everything a customer needs is online. The next step is being "
        "chosen, not just found.</div>")
    peer_line = ""
    if peers and peers["n"]:
        peer_line = (f"<div class='row'><span>Businesses like yours nearby</span>"
                     f"<b>{peers['n']}</b></div>"
                     f"<div class='row'><span>…of which findable online</span>"
                     f"<b>{peers['with_web']}</b></div>"
                     f"<div class='row'><span>Their average score</span>"
                     f"<b>{int(peers['avg'] or 0)}/100 vs your {score}/100</b></div>")
    verified = ("Field-verified " + b["verified_at"][:10]) if b["verified_at"] else \
        "Not yet field-verified — details come from public sources"
    return f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<meta name='robots' content='noindex'>
<title>Digital audit — {_esc(b['name'])}</title><style>{STYLE}</style></head><body>
<div class='lbl'>Free digital audit</div>
<h1>{_esc(b['name'])}</h1>
<div class='sub'>{_esc(b['category'])} · {_esc(b['suburb'])}, Tasmania · {_esc(verified)}</div>
<div class='card' style='text-align:center'>
  <div class='score' style='color:{colour}'>{score}<span style='font-size:20px;color:var(--dim)'>/100</span></div>
  <div class='lbl'>how findable you are online</div>
</div>
<div class='card'><h2>What customers can and can't find</h2>{check_rows}</div>
<div class='card'><h2>What that costs you</h2>{gaps}</div>
{f"<div class='card'><h2>You vs the street</h2>{peer_line}</div>" if peer_line else ""}
<div class='cta'>Want the missing pieces fixed — website, profile, photos —
by someone local? Ask the person who showed you this page.</div>
<div class='foot'>Scored by TasMap's public methodology (v2.0.0) from public
sources — corrections welcome and free. This audit is a snapshot, not an ad.</div>
</body></html>"""


if __name__ == "__main__":
    con = init_db()
    row = con.execute(
        "SELECT id, name FROM businesses WHERE digital_score=0 LIMIT 1").fetchone()
    page = render(con, row["id"])
    print(f"audit for '{row['name']}': {len(page)} bytes")
    con.close()
