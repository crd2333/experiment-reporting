# Experiment reporting skill

当前为中文开发稿；确认定稿后再翻译成英文。

用于实验完成后的结果组织和用户交付，覆盖首次生成报告、重整已有产物与已有报告。实验产物只保存一份，HTML 引用原件；页面固定浅色，面向桌面交互。

## 文件

- `SKILL.md`：agent 执行指导。
- `assets/report.css`：独立的统一样式。
- `assets/report-template.html`：复制到实验目录作为 `index.html` 的起点。
- `scripts/check_report.py`：Python 3 标准库静态检查，无第三方依赖。

## 使用

支持 Agent Skills 的工具可从本目录读取 `SKILL.md`。在支持技能命令的环境中可调用：

```text
/skill:experiment-reporting 将 <实验目录> 的结果整理成用户报告
```

检查现有报告：

```bash
python3 scripts/check_report.py /path/to/experiment/index.html
```

脚本跟随本地 HTML 链接，检查直接声明的链接、锚点、重复 ID 和资源是否存在。它不执行 JavaScript、不联网，也不检查 CSS 内的资源引用、动态媒体或播放行为。交互检查按环境选用已有浏览器工具，不依赖某个特定 skill。

## 开发

本目录为独立 Git 仓库。修改指导、模板或样式后，核对三者一致，并检查受影响的静态引用或桌面交互。测试产物留在临时目录，不加入 skill。
