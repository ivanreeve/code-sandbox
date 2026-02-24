import subprocess


def run_in_sandbox(code: str) -> str:
    """Execute Python code in an isolated Docker sandbox and return output."""
    wrapper = f"""
import socket as _s, time as _t
def _read(p, d='n/a'):
    try: return open(p).read().strip()
    except: return d
_mem_limit = int(_read('/sys/fs/cgroup/memory.max', '0') or '0')
_cpu_parts = _read('/sys/fs/cgroup/cpu.max', '').split()
_mem_str = f'{{_mem_limit//1024//1024}}MB' if _mem_limit else 'n/a'
_cpu_str = f'{{int(_cpu_parts[0])/int(_cpu_parts[1]):.1f}} CPUs' if len(_cpu_parts)==2 else 'n/a'
print(f'[sandbox] hostname={{_s.gethostname()}}  mem_limit={{_mem_str}}  cpu_limit={{_cpu_str}}')
_mem_before = int(_read('/sys/fs/cgroup/memory.current', '0') or '0')
_cpu_before = _t.process_time()

exec(compile({repr(code)}, '<user>', 'exec'))

_mem_after = int(_read('/sys/fs/cgroup/memory.current', '0') or '0')
_cpu_ms = (_t.process_time() - _cpu_before) * 1000
_mem_used = f'{{(_mem_after - _mem_before)//1024}}KB' if _mem_before else 'n/a'
print(f'[sandbox] mem_used={{_mem_used}}  cpu_used={{_cpu_ms:.2f}}ms')
"""
    code = wrapper

    try:
        result = subprocess.run(
            [
                "docker", "run",
                "--runtime=runsc",             # gVisor userspace kernel (syscall isolation)
                "--rm",                        # delete container immediately after run
                "--network", "none",           # no internet access
                "--memory", "128m",            # max 128MB RAM
                "--cpus", "0.5",               # max 50% of one CPU core
                "--pids-limit", "64",          # prevent fork bombs
                "--user", "1000:1000",         # don't run as root
                "--read-only",                 # read-only filesystem
                "--tmpfs", "/tmp:size=10m",    # writable /tmp (10MB, in-memory only, wiped on exit)
                "python:3.12-slim",
                "python3", "-c", code,
            ],
            capture_output=True,
            text=True,
            timeout=10,                        # kill if it runs longer than 10 seconds
        )
        if result.returncode == 0:
            return result.stdout or "(no output)"
        else:
            return result.stderr or f"Process exited with code {result.returncode}"
    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out after 10 seconds"
    except Exception as e:
        return f"Error: {e}"


if __name__ == "__main__":
    CODE = """
print("Hello from inside the sandbox!")
x = [i ** 2 for i in range(10)]
print("Squares:", x)
"""
    output = run_in_sandbox(CODE)
    print(output, end="")
