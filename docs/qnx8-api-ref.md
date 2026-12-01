# QNX 8.0 host route and native evidence

**G0-A BLOCKED, 2026-11-28 IST.** Windows and the running Ubuntu WSL2 distribution had no discoverable QNX compiler, SDK environment or running target. The Windows probe covered PATH, installed-product records, common install parents and the roots of C:, D:, E: and F:. A custom location or an existing licensed target can be supplied to resume. Account entitlement was outside the inventory. [Commands, exits and logs](../evidence/g0-a/result.md)

## Getting to the first native run

1. The owner signs in to myQNX, obtains the free noncommercial SDP 8.0 license if needed, accepts it and deploys it to their own account. Use QNX Software Center to install the licensed SDP on the selected host. Only the host type, installation directory and target availability are needed for the handoff. [QNX Everywhere](https://www.qnx.com/getqnx) · [SDP installation guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html)
2. For the preferred x86-64 QEMU target, use a supported Ubuntu Desktop 22.04 or 24.04 host with QEMU and the QNX QSTI package. This machine's Ubuntu 24.04.3 uses a WSL2 kernel. It lacks QEMU and the current account's attempt to open /dev/kvm returned errno 13. A working nested target would need an actual boot and private transport test. [QSTI host requirements](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html) · [QSTI setup](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html)
3. For native feasibility on this Windows host, QNX documents generated x86-64 guests using VMware or VirtualBox. Either requires an available virtualization product and owner-approved installation or configuration. Use the SDK release's local setup script, then verify the installed image generator options from the initialized shell. The Windows host and QEMU are a different combination from the ones in QNX's support table. The hackathon submission instructions explicitly name hardware or QEMU. Confirm acceptance before relying on another VM for submission. [Supported combinations](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkqnximage.html) · [QNX SDP host requirements](https://developers.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.6_prod_release_notes/8.0.6_rn.html) · [Competition rules](https://qnx.devpost.com/rules)

## Native verification queue

| Item | Local status | Evidence required |
|---|---|---|
| Target and compiler | NOT RUN | Guest uname, SDK release/package, exact installed x86-64 compiler variant, flags, executable and guest hello output |
| T01 request/reply and timeout | NOT RUN | Native MsgSend/MsgReceive/MsgReply, independent bounded wait, timeout result and guest monotonic elapsed time |
| T01 host replay | NOT RUN | Versioned golden observation over verified private transport, returned computed value and matching sequence, host RTT |
| Effective priorities | NOT RUN | Actual scheduling permissions, configured and effective values during IPC, inheritance behavior |
| T14 kernel trace probe | NOT RUN | Tracer presence, privilege and a short native trace or observed limitation |
| T03 integrated causality | NOT RUN | Approved QNX command and subsequent MuJoCo state |

First capture the guest identity and compile/deploy a native hello with the installed QNX 8 reference. Then test the channel API and timeout before using the golden fixture. The host token is opaque in the guest. Record target compute and host round-trip times using their respective monotonic clocks. [QNX ChannelCreate reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html)
