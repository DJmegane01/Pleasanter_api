import platform
import subprocess
import re

def ping_info(host: str, machine_name: str):
    param = "-n" if platform.system().lower() == "windows" else "-c"
    command = ["ping", param, "1", host]

    result = subprocess.run(command, capture_output=True, text=True)
    output = result.stdout

    # 疎通成否
    success = (result.returncode == 0)

    # RTT 抽出（ms）
    rtt = None
    match = re.search(r"time[=<]\s*([\d\.]+)\s*ms", output)
    if match:
        rtt = float(match.group(1))

    return {
        "host": host,
        "machine_name": machine_name,
        "success": success,
        "rtt_ms": rtt,
        "raw_output": output
    }
