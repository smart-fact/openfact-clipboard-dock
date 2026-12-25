"""The cases of bays.json on bays.py."""
import json
from pathlib import Path
from bays import Bays

for case in json.loads(Path(__file__).resolve().parent.with_name('bays.json').read_text()):
    recorded, asked, kept, full = [], {}, [None], [False]

    def record(*event):
        if not full[0]:
            recorded.append([event[0], event[1], event[2]])
        return not full[0]

    def new():
        return Bays(3, record, lambda tag, bay: asked.update({bay: tag}), asked.pop, kept[0], lambda k: kept.__setitem__(0, json.loads(json.dumps(k))))

    bays, said, steps, now = new(), {}, list(case['steps']), 0
    while now <= case['end']:
        while steps and steps[0][0] <= now:
            step = steps.pop(0)[1]
            if step == 'restart':
                bays = new()
            elif isinstance(step, str):
                full[0] = step == 'full'
            else:
                said.update({int(bay): value for bay, value in step.items()})
        bays.see(said, now)
        now += .25
    assert recorded == case['recorded'], (case['about'], recorded)
    print('passed', case['about'])
