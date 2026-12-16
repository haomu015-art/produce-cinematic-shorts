# 熊猫智汇 · 电影感剧情短片制作 V4.0

从一个故事、一段样片或已有分镜开始，在同一张画布上完成短片制作。默认先排图、校对白、审整场，直接生成正式镜头。复杂动作才考虑一次短测试。

## 桌面版快速开始

在 Codex 桌面端打开本地工作目录，按下方链接安装或更新完整技能。将以下指令发给 Codex。

> 使用 produce-cinematic-shorts V4.0，先检查本地环境。已有项目就恢复进度，新项目按片名建目录。优先操作即梦画布，先审分镜，再按授权生成。核对每次回执，归档素材，输出接缝检查和待审粗剪。未经授权不扣费、不重投。

[桌面操作指南](skills/produce-cinematic-shorts/references/desktop.md) · [本地工具](skills/produce-cinematic-shorts/scripts/desktop.py)

需要 Python 3.9+。预览、归档检查和粗剪还需 FFmpeg、FFprobe 和 libx264。脚本在本地执行，不会联网、安装软件或扣费。即梦任务查询、下载、积分读取和剪映操作依赖可用的浏览器或桌面控制权限。自动归档从已下载文件开始，积分来自实际回执。仅粘贴通用指令时无法运行配套脚本。

## Codex 与即梦画布协作

Codex 负责剧本、分镜、审片和剪辑。能操作即梦时，优先从画布的「与 AI 对话」安排任务。需要锁定首尾帧或修正素材绑定时，先核对已有任务，再直接操作节点。提交前核对报价与授权。具体能力取决于当前界面和登录权限，无法连接时可继续离线排镜。

[画布操作与指令示例](skills/produce-cinematic-shorts/references/canvas.md) · [续作与项目格式](skills/produce-cinematic-shorts/references/relay.md)

## 安装

在支持从 GitHub 安装技能的客户端中，复制下面这句话发给助手。

```text
请安装这个 Skill，保留全部配套文件并检查能否读取分镜模板。
https://github.com/haomu015-art/produce-cinematic-shorts/tree/main/skills/produce-cinematic-shorts
```

手动安装时，将 [produce-cinematic-shorts](skills/produce-cinematic-shorts) 整个文件夹复制到客户端的技能目录。若只支持文本指令，打开 [通用指令](prompt.txt) 复制全文。安装与工具权限取决于所在平台，打开网页本身不会触发安装。

## 使用

> 调用 produce-cinematic-shorts，为一条 60 秒的社区反诈情景片建立画布。先列全片分镜、每镜台词时长和人物站位，再给出首场关键图提示词。暂不提交付费生成。

- [离线分镜画布](skills/produce-cinematic-shorts/assets/board.html) 下载后用浏览器打开。可导入图片、调整图序、无声试播、导出项目。编辑后请保存，原图另存。
- [跨平台交接单](skills/produce-cinematic-shorts/assets/handoff.md) 用于保留素材编号、时长、待核问题与版本进度。
- [《收费站风云》文字案例](skills/produce-cinematic-shorts/references/toll-case.md) 演示空间关系、片名节奏和隐藏转场的处理。

## 从已有项目继续

在技能目录下用 Python 3 运行以下命令，把画布导出的项目转换为带数据的画布、项目快照、制片清单和剪辑单。输出目录需为新目录。脚本在本地运行，不提交生成任务。

```sh
python3 scripts/relay.py 项目.json 输出-v01
```

生成模型、媒体素材和外部平台账号需自行提供。
