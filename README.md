# UI Automation Selector

一个功能强大的 Windows UI 自动化元素检查工具，用于检查 UI 元素并生成选择器路径。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.12+-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey.svg)

## 功能特性

### 核心功能

- **UI 元素树浏览** - 以树形结构展示 Windows UI 元素层级关系
  - 支持懒加载，提高大型 UI 树的性能
  - 横向滚动条支持深层级元素显示
  - 可从桌面根节点或前台窗口开始浏览

- **智能元素选择器** - 使用 Ctrl + 鼠标悬停快速选择屏幕上的任意元素
  - 实时红框高亮显示当前悬停的元素
  - 显示元素类型和名称提示
  - 选择时工具窗口自动隐藏，不遮挡目标
  - 按 ESC 键取消选择

- **多视图属性显示**
  - **左下方面板**：显示树中选中节点的属性
  - **右侧面板**：显示选择器路径中选中节点的属性
  - 支持的属性包括：ControlType、ClassName、Name、AutomationId、BoundingRectangle 等

- **选择器路径生成** - 自动生成从根节点到目标元素的完整选择器路径
  - Python 字典格式，可直接用于自动化脚本
  - 支持多行格式化和单行压缩两种复制方式
  - 可点击路径中的任意节点查看其属性

- **持续高亮显示** - 可选的元素高亮功能
  - 开启后，选中的元素会持续显示红色边框
  - 方便定位和确认目标元素
  - 一键切换开关

## 系统要求

- **操作系统**：Windows 10/11
- **Python 版本**：3.12 或更高
- **依赖库**：
  - PySide6 >= 6.6.0
  - uiautomation >= 2.0.29

## 安装

### 方式一：从源码运行

1. 克隆仓库
```bash
git clone <repository-url>
cd uia-selector
```

2. 安装依赖（推荐使用 uv）
```bash
# 使用 uv
uv sync

# 或使用 pip
pip install -e .
```

3. 运行程序
```bash
# 使用 uv
uv run python main.py

# 或直接运行
python main.py
```

### 方式二：使用预编译的可执行文件

1. 下载最新的 Release 版本
2. 解压到任意目录
3. 运行 `UIASelector.exe`

## 使用指南

### 基本操作

1. **启动程序**
   - 运行后会自动加载桌面根节点的 UI 树

2. **浏览 UI 树**
   - 点击树节点左侧的箭头展开子节点
   - 点击节点查看其属性（显示在左下方）
   - 使用横向滚动条查看长节点名称

3. **选择屏幕元素**
   - 点击工具栏的"选择元素"按钮（或按 Ctrl+Shift+F）
   - 工具窗口会自动隐藏
   - 移动鼠标到目标元素上，会显示红色高亮框和元素信息
   - **按住 Ctrl 键**，鼠标悬停在目标元素上即可选中
   - 按 ESC 键取消选择

4. **查看选择器路径**
   - 选中元素后，中间面板会显示完整的选择器路径
   - 点击路径中的任意节点，右侧面板会显示该节点的属性
   - 下方显示 Python 格式的选择器代码

5. **复制选择器**
   - 点击"复制"按钮：复制多行格式化的选择器代码
   - 点击"复制为单行"按钮：复制压缩的单行选择器代码

6. **高亮显示**
   - 点击工具栏的"高亮显示"按钮开启持续高亮
   - 选中的元素会一直显示红色边框
   - 再次点击按钮关闭高亮

### 工具栏按钮说明

| 按钮 | 功能 | 快捷键 |
|------|------|--------|
| 刷新 | 刷新当前 UI 树 | - |
| 桌面根节点 | 从桌面根节点开始浏览 | - |
| 前台窗口 | 从当前活动窗口开始浏览 | - |
| 选择元素 | 启动元素选择器 | Ctrl+Shift+F |
| 高亮显示 | 切换持续高亮功能 | - |

### 选择器格式示例

```python
[
    {'wnd': [('AutomationId', 'MainWindow'), ('ControlType', 'WindowControl')]},
    {'ctrl': [('AutomationId', 'ContentPanel'), ('ControlType', 'PaneControl')]},
    {'ctrl': [('Name', '确定'), ('ControlType', 'ButtonControl')]}
]
```

## 构建可执行文件

### 使用 PyInstaller 构建

1. 安装构建依赖
```bash
uv pip install pyinstaller
```

2. 运行构建脚本
```bash
# Windows
build.bat

# 或手动构建
pyinstaller uia-selector.spec --clean
```

3. 输出位置
```
dist/UIASelector/
├── UIASelector.exe          # 主程序
├── PySide6/                 # Qt 库
├── *.dll                    # 依赖的动态链接库
└── ...                      # 其他依赖文件
```

### 构建配置说明

- **非单文件模式**：所有 DLL 和依赖库单独存放，启动速度更快
- **无控制台窗口**：GUI 应用，不显示命令行窗口
- **UPX 压缩**：减小文件体积

## 项目结构

```
uia-selector/
├── src/
│   └── uia_selector/
│       ├── __init__.py           # 包初始化
│       ├── ui_inspector.py       # 主窗口
│       ├── tree_panel.py         # UI 树面板
│       ├── property_panel.py     # 属性面板
│       ├── selector_panel.py     # 选择器面板
│       ├── element_picker.py     # 元素选择器
│       └── uia_helper.py         # UI Automation 辅助函数
├── main.py                       # 程序入口
├── pyproject.toml                # 项目配置
├── uia-selector.spec             # PyInstaller 配置
├── build.bat                     # 构建脚本
└── README.md                     # 本文件
```

## 技术栈

- **GUI 框架**：PySide6 (Qt for Python)
- **UI Automation**：uiautomation (基于 Windows UI Automation API)
- **打包工具**：PyInstaller
- **包管理**：uv / pip

## 常见问题

### Q: 为什么有些元素无法选中？
A: 某些应用程序可能使用了自定义渲染或不支持 UI Automation。尝试以管理员权限运行本工具。

### Q: 选择器路径太长怎么办？
A: 可以手动编辑选择器，移除不必要的中间节点，只保留关键的定位属性。

### Q: 如何在自动化脚本中使用生成的选择器？
A: 复制选择器代码后，可以配合 `uiautomation` 库使用：
```python
import uiautomation as auto

selector = [
    {'wnd': [('AutomationId', 'MainWindow')]},
    {'ctrl': [('Name', '确定')]}
]

# 根据选择器查找元素
# (需要自己实现选择器解析逻辑)
```

### Q: 程序启动很慢？
A: 首次加载桌面根节点时会扫描所有窗口，可能需要几秒钟。建议使用"前台窗口"功能只加载目标应用。

## 开发

### 开发环境设置

```bash
# 克隆仓库
git clone <repository-url>
cd uia-selector

# 安装开发依赖
uv sync --extra dev

# 运行程序
uv run python main.py
```

### 代码风格

- 遵循 PEP 8 规范
- 使用类型提示
- 添加文档字符串

## 许可证

MIT License - 详见 LICENSE 文件

## 贡献

欢迎提交 Issue 和 Pull Request！

## 更新日志

### v0.1.0 (2026-02-03)
- ✨ 初始版本发布
- ✨ UI 元素树浏览功能
- ✨ Ctrl + 鼠标悬停选择元素
- ✨ 选择器路径生成和复制
- ✨ 多视图属性显示
- ✨ 持续高亮显示功能
- ✨ 支持构建独立可执行文件

## 致谢

- [uiautomation](https://github.com/yinkaisheng/Python-UIAutomation-for-Windows) - Windows UI Automation 库
- [PySide6](https://www.qt.io/qt-for-python) - Qt for Python

---

**注意**：本工具仅用于合法的自动化测试和开发目的。请遵守相关法律法规和软件使用协议。