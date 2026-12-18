# Psyverse Platforms 渠道核验记录

2026-12-19 · PSV-CATALOG-AUDIT-20261219

## 为什么目录条数不能代表发文能力

在提交 18f0ff7 的 1,030 个资源中，有 193 条标记为账号渠道，528 条标记为免注册或 API，另外 309 条是储备。前两组共有 721 条记录，按原始网址精确去重后剩 692 个网址，按主机名分组只有 607 组。同一服务可能有多个域名，一个域名也可能托管不同产品。

## 如何复查计数

从本仓库根目录运行以下命令。脚本仅输出数量，不会将原始链接或账号字段写入报告。

```python
import json
import subprocess
from urllib.parse import urlsplit

page = subprocess.check_output(
    ["git", "show", "18f0ff7:index.html"], encoding="utf-8"
)
rows, _ = json.JSONDecoder().raw_decode(page.split("const platforms = ", 1)[1])
urls = [row["url"] for row in rows if row["status"] in ("active", "stateless")]
print(len(urls), len(set(urls)), len({urlsplit(u).hostname for u in urls}))
```

## 哪些记录可以计入本轮实发

- 在有权发布的空间发布新内容，保存平台返回的提交或部署编号。
- 从未登录的读者视角回读正文，核对本次独有的文本标记。只返回成功状态码不能通过。
- 同一平台的栏目、镜像、语言版本和同一份内容的不同访问地址合并计数。
- 旧文可读、辅助工具、待复核和储备分别展示。过期、网络异常和审核中不等于永久失效。

线上[核验说明](https://platforms.psyverse.fun/verification.html)介绍读者如何理解这些状态。
