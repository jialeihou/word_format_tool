# Word 文档格式规范化网页工具

本工具在本机运行，用网页界面批量处理 `.docx` / `.doc` 文件，并按内置公文格式规范统一设置标题、正文、标题层级、行距、页边距和页码。

## 功能

- 批量上传 `.docx` / `.doc` 文档。
- 自动识别主标题、一级标题、二级标题、三级标题、四级标题和正文。
- 内置规范可编辑并保存到本地 `backend/data/settings.json`。
- 输出 `.docx`；多个文件会打包为 `.zip` 下载。
- `.doc` 文件需要本机安装 LibreOffice，用于先转换为 `.docx`。

## 默认格式

- 标题：方正小标宋简体，二号，固定行距 34 磅，居中。
- 正文：仿宋GB2312，三号，固定行距 28 磅，首行缩进 2 个字符。
- 一级标题：黑体，三号。
- 二级标题：楷体GB2312，三号，加粗。
- 三级/四级标题：仿宋GB2312，三号。
- 除主标题外，正文和各级标题均首行缩进 2 个字符。
- 英文及数字：Times New Roman。
- 页边距：上 3.7cm，下 3.5cm，左 2.8cm，右 2.6cm。
- 页码：宋体四号，页码左右加“一”字线，奇偶页分别左右对齐。

## 启动

先启动后端：

```bash
cd "/Users/houjialei/CODEX FILE/word_format_tool"
./start_backend.sh
```

再启动前端：

```bash
cd "/Users/houjialei/CODEX FILE/word_format_tool"
./start_frontend.sh
```

打开前端提示的本地地址，通常是 `http://127.0.0.1:5173`。

## 测试

后端：

```bash
cd "/Users/houjialei/CODEX FILE/word_format_tool"
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests
```

前端：

```bash
cd "/Users/houjialei/CODEX FILE/word_format_tool/frontend"
npm test
npm run build
```
