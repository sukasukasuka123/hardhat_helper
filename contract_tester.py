import os
import tempfile
import subprocess
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox,
    QPushButton, QTextEdit, QMessageBox, QWidget,
    QHBoxLayout, QLineEdit, QScrollArea
)


class ContractTesterDialog(QDialog):
    """合约测试对话框"""

    def __init__(self, contract_name, address, abi, parent=None):
        super().__init__(parent)
        self.contract_name = contract_name
        self.address = address
        self.abi = abi

        self.setWindowTitle(f"测试合约: {contract_name}")
        self.resize(700, 500)

        layout = QVBoxLayout(self)

        # 合约信息
        info_label = QLabel(f"合约: {contract_name}\n地址: {address}")
        layout.addWidget(info_label)

        # 方法选择
        layout.addWidget(QLabel("选择方法:"))
        self.method_combo = QComboBox()

        # 解析ABI中的函数
        self.functions = []
        for item in abi:
            if item.get('type') == 'function':
                func_name = item.get('name')
                inputs = item.get('inputs', [])
                state_mutability = item.get('stateMutability', '')

                # 生成函数签名
                input_types = ', '.join([f"{inp.get('type')} {inp.get('name')}" for inp in inputs])
                signature = f"{func_name}({input_types})"

                self.functions.append({
                    'name': func_name,
                    'signature': signature,
                    'inputs': inputs,
                    'outputs': item.get('outputs', []),
                    'stateMutability': state_mutability
                })

                display_text = f"[{state_mutability}] {signature}"
                self.method_combo.addItem(display_text)

        layout.addWidget(self.method_combo)

        # 参数输入区域
        params_group = QWidget()
        self.params_layout = QVBoxLayout(params_group)
        layout.addWidget(QLabel("参数:"))

        scroll = QScrollArea()
        scroll.setWidget(params_group)
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(200)
        layout.addWidget(scroll)

        # 按钮
        btn_call = QPushButton("调用方法")
        btn_call.clicked.connect(self.call_method)
        layout.addWidget(btn_call)

        # 结果显示
        layout.addWidget(QLabel("结果:"))
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        layout.addWidget(self.result_text)

        # 连接方法选择变化
        self.method_combo.currentIndexChanged.connect(self.update_params_ui)
        self.update_params_ui()

    def update_params_ui(self):
        """更新参数输入界面"""
        # 清空现有参数输入
        while self.params_layout.count():
            item = self.params_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        idx = self.method_combo.currentIndex()
        if idx < 0:
            return

        func = self.functions[idx]
        self.current_inputs = []

        for inp in func['inputs']:
            param_layout = QHBoxLayout()
            param_layout.addWidget(QLabel(f"{inp['name']} ({inp['type']}):"))

            line_edit = QLineEdit()
            line_edit.setPlaceholderText(f"输入 {inp['type']} 类型的值")
            param_layout.addWidget(line_edit)

            self.params_layout.addLayout(param_layout)
            self.current_inputs.append(line_edit)

    def call_method(self):
        """调用合约方法"""
        idx = self.method_combo.currentIndex()
        if idx < 0:
            return

        func = self.functions[idx]

        # 收集参数
        params = []
        for i, line_edit in enumerate(self.current_inputs):
            value = line_edit.text().strip()
            if not value:
                QMessageBox.warning(self, "错误", f"参数 {func['inputs'][i]['name']} 不能为空")
                return
            params.append(value)

        # 构建调用命令
        params_str = ', '.join([f'"{p}"' for p in params]) if params else ''

        script_content = f'''
const hre = require("hardhat");

async function main() {{
    const contract = await hre.ethers.getContractAt("{self.contract_name}", "{self.address}");
    const result = await contract.{func['name']}({params_str});
    console.log("Result:", result);
}}

main().catch(console.error);
'''

        # 写入临时脚本
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False, dir=self.parent().project_dir) as f:
            f.write(script_content)
            temp_script = f.name

        try:
            # 执行脚本
            result = subprocess.run(
                ["npx.cmd", "hardhat", "run", temp_script, "--network", "localhost"],
                cwd=self.parent().project_dir,
                capture_output=True,
                text=True,
                timeout=30
            )

            output = result.stdout + result.stderr
            self.result_text.setPlainText(output)

        except subprocess.TimeoutExpired:
            self.result_text.setPlainText("执行超时（30秒）")
        except Exception as e:
            self.result_text.setPlainText(f"执行错误: {str(e)}")
        finally:
            # 删除临时文件
            try:
                os.unlink(temp_script)
            except:
                pass