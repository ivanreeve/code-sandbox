import subprocess


def run_in_sandbox(code: str) -> str:
    """Execute Python code in an isolated Docker sandbox and return output."""
    wrapper = f"""
import socket as _s
_q, _p = open('/sys/fs/cgroup/cpu.max').read().split()
_mem_limit = int(open('/sys/fs/cgroup/memory.max').read().strip())
_cpu_limit = int(_q) / int(_p)
print(f'[sandbox] hostname={{_s.gethostname()}}  mem_limit={{_mem_limit//1024//1024}}MB  cpu_limit={{_cpu_limit:.1f}} CPUs')
import time as _t
_mem_before = int(open('/sys/fs/cgroup/memory.current').read().strip())
_cpu_before = _t.process_time()

exec(compile({repr(code)}, '<user>', 'exec'))

_mem_after = int(open('/sys/fs/cgroup/memory.current').read().strip())
_cpu_ms = (_t.process_time() - _cpu_before) * 1000
print(f'[sandbox] mem_used={{(_mem_after - _mem_before)//1024}}KB  cpu_used={{_cpu_ms:.2f}}ms')
"""
    code = wrapper

    try:
        result = subprocess.run(
            [
                "docker", "run",
                "--rm",                        # delete container immediately after run
                "--network", "none",           # no internet access
                "--memory", "128m",            # max 128MB RAM
                "--cpus", "0.5",               # max 50% of one CPU core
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
