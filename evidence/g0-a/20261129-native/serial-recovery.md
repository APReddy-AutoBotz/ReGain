# Serial recovery observations

After the earlier successful binary deployment and two completed native probe captures, the first raw replay attempt exceeded its host deadline. On the subsequent bounded recovery attempt the QMP read-only `query-status` result was `running`, with `running=true`. The `query-chardev` result reported the `serial0` frontend open. With the recovery client closed, `ss -xanp` showed the QEMU listener and no connected serial adapter. A TCP connection to the existing WSL loopback SSH forward returned the identification `SSH-2.0-OpenSSH_10.3`. The banner check made no authentication request.

| Probe | Observed result |
|---|---|
| Observe, CR, interrupt, CR | All four observation intervals contained zero serial bytes. |
| Observe, XON with LF, interrupt with LF, LF-terminated terminal restoration, LF-terminated print marker | All five observation intervals contained zero serial bytes. |
| 600 whitespace bytes followed by CR/LF at 600 bytes/s | Zero response bytes. The read-only `info irq` counter for UART IRQ4 increased from 83,097 to 83,173 on both displayed interrupt controllers. |

These checks establish that QEMU delivered receive interrupts during the probe. Guest shell status at that time was unverified. The existing virtual machine remained running for the next operator's transport attempt.
## Authenticated terminal recovery

The operator opened a temporary authenticated loopback SSH master. The guest's `tty < /dev/ser1` returned `/dev/ser1`. The QNX `pidin -p bash fds` output placed the original shell's stdin, stdout and stderr on port 1 of `devc-ser8250`. The replay subprocess chain contained two instances of `timeout 15 dd bs=1 count=560`. One was stopped. The terminal reported raw input, disabled signal handling and disabled echo.

Through that authenticated session, `stty +edit echo < /dev/ser1` restored canonical input, signal handling and echo, exit 0. Sending the configured suspend character (Ctrl-Z) to the old foreground job returned its stopped-job notice and the original shell prompt. A split output marker executed on that shell and was received through the UART. The UART client then disconnected. The old job remained suspended. No guest process was terminated during recovery. The virtual machine and the user's signed-in serial shell were preserved.
## Final serial validation

At the owner's request, the old suspended replay job was cleaned up separately. A fresh `pidin session` check matched the complete membership of its two process groups and verified that the original shell was in a separate group. Both timeout processes still had the exact arguments `timeout 15 dd bs=1 count=560`. The cleanup addressed the three verified PIDs individually. The post-check reported zero remaining members of those groups and confirmed the original shell was still present.

The printable serial replay then passed. The QNX binary returned the expected CRC32 `3fb6774c` over 556 body bytes. It reported 15,685 ns of guest computation. The measured host round trip through WSL and the serial adapter was 5.11 s. [Replay output](../20261129-native-serial-replay-04/stdout.txt) · [Commands and hashes](../20261129-native-serial-replay-04/manifest.json)

One subsequent serial T03 experiment exited 1. The first arm reached the 8,000 ms host approval deadline and advanced zero MuJoCo steps. The paired comparison did not run. [Experiment result](../../g2/20261129-native-serial-t03-02/result.json) · [Commands and hashes](../../g2/20261129-native-serial-t03-02/manifest.json)