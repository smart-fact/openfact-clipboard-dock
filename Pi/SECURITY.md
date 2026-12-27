# Receiver trust boundary

The default D1 input is IPv4 loopback. Local replay still works. Any process on this host can send a reading, so use a dedicated trusted host. Treat a tag as a job identifier only. Never authorise a person, release a hold or control a machine on the strength of a tag.

For standalone Nano broadcast tests only, add `--isolated-lan` to the display command. This opens the receiver on all IPv4 interfaces. Disconnect other networks and use disposable tags. D1 and the optional Pico lookup demo are unauthenticated. Keep them off production networks.
