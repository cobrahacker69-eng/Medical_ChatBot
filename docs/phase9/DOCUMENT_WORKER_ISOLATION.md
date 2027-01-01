# Report processing boundary

Intake checks signatures, strict PDF termination and dangerous features including encryption, embedded actions and links. JPEG and PNG verification rejects excessive dimensions and multiple frames. Limits include 5 MiB, ten pages, 4096 pixels per side and 12 million pixels.

medical_reports/probe.py and extraction.py use isolated Python (-I -S -B), stdin, closed descriptors, discarded stderr and a fresh temporary working directory with private temp variables. Minimal system environment and single OpenMP thread. The shared exchange caps intake output at 16 bytes and extraction or preview at 512 KiB with overflow detection. Deadline and cancellation polling interrupt the child, then wait and clean up.

Windows Job limits include one active process, 256 MiB and 30 seconds user CPU. POSIX paths set address space, core, CPU and file limits and still need native platform verification. Python audit events restrict sockets, process creation, file mutations and vulnerable imports. They cannot confine native calls or prevent all reads.

Require a separate unprivileged worker identity, read-only minimal filesystem, isolated scratch quota, OS network denial, process-tree controls and crash cleanup tests before release. No OS sandbox claim. See [test conditions](SECURITY_TESTING.md).
