# Published Linux E23 evidence

[E23b](E23b.json) supplies a separate virtual-console control in a private guest. Its source, screen and reply checks run with `python3 -IB research/foundations/catalogue.py linux --details` alongside the two desktop records.

This directory contains the redacted Ubuntu 24.04.5 and 26.04.1 E23 records plus every PNG referenced by each record. It is committed so the evidence remains available for offline review beyond hosted artifact retention.

Replay the retained positive controls and verify collector source digests and referenced screenshots from the repository root:

```sh
python3 -I research/foundations/linux/read.py --retained research/foundations/linux/evidence/ubuntu-24.04/E23.json
python3 -I research/foundations/linux/read.py --retained research/foundations/linux/evidence/ubuntu-26.04/E23.json
python3 -B -m unittest discover -s research/foundations/linux -p 'test_*.py'
```

Retained replay expects Alacritty direct, GNOME Terminal direct, and the VTE policy contrast on Ubuntu 24.04; on Ubuntu 26.04 it additionally expects GNOME Terminal tmux and Ptyxis tmux. Other attempted rows remain in the records and are printed as failed controls or not attempted. The reader exits nonzero if any expected positive case, source digest, or referenced artifact no longer passes. Run the reader without `--retained` to apply strict all-cases review to a new collection.

The `SHA256SUMS` manifest hashes the two E23 files and all their surfaces. The records declare their collector digests; [pilot-log.md](../pilot-log.md) documents the exploratory counterexamples, method revisions and those exact tool hashes. Publication removed Kitty's public maintainer-name suffix and one transient Konsole thread-pointer value; package versions remain in E23 and each applicable edit is listed in `publication_redactions`. Screenshots contain only raster/color metadata, with no EXIF or text chunks.
