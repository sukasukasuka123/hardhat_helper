# import sys
# import os
# import re
# import subprocess
#
# from PySide6.QtWidgets import (
#     QApplication, QWidget, QVBoxLayout, QPushButton,
#     QTextEdit, QFileDialog, QLabel, QMessageBox
# )
#
#
# # ========== 工具函数 ==========
#
# def extract_contract_names(contracts_dir: str):
#     names = []
#     for file in os.listdir(contracts_dir):
#         if file.endswith(".sol"):
#             path = os.path.join(contracts_dir, file)
#             with open(path, "r", encoding="utf-8") as f:
#                 text = f.read()
#                 matches = re.findall(r"\bcontract\s+(\w+)", text)
#                 names.extend(matches)
#     return list(set(names))
#
#
# def generate_deploy_ts(project_dir: str, contract_names):
#     lines = [
#         'import { ethers } from "hardhat";\n',
#         'async function main() {\n'
#     ]
#
#     for name in contract_names:
#         var = name.lower()
#         lines += [
#             f'  const {name} = await ethers.getContractFactory("{name}");\n',
#             f'  const {var} = await {name}.deploy();\n\n',
#             f'  await {var}.deployed();\n\n',
#             f'  console.log(`Deployed {name} to ${{{var}.address}} 🚀`);\n\n'
#         ]
#
#     lines.append('}\n\n')
#     lines.append('main().catch((error) => {\n')
#     lines.append('  console.error(error);\n')
#     lines.append('  process.exitCode = 1;\n')
#     lines.append('});\n')
#
#     scripts_dir = os.path.join(project_dir, "scripts")
#     os.makedirs(scripts_dir, exist_ok=True)
#
#     path = os.path.join(scripts_dir, "deploy.ts")
#     with open(path, "w", encoding="utf-8") as f:
#         f.writelines(lines)
#
#     return path
#
#
# def run_in_new_console(cmd: str, cwd: str):
#     """
#     在新终端中运行命令（Windows 专用）
#     """
#     subprocess.Popen(
#         ["cmd.exe", "/k", cmd],
#         cwd=cwd,
#         creationflags=subprocess.CREATE_NEW_CONSOLE
#     )
#
#
# # ========== 主窗口 ==========
#
# class HardhatGUI(QWidget):
#     def __init__(self):
#         super().__init__()
#         self.setWindowTitle("Hardhat 一键轮椅化部署器")
#         self.resize(900, 600)
#
#         layout = QVBoxLayout(self)
#
#         self.dir_label = QLabel("未选择项目目录")
#         self.log = QTextEdit()
#         self.log.setReadOnly(True)
#
#         btn_select = QPushButton("① 选择 Hardhat 项目目录")
#         btn_init = QPushButton("② 初始化 quickhat")
#         btn_gen = QPushButton("③ 生成 deploy.ts")
#         btn_node = QPushButton("④ 启动 hardhat node")
#         btn_deploy = QPushButton("⑤ 部署合约")
#
#         layout.addWidget(self.dir_label)
#         layout.addWidget(btn_select)
#         layout.addWidget(btn_init)
#         layout.addWidget(btn_gen)
#         layout.addWidget(btn_node)
#         layout.addWidget(btn_deploy)
#         layout.addWidget(self.log)
#
#         btn_select.clicked.connect(self.select_dir)
#         btn_init.clicked.connect(self.init_quickhat)
#         btn_gen.clicked.connect(self.gen_deploy)
#         btn_node.clicked.connect(self.start_node)
#         btn_deploy.clicked.connect(self.deploy)
#
#         self.project_dir = None
#         self.node_started = False
#
#     def append_log(self, text):
#         self.log.append(text)
#
#     def show_error(self, msg):
#         self.append_log("❌ " + msg)
#         QMessageBox.critical(self, "错误", msg)
#
#     # ========== 操作 ==========
#
#     def select_dir(self):
#         d = QFileDialog.getExistingDirectory(self, "选择项目目录")
#         if d:
#             self.project_dir = d
#             self.dir_label.setText(f"项目目录：{d}")
#
#     def init_quickhat(self):
#         if not self.project_dir:
#             return QMessageBox.warning(self, "错误", "请先选择项目目录")
#
#         try:
#             run_in_new_console("npx quickhat", self.project_dir)
#             self.append_log("✔ quickhat 已在新终端启动（请完成两次回车）")
#         except Exception as e:
#             self.show_error(str(e))
#
#     def gen_deploy(self):
#         if not self.project_dir:
#             return QMessageBox.warning(self, "错误", "请先选择项目目录")
#
#         contracts_dir = os.path.join(self.project_dir, "contracts")
#         if not os.path.exists(contracts_dir):
#             return QMessageBox.warning(self, "错误", "未找到 contracts 目录")
#
#         names = extract_contract_names(contracts_dir)
#         if not names:
#             return QMessageBox.warning(self, "错误", "未识别到任何合约")
#
#         path = generate_deploy_ts(self.project_dir, names)
#         self.append_log(f"✔ 已生成 deploy.ts：{path}")
#
#     def start_node(self):
#         if not self.project_dir:
#             return QMessageBox.warning(self, "错误", "请先选择项目目录")
#
#         if self.node_started:
#             return QMessageBox.information(self, "提示", "hardhat node 已启动")
#
#         try:
#             run_in_new_console("npx hardhat node", self.project_dir)
#             self.node_started = True
#             self.append_log("✔ hardhat node 已在新终端启动")
#         except Exception as e:
#             self.show_error(str(e))
#
#     def deploy(self):
#         if not self.project_dir:
#             return QMessageBox.warning(self, "错误", "请先选择项目目录")
#
#         if not self.node_started:
#             return QMessageBox.warning(self, "错误", "请先启动 hardhat node")
#
#         try:
#             run_in_new_console(
#                 "npx hardhat run scripts/deploy.ts --network localhost",
#                 self.project_dir
#             )
#             self.append_log("✔ 部署脚本已在新终端执行")
#         except Exception as e:
#             self.show_error(str(e))
#
#
# # ========== 入口 ==========
#
# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     w = HardhatGUI()
#     w.show()
#     sys.exit(app.exec())
import sys
from PySide6.QtWidgets import QApplication
from main_window import HardhatGUI


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = HardhatGUI()
    w.show()
    sys.exit(app.exec())