# CS5494 · Topics in Generative AI

CityUHK CS5494 的中文入门学习笔记。第一次读可以从感知与生成开始，依次学习概率分布、自回归、语言模型、GAN、VAE、扩散、三维视觉、智能体与多模态基础模型。

[在线阅读](https://yqia03.github.io/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494/) · [CityUHK Canvas](https://canvas.cityu.edu.hk/courses/70599)

Canvas Files 的讲次课件覆盖第 1–10 讲。手册合并展示第 8、9 讲。第 11–13 周安排小组论文展示。[样卷复习](https://yqia03.github.io/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494/Tutorials/index.html#exam-review) · [第 11–13 周展示指南](https://yqia03.github.io/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494/Project/index.html#paper-presentation)

| 目录 | 内容 |
|---|---|
| [Lecture](Lecture/) | Lecture 1–10，8–9 合讲。保留既有笔记并新增 Lecture 10，主要讲图文对比、视觉问答、分割和机器人基础模型。 |
| [Assignment](Assignment/) | 获准分享的 Assignment 1 题面、官方入口与提交前自查，不公开答案。 |
| [Project](Project/) | 期末实验项目及小组论文展示说明、公开作品与可复现实验检查点。 |
| [Tutorials](Tutorials/) | KV cache、GAN、AE/VAE、潜空间扩散与 CLIP 的练习导航，实操 PDF 及样卷复习指南。 |

**公开作品：QLoRA 论文讲解**。用动画解释低秩适配与 4-bit 量化。[观看讲解](https://yqia03.github.io/qlora-paper-presentation/) · [GitHub 仓库](https://github.com/yqia03/qlora-paper-presentation)

可直接打开仓库根目录的 `index.html` 离线阅读。课程和章节目录、跨讲搜索、主题和阅读进度均可在本地使用。样卷用于熟悉题型，当前考试要求请查阅课程公告。

公开版含原创讲解、论文链接与 [获准分享的课件 PDF](https://yqia03.github.io/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494/#course-materials)。未分发课堂转录、私有 Notebook 链接或学生提交。见 [第三方资料说明](THIRD_PARTY_NOTICES.md)。

```sh
python3 scripts/check_site.py .
python3 scripts/stage_site.py /tmp/cs5494-handbook
```

`scripts/assemble.py --course <课程材料目录>` 可从本地学习教材重新生成，最后须复查权利范围和隐私信息。GitHub Pages 每次构建只同步网页、已筛选的讲次、作业、项目、实操目录与站点资源。
