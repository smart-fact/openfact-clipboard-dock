"""Replay synthetic reader reports through the native dock state machine."""
from display import core, snapshot
from replay import stages

for count in (3, 5):
    core.start(count)
    now = 0
    history = []
    for _, values, duration in stages(count):
        for _ in range(duration * 2):
            for i, value in enumerate(values, 1):
                if value is not None:
                    data = f'D1 {i} {value}'.encode('ascii')
                    assert core.ingest(data, len(data), now)
            history.append(snapshot(count, now))
            now += 500
    assert len(history) == 48
    assert history[0][0] == history[6][-1] == 'HOLD 14283'
    assert history[12][:2] == ('CHECK BOTH', 'CHECK BOTH')
    assert history[30][1] == 'JOB 14284'
    assert history[31][1] == 'OFFLINE'
    assert history[36][1] == 'NO TAG'
    assert history[-1][1] == 'JOB 14284'
    assert snapshot(count, now + 5000) == ('OFFLINE',) * count
    print(count, 'bay replay passed')
