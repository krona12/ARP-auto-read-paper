# 风格 D：成熟科研公众号黑字精排版

适合：顶会论文解读、技术长文、具身智能/VLN/VLA 方向文章。目标不是“花”，而是接近成熟科研公众号的阅读质感：正文稳、层级清楚、图注像论文、强调克制。

本风格重点参考成熟科研公众号文章的排版特征，并综合多篇公开样例的版式统计：

- 正文主字号集中在 15-16px，行高 1.75-1.78。
- 正文颜色接近黑色，常见 `rgba(0,0,0,0.9)`、`rgb(0,0,0)`、`rgb(1,1,1)`，不要用偏浅灰。
- 图注字号比正文小，常见 12-14px，颜色用中灰。
- 强调色只保留 1-2 个，常见深蓝、红色、紫色；科研文章优先使用深蓝作为主强调。
- 图片居中，图前解释图片作用，图后短图注，不复读英文 caption。

## 输出格式要求

文章主体优先使用微信公众号可复制的 HTML + Markdown 混排。frontmatter 可以保留，正文从第一个可见元素开始应包在一个根容器中：

```html
<section style="font-family: mp-quote, -apple-system-font, BlinkMacSystemFont, 'Helvetica Neue', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei UI', 'Microsoft YaHei', Arial, sans-serif; color: #111111; font-size: 16px; line-height: 1.76; letter-spacing: 0.5px;">
...
</section>
```

不要依赖默认 Markdown 渲染来决定字体、颜色和图注大小。关键元素必须写内联 style。

## 基础版式

正文段落：

```html
<p style="margin: 0 8px 18px; color: #111111; font-size: 16px; line-height: 1.76; letter-spacing: 0.5px; font-weight: 400; text-align: left;">段落文本</p>
```

正文颜色使用 `#111111` 或 `rgba(0,0,0,0.9)`。禁止正文大面积使用 `#595959`、`#666666`、`#888888` 这类浅灰。

段落之间靠 `margin-bottom` 拉开，不要插入空行堆间距。

## 标题层级

文章标题：

```html
<h1 style="margin: 0 8px 22px; color: #000000; font-size: 22px; line-height: 1.35; font-weight: 700; letter-spacing: 0.2px;">标题</h1>
```

二级标题采用更接近成熟科研号的文本式深蓝粗标题。避免每节都用粗重左侧色条：

```html
<section style="margin: 30px 8px 14px;">
  <h2 style="margin: 0; color: rgb(22, 109, 196); font-size: 17px; line-height: 1.5; font-weight: 700; letter-spacing: 0.5px;">标题</h2>
</section>
```

不要用过淡、过细的标题。标题字重必须明显高于正文。

## 强调规则

主强调：

```html
<strong style="color: #0F4C81; font-weight: 700;">关键术语或判断</strong>
```

结果数字/特别提醒可用红色，但必须少用。每段最多保留 1 个红色强调；同一段内其他数字用黑色粗体：

```html
<strong style="color: #D11A2A; font-weight: 700;">SR 23.8、SPL 21.2</strong>
```

一屏内不要超过 3 处彩色强调。不要整段上色。不要把每个指标都涂红。

## 导读块

开头可以使用克制的信息导读块：

```html
<section style="margin: 0 8px 24px; padding: 14px 16px; background: #F6F8FA; border-left: 4px solid #0F4C81; border-radius: 4px;">
  <p style="margin: 0; color: #111111; font-size: 15px; line-height: 1.75; letter-spacing: 0.5px;">导读内容</p>
</section>
```

导读只放核心判断，不写营销话术。

## 论文信息卡

论文信息用浅底卡片。标签加深蓝，正文黑色：

```html
<section style="margin: 20px 8px 28px; padding: 14px 16px; background: #FAFAFA; border: 1px solid #EAEAEA; border-radius: 6px;">
  <p style="margin: 0 0 8px; color: #111111; font-size: 14px; line-height: 1.75;"><strong style="color: #0F4C81;">论文</strong>：...</p>
</section>
```

## 图片与图注

图片块必须使用 HTML，图注必须小于正文：

```html
<section style="margin: 22px 8px 28px; text-align: center;">
  <img src="图片URL" alt="中文短描述" style="display: block; width: 100%; max-width: 100%; margin: 0 auto; border-radius: 4px;" />
  <p style="margin: 8px 0 0; color: #666666; font-size: 13px; line-height: 1.55; letter-spacing: 0.2px; text-align: center;">图 1：中文短图注。</p>
</section>
```

图注不要加粗，不要和正文同字号。图注只解释图片在本文中的作用，不翻译长 caption。

## 列表与表格

列表不要用默认 Markdown 散落显示，优先用段落模拟：

```html
<p style="margin: 0 8px 10px; color: #111111; font-size: 16px; line-height: 1.82;"><strong style="color:#0F4C81;">1）模块名：</strong>解释。</p>
```

关键实验表可保留 Markdown 表格，但表格前后必须有文字解释。表格中的关键数字用粗体，不要把所有数字都加粗。

代码、特殊 token、动作格式不要裸露 Markdown 反引号，使用小号灰底 code：

```html
<code style="padding: 2px 4px; background: #F1F3F5; border-radius: 3px; color: #111111; font-size: 13px;">[OBS]</code>
```

## 分隔与留白

章节之间可以用轻分隔：

```html
<section style="margin: 28px 8px; border-top: 1px solid #EDEDED;"></section>
```

不要用夸张渐变、大色块、阴影卡片。科研公众号应保持清爽、克制、可读。除导读块和论文信息卡外，尽量不要再增加重卡片；流程、提示、结论优先用普通段落或轻量文本块。

## 严格禁止

- 正文使用偏浅灰导致“字体很细、发虚”。
- 图注与正文同字号或同颜色。
- 标题只靠 Markdown `##` 默认样式。
- 图片前后只有空行，没有解释和短图注。
- 一屏内出现过多彩色、高亮、粗体。
- 多个灰底/黄底/边框块连续出现，造成模板化页面。
- 用装饰性渐变、圆角大卡片、emoji 堆砌替代研究内容。
