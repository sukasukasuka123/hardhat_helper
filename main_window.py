import os
import re
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QTextEdit,
    QFileDialog, QLabel, QMessageBox, QTableWidget,
    QTableWidgetItem, QHBoxLayout, QTabWidget
)
from PySide6.QtWidgets import QApplication

from utils import Utils
from threads import NodeMonitorThread, DeployMonitorThread
from contract_tester import ContractTesterDialog


class HardhatGUI(QWidget):
    """Hardhat GUI 主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hardhat 一键轮椅化部署器")
        self.resize(900, 600)

        layout = QVBoxLayout(self)

        # 添加标签页
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # 第一个标签页：主操作界面
        main_tab = QWidget()
        main_layout = QVBoxLayout(main_tab)

        self.dir_label = QLabel("未选择项目目录")
        self.log = QTextEdit()
        self.log.setReadOnly(True)

        btn_select = QPushButton("① 选择 Hardhat 项目目录")
        btn_init = QPushButton("② 初始化 quickhat")
        btn_gen = QPushButton("③ 生成 deploy.ts")
        btn_node = QPushButton("④ 启动 hardhat node")
        btn_deploy = QPushButton("⑤ 部署合约")
        btn_extract_abi = QPushButton("⑥ 提取 ABI 文件")
        btn_gen_go = QPushButton("⑦ 生成 Go 绑定代码")

        main_layout.addWidget(self.dir_label)
        main_layout.addWidget(btn_select)
        main_layout.addWidget(btn_init)
        main_layout.addWidget(btn_gen)
        main_layout.addWidget(btn_node)
        main_layout.addWidget(btn_deploy)
        main_layout.addWidget(btn_extract_abi)
        main_layout.addWidget(btn_gen_go)
        main_layout.addWidget(self.log)

        # 第二个标签页：账户表格
        accounts_tab = QWidget()
        accounts_layout = QVBoxLayout(accounts_tab)

        self.accounts_table = QTableWidget()
        self.accounts_table.setColumnCount(3)
        self.accounts_table.setHorizontalHeaderLabels(["Account Address", "Private Key", "操作"])
        self.accounts_table.horizontalHeader().setStretchLastSection(False)
        self.accounts_table.setColumnWidth(0, 380)
        self.accounts_table.setColumnWidth(1, 380)
        self.accounts_table.setColumnWidth(2, 120)

        accounts_layout.addWidget(QLabel("Hardhat Node 账户列表"))
        accounts_layout.addWidget(self.accounts_table)

        # 第三个标签页：合约交互
        contracts_tab = QWidget()
        contracts_layout = QVBoxLayout(contracts_tab)

        self.contracts_table = QTableWidget()
        self.contracts_table.setColumnCount(3)
        self.contracts_table.setHorizontalHeaderLabels(["合约名称", "合约地址", "操作"])
        self.contracts_table.horizontalHeader().setStretchLastSection(False)
        self.contracts_table.setColumnWidth(0, 200)
        self.contracts_table.setColumnWidth(1, 380)
        self.contracts_table.setColumnWidth(2, 200)

        contracts_layout.addWidget(QLabel("已部署的合约"))
        contracts_layout.addWidget(self.contracts_table)

        # 添加标签页
        self.tabs.addTab(main_tab, "主操作")
        self.tabs.addTab(accounts_tab, "账户信息")
        self.tabs.addTab(contracts_tab, "合约交互")

        # 按钮连接
        btn_select.clicked.connect(self.select_dir)
        btn_init.clicked.connect(self.init_quickhat)
        btn_gen.clicked.connect(self.gen_deploy)
        btn_node.clicked.connect(self.start_node)
        btn_deploy.clicked.connect(self.deploy)
        btn_extract_abi.clicked.connect(self.extract_abi)
        btn_gen_go.clicked.connect(self.generate_go_bindings)

        self.project_dir = None
        self.node_started = False
        self.node_thread = None
        self.deploy_thread = None

    def append_log(self, text):
        """添加日志"""
        self.log.append(text)

    def show_error(self, msg):
        """显示错误"""
        self.append_log("❌ " + msg)
        QMessageBox.critical(self, "错误", msg)

    # ========== 操作方法 ==========

    def select_dir(self):
        """选择项目目录"""
        d = QFileDialog.getExistingDirectory(self, "选择项目目录")
        if d:
            self.project_dir = d
            self.dir_label.setText(f"项目目录：{d}")

    def init_quickhat(self):
        """初始化 quickhat"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        try:
            Utils.run_in_new_console("npx quickhat", self.project_dir)
            self.append_log("✔ quickhat 已在新终端启动（请完成两次回车）")
        except Exception as e:
            self.show_error(str(e))

    def gen_deploy(self):
        """生成 deploy.ts"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        contracts_dir = os.path.join(self.project_dir, "contracts")
        if not os.path.exists(contracts_dir):
            return QMessageBox.warning(self, "错误", "未找到 contracts 目录")

        names = Utils.extract_contract_names(contracts_dir)
        if not names:
            return QMessageBox.warning(self, "错误", "未识别到任何合约")

        path = Utils.generate_deploy_ts(self.project_dir, names)
        self.append_log(f"✔ 已生成 deploy.ts：{path}")

    def start_node(self):
        """启动 hardhat node"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        if self.node_started:
            return QMessageBox.information(self, "提示", "hardhat node 正在启动")

        try:
            # 清空之前的账户表格
            self.accounts_table.setRowCount(0)

            # 启动监控线程
            self.node_thread = NodeMonitorThread(self.project_dir)
            self.node_thread.account_found.connect(self.add_account_row)
            self.node_thread.log_output.connect(lambda msg: self.append_log(f"[Node] {msg}"))
            self.node_thread.start()

            self.node_started = True
            self.append_log("✔ hardhat node 已启动（正在捕获账户信息...）")
            self.tabs.setCurrentIndex(1)  # 切换到账户标签页
        except Exception as e:
            self.show_error(str(e))

    def deploy(self):
        """部署合约"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        if not self.node_started:
            return QMessageBox.warning(self, "错误", "请先启动 hardhat node")

        try:
            # 清空之前的合约表格
            self.contracts_table.setRowCount(0)

            # 启动部署监控线程
            self.deploy_thread = DeployMonitorThread(self.project_dir)
            self.deploy_thread.deploy_output.connect(lambda msg: self.append_log(f"[Deploy] {msg}"))
            self.deploy_thread.deploy_finished.connect(self.on_deploy_finished)
            self.deploy_thread.start()

            self.append_log("✔ 部署脚本已启动（正在监控...）")
        except Exception as e:
            self.show_error(str(e))

    def extract_abi(self):
        """提取 ABI 文件"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        artifacts_dir = os.path.join(self.project_dir, "artifacts", "contracts")
        if not os.path.exists(artifacts_dir):
            return QMessageBox.warning(self, "错误", "未找到 artifacts 目录，请先编译合约")

        try:
            import json
            extracted_count = 0

            # 遍历 artifacts/contracts 目录，查找 .sol 子目录
            for root, dirs, files in os.walk(artifacts_dir):
                for file in files:
                    # 匹配 .json 文件但排除 .dbg.json
                    if file.endswith('.json') and not file.endswith('.dbg.json'):
                        json_path = os.path.join(root, file)

                        # 提取合约名称（去掉 .json 后缀）
                        contract_name = file.replace('.json', '')

                        # 检查是否在 .sol 子目录中（确保是合约文件而不是其他配置文件）
                        parent_dir = os.path.basename(os.path.dirname(json_path))
                        if not parent_dir.endswith('.sol'):
                            continue

                        try:
                            # 直接用 Python 读取 JSON 并提取 ABI
                            with open(json_path, 'r', encoding='utf-8') as f:
                                contract_json = json.load(f)

                            # 检查是否包含 abi 字段
                            if 'abi' not in contract_json:
                                self.append_log(f"⚠ 跳过：{contract_name} (不包含 ABI)")
                                continue

                            # 写入 ABI 文件
                            abi_filename = f"{contract_name}.abi.json"
                            abi_output_path = os.path.join(self.project_dir, abi_filename)

                            with open(abi_output_path, 'w', encoding='utf-8') as f:
                                json.dump(contract_json['abi'], f, indent=2)

                            self.append_log(f"✔ 已提取 ABI：{abi_filename} (来自 {parent_dir}/{file})")
                            extracted_count += 1

                        except Exception as file_error:
                            self.append_log(f"⚠ 提取失败：{contract_name} - {str(file_error)}")

            if extracted_count > 0:
                self.append_log(f"✔ 共成功提取 {extracted_count} 个 ABI 文件")
                QMessageBox.information(self, "成功", f"成功提取 {extracted_count} 个 ABI 文件")
            else:
                self.append_log("⚠ 未找到可提取的合约文件")

        except Exception as e:
            self.show_error(f"提取 ABI 失败：{str(e)}")

    def generate_go_bindings(self):
        """生成 Go 绑定代码"""
        if not self.project_dir:
            return QMessageBox.warning(self, "错误", "请先选择项目目录")

        # 检查是否有 .abi.json 文件
        abi_files = [f for f in os.listdir(self.project_dir) if f.endswith('.abi.json')]

        if not abi_files:
            return QMessageBox.warning(self, "错误", "未找到 .abi.json 文件，请先提取 ABI")

        try:
            generated_count = 0

            for abi_file in abi_files:
                # 从文件名提取合约名称（去掉 .abi.json 后缀）
                match = re.match(r'(.+)\.abi\.json$', abi_file)
                if not match:
                    continue

                contract_name = match.group(1)
                output_file = f"{contract_name}.go"

                # 构建 abigen 命令
                abigen_cmd = (
                    f'abigen --abi .{os.sep}{abi_file} '
                    f'--pkg {contract_name} '
                    f'--out {output_file}'
                )

                try:
                    # 执行 abigen 命令
                    Utils.run_in_new_console(abigen_cmd, self.project_dir)
                    self.append_log(f"✔ 已生成 Go 绑定：{output_file}")
                    generated_count += 1
                except Exception as e:
                    self.append_log(f"⚠ 生成 {contract_name} 的 Go 绑定失败：{str(e)}")

            if generated_count > 0:
                self.append_log(f"✔ 共成功生成 {generated_count} 个 Go 绑定文件（请在新终端中查看）")
                QMessageBox.information(self, "成功", f"已启动 {generated_count} 个 abigen 命令在新终端中")
            else:
                self.append_log("⚠ 未能生成任何 Go 绑定文件")

        except Exception as e:
            self.show_error(f"生成 Go 绑定失败：{str(e)}")

    # ========== 账户相关 ==========

    def add_account_row(self, address, private_key):
        """添加账户到表格"""
        row = self.accounts_table.rowCount()
        self.accounts_table.insertRow(row)

        # Address
        self.accounts_table.setItem(row, 0, QTableWidgetItem(address))

        # Private Key
        self.accounts_table.setItem(row, 1, QTableWidgetItem(private_key))

        # 操作按钮
        btn_widget = QWidget()
        btn_layout = QHBoxLayout(btn_widget)
        btn_layout.setContentsMargins(5, 2, 5, 2)

        btn_copy_addr = QPushButton("复制地址")
        btn_copy_pk = QPushButton("复制私钥")

        btn_copy_addr.clicked.connect(lambda: self.copy_to_clipboard(address))
        btn_copy_pk.clicked.connect(lambda: self.copy_to_clipboard(private_key))

        btn_layout.addWidget(btn_copy_addr)
        btn_layout.addWidget(btn_copy_pk)

        self.accounts_table.setCellWidget(row, 2, btn_widget)

    def copy_to_clipboard(self, text):
        """复制到剪贴板"""
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        self.append_log(f"✔ 已复制：{text[:20]}...")

    # ========== 合约相关 ==========

    def on_deploy_finished(self, output):
        """部署完成后的处理"""
        contracts = Utils.parse_deployed_contracts(output)
        if contracts:
            self.append_log(f"✔ 检测到 {len(contracts)} 个合约部署成功")
            for name, addr in contracts.items():
                self.add_contract_row(name, addr)
            self.tabs.setCurrentIndex(2)  # 切换到合约交互标签页
        else:
            self.append_log("⚠ 未检测到部署的合约地址")

    def add_contract_row(self, contract_name, address):
        """添加合约到表格"""
        row = self.contracts_table.rowCount()
        self.contracts_table.insertRow(row)

        self.contracts_table.setItem(row, 0, QTableWidgetItem(contract_name))
        self.contracts_table.setItem(row, 1, QTableWidgetItem(address))

        # 操作按钮
        btn_widget = QWidget()
        btn_layout = QHBoxLayout(btn_widget)
        btn_layout.setContentsMargins(5, 2, 5, 2)

        btn_copy = QPushButton("复制地址")
        btn_test = QPushButton("测试方法")

        btn_copy.clicked.connect(lambda: self.copy_to_clipboard(address))
        btn_test.clicked.connect(lambda: self.open_contract_tester(contract_name, address))

        btn_layout.addWidget(btn_copy)
        btn_layout.addWidget(btn_test)

        self.contracts_table.setCellWidget(row, 2, btn_widget)

    def open_contract_tester(self, contract_name, address):
        """打开合约测试窗口"""
        abi = Utils.get_contract_abi(self.project_dir, contract_name)
        if not abi:
            return QMessageBox.warning(self, "错误", f"未找到合约 {contract_name} 的 ABI")

        tester = ContractTesterDialog(contract_name, address, abi, self)
        tester.exec()