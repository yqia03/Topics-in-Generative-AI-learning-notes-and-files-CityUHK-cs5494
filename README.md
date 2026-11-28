# CS5494 · Topics in Generative AI

CityUHK CS5494 的中文入门学习笔记。第一次读可以从感知与生成开始，依次学习概率分布、自回归、语言模型、GAN、VAE、扩散、三维视觉、智能体与多模态基础模型。

[在线阅读](https://yqia03.github.io/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494/) · [CityUHK Canvas](https://canvas.cityu.edu.hk/courses/70599)

| 目录 | 内容 |
|---|---|
| [Lecture](Lecture/) | Lecture 1–10，8–9 合讲。保留既有笔记并新增 Lecture 10，主要讲图文对比、视觉问答、分割和机器人基础模型。 |
| [Assignment](Assignment/) | 作业索引、提交前自查与官方入口，不转载当期题面或答案。 |
| [Project](Project/) | 公开论文讲解链接与可复现实验检查点，不含私人项目资料。 |
| [Tutorials](Tutorials/) | KV cache、GAN、AE/VAE、潜空间扩散与 CLIP 的练习导航。 |

可直接打开仓库根目录的 `index.html` 离线阅读。课程和章节目录、跨讲搜索、主题和本地阅读进度都不依赖外部服务。全课程 Canvas 清单仍待核对；这里的编号是本地已核实范围，不等同于最终教学或考试范围。

公开版保留原创讲解和可公开引用的论文链接。课堂原文件、原图、转录和 Notebook 原代码未转载，需学校账号的材料请从 Canvas 查阅。见 [第三方资料说明](THIRD_PARTY_NOTICES.md)。

```sh
python3 scripts/check_site.py .
python3 scripts/stage_site.py /tmp/cs5494-handbook
```

`scripts/assemble.py --course <课程材料目录>` 可从本地学习教材重新生成，最后须复查权利范围和隐私信息。GitHub Pages 每次构建只同步网页、已筛选的讲次、作业、项目、实操目录与站点资源。
