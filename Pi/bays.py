"""What a connected dock records of its bays, and which tag it asks the server about.

Give see() what each reader says, again and again: a tag's value, or NONE, CHECK, BOTH, FAULT or OFFLINE.
A tag is presented when it comes into a bay, never again while it stays, and never for a reading that is missing or
unsure. bench/bays.cjs is the same for the page; bays.json has the cases for both.
"""
READ = 1    # seconds a tag is read before it counts
GONE = 10   # seconds a reader sees no tag before the board counts as away
WELL = 5    # seconds a reader works again before it counts as recovered
RETRY = 5   # seconds until something that could not be recorded is tried again
MISSING = ('NONE', 'CHECK', 'BOTH', 'FAULT', 'OFFLINE')


class Bays:
    def __init__(self, count, record, ask, clear, kept=None, save=lambda kept: None):
        """record(type, bay, tag) says whether it was recorded. ask(tag, bay) and clear(bay) are the client's.
        kept is what save() was last given, so that a restart presents nothing twice."""
        self.record, self.ask, self.clear, self.save = record, ask, clear, save
        self.last = {int(bay): tag for bay, tag in (kept or {}).get('last', {}).items()}  # presented last in each bay
        self.faults = set((kept or {}).get('faults', []))
        self.asked = {}
        self.said = {bay: 'OFFLINE' for bay in range(1, count + 1)}
        self.since = dict.fromkeys(self.said, 0)
        self.well, self.away, self.retry = {}, {}, 0

    def see(self, said, now):
        for bay, value in said.items():
            if value != self.said[bay]:
                self.said[bay], self.since[bay] = value, now
            self._tag(bay, value, now)
            self._fault(bay, value, now)

    def _keep(self):
        self.save({'last': self.last, 'faults': sorted(self.faults)})

    def _recorded(self, now, *event):
        if now < self.retry:
            return False
        if self.record(*event):
            return True
        self.retry = now + RETRY
        return False

    def _tag(self, bay, value, now):
        if value not in MISSING:
            self.away.pop(bay, None)
            if self.asked.get(bay) != value:
                self.asked[bay] = value
                self.ask(value, bay)
            if self.last.get(bay) != value and now - self.since[bay] >= READ and self._recorded(now, 'job.presented', bay, value):
                self.last = {b: tag for b, tag in self.last.items() if tag != value}
                self.last[bay] = value
                self._keep()
            return
        # A reader that loses a tag for a moment does not make the server be asked anew.
        if bay in self.asked and now - self.away.setdefault(bay, now) >= GONE:
            del self.asked[bay], self.away[bay]
            self.clear(bay)
        if value == 'NONE' and bay in self.last and now - self.since[bay] >= GONE:
            del self.last[bay]
            self._keep()

    def _fault(self, bay, value, now):
        if value == 'FAULT':
            self.well.pop(bay, None)
            if bay not in self.faults and self._recorded(now, 'station.fault', bay, None):
                self.faults.add(bay)
                self._keep()
        elif value == 'OFFLINE':
            self.well.pop(bay, None)
        elif bay in self.faults and now - self.well.setdefault(bay, now) >= WELL and self._recorded(now, 'station.cleared', bay, None):
            self.faults.discard(bay)
            del self.well[bay]
            self._keep()
