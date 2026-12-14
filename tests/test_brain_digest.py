from pathlib import Path
import math, sqlite3, os, tempfile, sys, time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'brain-jobs'))
import brain_common as c
import brain_digest as d
with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
    root=Path(t)
    c.PROFILES={'fixture': root}
    d.INBOX=root/'inbox'; d.INBOX.mkdir()
    d.STAMP=root/'cursor'
    d.STAMP.write_text(str(time.time()-26*3600))
    now=time.time()
    con=sqlite3.connect(root/'state.db')
    con.executescript('CREATE TABLE sessions(id,source,title,started_at,last_activity_at,message_count); CREATE TABLE messages(id,session_id,role,content,timestamp);')
    con.execute('INSERT INTO sessions VALUES (?,?,?,?,?,?)', ('one','api','Fixture',now-29*3600,now-25*3600,3))
    con.executemany('INSERT INTO messages VALUES (?,?,?,?,?)', [(1,'one','user','out of coverage',now-27*3600),(2,'one','user','in coverage after missed day',now-25*3600),(3,'one','tool','tool message never sent',now-25*3600)])
    con.commit(); con.close()
    def fixture_model(prompt):
        assert 'in coverage after missed day' in prompt
        assert 'out of coverage' not in prompt and 'tool message never sent' not in prompt
        return ('- Fixture evidence only.', 'test-double')
    d.ask_model=fixture_model
    old_args = sys.argv
    sys.argv = ['brain_digest.py']
    try:
        assert d.main()==0
        report,=d.INBOX.iterdir()
        text=report.read_text()
        assert 'coverage_start:' in text and 'coverage_end:' in text and 'fixture:one' in text
        assert math.isclose(float(d.STAMP.read_text()),now,abs_tol=2)
        assert d.main()==0 and list(d.INBOX.iterdir())==[report]
    finally:
        sys.argv = old_args
print('Digest fixture passed: actual SQLite time filtering across missed-day/long-running sessions, explicit metadata, and no duplicate report; model replaced only for the fixture.')
