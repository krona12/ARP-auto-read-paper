# Style System

## Typography

Use the mature research-account style:

- Body text: 15-16px, line-height around 1.75.
- Body color: near black, usually `#111111`.
- Captions: 12-14px, medium gray, smaller than body text.
- Section headings: restrained dark blue, around 17px.
- Emphasis: mostly dark blue; red only for a small number of key numbers.

Do not rely on default Markdown rendering for font, color, or captions. Use inline HTML styles for the root container, paragraphs, headings, image blocks, captions, and paper info cards.

## Article Voice

Preferred voice:

- Technically precise, evidence-backed, and selective.
- Shorter paragraphs on mobile.
- Claims tied to equations, modules, tables, ablations, or examples.
- Direct explanation without marketing slogans.

Avoid:

- Generic openings like "随着人工智能的发展".
- Internal process traces like "给定文本中" or "材料显示".
- Repeated templates such as "首先/其次/最后".
- Empty praise such as "显著提升" without dataset, metric, and baseline.
- Oral-video patterns such as "最麻烦的地方往往", "这篇论文的判断很直接", "不是 X，而是 Y".
- Bare judgment words such as "很关键", "很有意思", "值得看" unless immediately grounded in paper evidence.

## WeChat Layout Blocks

Root container:

```html
<section style="font-family: mp-quote, -apple-system-font, BlinkMacSystemFont, 'Helvetica Neue', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei UI', 'Microsoft YaHei', Arial, sans-serif; color: #111111; font-size: 16px; line-height: 1.76; letter-spacing: 0.5px;">
...
</section>
```

Figure block:

```html
<section style="margin: 22px 8px 28px; text-align: center;">
  <img src="IMAGE_URL" alt="中文短图注" style="display: block; width: 100%; max-width: 100%; margin: 0 auto; border-radius: 4px;" />
  <p style="margin: 8px 0 0; color: #666666; font-size: 13px; line-height: 1.55; letter-spacing: 0.2px; text-align: center;">图 1：中文短图注。</p>
</section>
```

