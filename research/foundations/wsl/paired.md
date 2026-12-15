# Which observations agree under the same Windows frontend?

This comparison applies [M13.3](../windows/study.md) and [M13.4](study.md) to the shared desktop cases in [E24](../windows/E24.json) and [E25](E25.json). It is a secondary reading of the [same run](https://github.com/promptctl/terminal-capabilities/actions/runs/49442387216). The two named pairs were selected after observing which launches delivered the synthetic key. They cannot estimate the proportion of working hosts.

Run `python3 -IB research/foundations/catalogue.py wsl --details` from the repository root. After the individual checks, [compare.py](compare.py) matches runner build, instrument revisions, package identity, foreground window process and version, child identity, probe digest, mode restoration, stable child grids and exact query bytes. A cursor response at row 1, column 1 and silence on the unrecognised stimulus control this comparison. The reader displays both outcomes for each request, including changes that would contradict the table.

| Host and child grid | Native and WSL cursor reports | Device attributes in both | Default foreground and background in both | Version request and unrecognised control |
| --- | --- | --- | --- | --- |
| Windows Terminal 1.25.3131.0, 80 × 24 | 1, 1 | `?61;4;6;7;14;21;22;23;24;28;32;42;52c` after CSI | `cccc/cccc/cccc` and `0c0c/0c0c/0c0c` | Both silent |
| ConEmu 23.07.24, 80 × 25 | 1, 1 | `?1;2c` after CSI | Both silent | Both silent |

On these two paths, changing child and bridge together preserved the six response observations within each host. Changing hosts also changed the profile, geometry and other conditions. The table establishes a difference between those configurations. Neither the name of the frontend nor the presence of WSL explains it by itself. The time windows for observing replies are those of the respective instruments. Equal silence does not prove the same cause or predict a later reply.

The controlled ConPTY host is a separate comparison. In that launch WSL returned no cursor response. Its input descriptor was a TTY while output and error were not. In both desktop pairs the WSL probe found all three descriptors attached to a TTY. The Linux-side probe bytes were the same.

Both controlled host transcripts contain the label `C8_LINK`, the resize sequence `CSI 8;32;100t` and a second copy of the label after that sequence. The outer observations agree with the child grid changes, from 80 × 24 to 100 × 32, on both paths. The independent checks also require exact transcript lengths and a normal child exit. No desktop resize, link activation or pixel equivalence is inferred from these pairs.
