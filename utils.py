import os
import re
import json


class Utils:
    """工具函数类"""

    @staticmethod
    def extract_contract_names(contracts_dir: str):
        """从 contracts 目录中提取合约名称"""
        names = []
        for file in os.listdir(contracts_dir):
            if file.endswith(".sol"):
                path = os.path.join(contracts_dir, file)
                with open(path, "r", encoding="utf-8") as f:
                    text = f.read()
                    matches = re.findall(r"\bcontract\s+(\w+)", text)
                    names.extend(matches)
        return list(set(names))

    @staticmethod
    def generate_deploy_ts(project_dir: str, contract_names):
        """生成 deploy.ts 部署脚本"""
        lines = [
            'import { ethers } from "hardhat";\n',
            'async function main() {\n'
        ]

        for name in contract_names:
            var = name.lower()
            lines += [
                f'  const {name} = await ethers.getContractFactory("{name}");\n',
                f'  const {var} = await {name}.deploy();\n\n',
                f'  await {var}.deployed();\n\n',
                f'  console.log(`Deployed {name} to ${{{var}.address}} 🚀`);\n\n'
            ]

        lines.append('}\n\n')
        lines.append('main().catch((error) => {\n')
        lines.append('  console.error(error);\n')
        lines.append('  process.exitCode = 1;\n')
        lines.append('});\n')

        scripts_dir = os.path.join(project_dir, "scripts")
        os.makedirs(scripts_dir, exist_ok=True)

        path = os.path.join(scripts_dir, "deploy.ts")
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(lines)

        return path

    @staticmethod
    def run_in_new_console(cmd: str, cwd: str):
        """在新终端中运行命令（Windows 专用）"""
        import subprocess
        subprocess.Popen(
            ["cmd.exe", "/k", cmd],
            cwd=cwd,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )

    @staticmethod
    def parse_deployed_contracts(log_text: str):
        """从部署日志中解析合约地址"""
        contracts = {}
        pattern = r"Deployed (\w+) to (0x[a-fA-F0-9]{40})"
        matches = re.findall(pattern, log_text)
        for name, addr in matches:
            contracts[name] = addr
        return contracts

    @staticmethod
    def get_contract_abi(project_dir: str, contract_name: str):
        """获取合约ABI"""
        artifacts_path = os.path.join(
            project_dir,
            "artifacts",
            "contracts",
            f"{contract_name}.sol",
            f"{contract_name}.json"
        )

        if not os.path.exists(artifacts_path):
            # 尝试搜索所有.sol文件
            contracts_dir = os.path.join(project_dir, "artifacts", "contracts")
            for root, dirs, files in os.walk(contracts_dir):
                for file in files:
                    if file == f"{contract_name}.json":
                        artifacts_path = os.path.join(root, file)
                        break

        if os.path.exists(artifacts_path):
            with open(artifacts_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('abi', [])
        return []