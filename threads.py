import sys
import re
import subprocess
from PySide6.QtCore import QThread, Signal


class NodeMonitorThread(QThread):
    """监控 hardhat node 输出的线程"""
    account_found = Signal(str, str)  # address, private_key
    log_output = Signal(str)

    def __init__(self, project_dir):
        super().__init__()
        self.project_dir = project_dir
        self.process = None

    def run(self):
        self.process = subprocess.Popen(
            ["npx.cmd", "hardhat", "node"],
            cwd=self.project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
        )

        for line in iter(self.process.stdout.readline, ''):
            if not line:
                break

            self.log_output.emit(line.strip())

            if "Account #" in line and "0x" in line:
                addr_match = re.search(r'(0x[a-fA-F0-9]{40})', line)
                if addr_match:
                    address = addr_match.group(1)
                    next_line = self.process.stdout.readline()
                    self.log_output.emit(next_line.strip())

                    pk_match = re.search(
                        r'Private Key:\s*(0x[a-fA-F0-9]{64})',
                        next_line
                    )
                    if pk_match:
                        self.account_found.emit(address, pk_match.group(1))


class DeployMonitorThread(QThread):
    """监控部署输出的线程"""
    deploy_output = Signal(str)
    deploy_finished = Signal(str)  # 完整的输出

    def __init__(self, project_dir):
        super().__init__()
        self.project_dir = project_dir
        self.output_lines = []

    def run(self):
        process = subprocess.Popen(
            [
                "npx.cmd",
                "hardhat",
                "run",
                "scripts/deploy.ts",
                "--network",
                "localhost"
            ],
            cwd=self.project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
        )

        for line in iter(process.stdout.readline, ''):
            if not line:
                break
            line = line.strip()
            self.output_lines.append(line)
            self.deploy_output.emit(line)

        process.wait()
        self.deploy_finished.emit('\n'.join(self.output_lines))
