"""Trusted bootstrap invoked inside a private, read-only bubblewrap namespace."""

import resource, json, sys, ctypes, math

sys.path.insert(0, "/sdk")
from sdk import Scene

for key, cap in [
    (resource.RLIMIT_AS, 256 * 1024 * 1024),
    (resource.RLIMIT_CPU, 4),
    (resource.RLIMIT_FSIZE, 8 * 1024 * 1024),
    (resource.RLIMIT_NOFILE, 12),
    (resource.RLIMIT_CORE, 0),
]:
    resource.setrlimit(key, (cap, cap))
req = json.load(sys.stdin)
scene = Scene(req["params"], req["seed"])
# Install an allowlist before compiling any untrusted Python. No open, socket, fork or exec.
lib = ctypes.CDLL("libseccomp.so.2")
ptr = ctypes.c_void_p
lib.seccomp_init.restype = ptr
ctx = ptr(lib.seccomp_init(0x00050001))
if not ctx:
    raise RuntimeError("filter")
for name in "read write close fstat newfstatat lseek brk mmap mremap munmap madvise mprotect futex clock_gettime rt_sigreturn rt_sigaction rt_sigprocmask getpid gettid getrandom exit exit_group".split():
    num = lib.seccomp_syscall_resolve_name(name.encode())
    if num >= 0 and lib.seccomp_rule_add(ctx, 0x7FFF0000, num, 0):
        raise RuntimeError("filter")
if lib.seccomp_load(ctx):
    raise RuntimeError("isolation unavailable")
exec(
    compile(req["source"], "<architecture>", "exec"),
    dict(scene=scene, math=math, params=scene.params, rng=scene.random),
)
print(json.dumps(scene.drawing, allow_nan=False, separators=(",", ":")))
